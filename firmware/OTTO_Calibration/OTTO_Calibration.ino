#include <Arduino.h>
#include <EEPROM.h>
#include <Otto.h>
#include <ctype.h>
#include <string.h>

// Calibration only. No automatic walking and no automatic servo attachment.
#ifndef OTTO_VERIFIED_POWER
#define OTTO_VERIFIED_POWER 0
#endif
static_assert(OTTO_VERIFIED_POWER == 0 || OTTO_VERIFIED_POWER == 1, "Power flag must be 0 or 1");
Otto Otto;
const int SERVO_PINS[4] = {16, 13, 17, 14};
const char* SERVO_CODES[4] = {"YL", "YR", "RL", "RR"};
const char* SERVO_NAMES[4] = {"Left Leg", "Right Leg", "Left Foot", "Right Foot"};
const int TRIM_LIMIT = 25;  // Conservative software adjustment limit, NOT a mechanical safety rating.
const unsigned long HOLD_TIMEOUT_MS = 30000;
int trims[4] = {0, 0, 0, 0};
uint8_t savedRaw[4] = {0, 0, 0, 0};
bool eepromOK = false;
bool initialized = false;
bool holding = false;
bool previewed = false;
bool dirty = false;
bool storageUncertain = false;
unsigned long lastMotion = 0;
char input[48];
size_t used = 0;
bool overflow = false;

int decodeTrim(uint8_t raw) {
  return raw >= 128 ? int(raw) - 256 : int(raw);
}

bool validTrims() {
  for (int i = 0; i < 4; ++i)
    if (trims[i] < -TRIM_LIMIT || trims[i] > TRIM_LIMIT) return false;
  return true;
}

bool allFF() {
  for (int i = 0; i < 4; ++i)
    if (savedRaw[i] != 255) return false;
  return true;
}

void updateDirty() {
  dirty = false;
  for (int i = 0; i < 4; ++i)
    if (trims[i] != decodeTrim(savedRaw[i])) dirty = true;
}

void showTrims() {
  if (!eepromOK) {
    Serial.println("ERR EEPROM unavailable; no calibration possible.");
    return;
  }
  Serial.println("\n====== OTTO CALIBRATION ======");
  Serial.println("Servo / GPIO / Stored raw / Stored trim / Current trim");
  for (int i = 0; i < 4; ++i) {
    Serial.printf("%s %-10s GPIO %d | raw %u | saved %+d | current %+d deg\n",
      SERVO_CODES[i], SERVO_NAMES[i], SERVO_PINS[i],
      (unsigned)savedRaw[i], decodeTrim(savedRaw[i]), trims[i]);
  }
  Serial.printf("Servo outputs: %s | RAM changed: %s\n",
    holding ? "HOLDING" : "RELEASED", dirty ? "YES" : "NO");
  if (allFF()) Serial.println("NOTE: all raw bytes are 255. Could be erased storage or four genuine -1 trims.");
  if (!validTrims()) Serial.println("WARN: trim outside +/-25. CENTER blocked. Use ZERO in RAM only, or inspect mechanical alignment.");
  if (storageUncertain) Serial.println("WARN: flash commit failed; saved values uncertain. Retry SAVE explicitly or reboot and SHOW.");
  Serial.println("==============================");
}

void menu() {
  Serial.println("\nOTTO CALIBRATION V1 - 115200 / New Line");
  Serial.println("SHOW       read saved and working trims");
  Serial.println("CENTER     apply current trims and hold nominal 90-degree home");
  Serial.println("YL+ / YL-  left leg, 1 degree");
  Serial.println("YR+ / YR-  right leg, 1 degree");
  Serial.println("RL+ / RL-  left foot, 1 degree");
  Serial.println("RR+ / RR-  right foot, 1 degree");
  Serial.println("RELEASE    detach servo outputs (support robot first)");
  Serial.println("ZERO       set working trims to 0 (RAM only, released only)");
  Serial.println("LOAD       restore last recorded saved trims (RAM only, released only)");
  Serial.println("SAVE       explicitly commit all four previewed trims to EEPROM");
  Serial.println("HELP       show this menu");
  Serial.println("No servo motion until CENTER. Idle release after 30 sec.");
  Serial.println("No automatic walking. Keep power disconnect accessible.");
}

void releaseOutputs() {
  if (initialized && holding) Otto.detachServos();
  holding = false;
  Serial.println("RELEASED. Joints can become loose; support the robot.");
}

bool previewTrims() {
  if (!OTTO_VERIFIED_POWER) {
    Serial.println("ERR motion locked: diagnostics only");
    return false;
  }
  if (!eepromOK || !validTrims()) {
    Serial.println("ERR invalid/unavailable trims; no servo motion.");
    return false;
  }
  if (!initialized) {
    // Attach only after an explicit CENTER command.
    Otto.init(SERVO_PINS[0], SERVO_PINS[1], SERVO_PINS[2], SERVO_PINS[3], false, 0);
    initialized = true;
  }
  Otto.setTrims(trims[0], trims[1], trims[2], trims[3]);
  int home[4] = {90, 90, 90, 90};
  // Same nominal position used by the Otto library's home(), but keep
  // PWM active briefly so a user can inspect and adjust the pose.
  Otto._moveServos(500, home);
  holding = true;
  previewed = true;
  lastMotion = millis();
  return true;
}

void adjustTrim(int i, int delta) {
  if (!holding || !validTrims()) {
    Serial.println("ERR send CENTER first, with robot supported.");
    return;
  }
  int next = trims[i] + delta;
  if (next < -TRIM_LIMIT || next > TRIM_LIMIT) {
    Serial.println("ERR software trim limit +/-25. Inspect horn alignment; do not force the joint.");
    return;
  }
  trims[i] = next;
  updateDirty();
  previewed = false;
  if (previewTrims()) {
    Serial.printf("%s (%s) now %+d deg [RAM; SAVE when correct]\n", SERVO_CODES[i], SERVO_NAMES[i], trims[i]);
    showTrims();
  }
}

void restoreWorking(bool zeroRequested) {
  if (!eepromOK) { Serial.println("ERR EEPROM unavailable."); return; }
  if (holding) {
    Serial.println("ERR support robot, send RELEASE before ZERO or LOAD.");
    return;
  }
  if (!zeroRequested && storageUncertain) {
    Serial.println("ERR saved values uncertain. Reboot to read actual flash or retry SAVE.");
    return;
  }
  for (int i = 0; i < 4; ++i) trims[i] = zeroRequested ? 0 : decodeTrim(savedRaw[i]);
  updateDirty();
  previewed = false;
  Serial.println(zeroRequested ? "Working trims zeroed in RAM only; EEPROM unchanged." :
                        "Working trims restored from last recorded EEPROM values.");
  showTrims();
}

void saveTrims() {
  if (!eepromOK || !validTrims() || !previewed) {
    Serial.println("ERR valid CENTER preview required before SAVE. EEPROM unchanged.");
    return;
  }
  if (!dirty && !storageUncertain && !allFF()) {
    Serial.println("Already saved; EEPROM unchanged.");
    return;
  }
  for (int i = 0; i < 4; ++i) EEPROM.write(i, static_cast<uint8_t>(trims[i]));
  // ESP32 emulated EEPROM must be committed to flash.
  if (!EEPROM.commit()) {
    storageUncertain = true;
    Serial.println("ERR EEPROM commit failed. Do not assume calibration is saved.");
    return;
  }
  for (int i = 0; i < 4; ++i) savedRaw[i] = static_cast<uint8_t>(trims[i]);
  storageUncertain = false;
  updateDirty();
  Serial.println("SAVE OK. Support robot, RELEASE, reboot, then SHOW to verify persistence.");
  showTrims();
}

void handleCommand(const char* cmd) {
  if (strcmp(cmd, "HELP") == 0) { menu(); return; }
  if (strcmp(cmd, "SHOW") == 0) { showTrims(); return; }
  if (strcmp(cmd, "RELEASE") == 0) { releaseOutputs(); return; }
  if (strcmp(cmd, "CENTER") == 0) {
    if (previewTrims()) { Serial.println("CENTER OK. Inspect all four joints. Adjust in 1-degree steps."); showTrims(); }
    return;
  }
  if (strcmp(cmd, "ZERO") == 0) { restoreWorking(true); return; }
  if (strcmp(cmd, "LOAD") == 0) { restoreWorking(false); return; }
  if (strcmp(cmd, "SAVE") == 0) { saveTrims(); return; }
  if (strlen(cmd) == 3 && (cmd[2] == '+' || cmd[2] == '-')) {
    for (int i = 0; i < 4; ++i) {
      if (cmd[0] == SERVO_CODES[i][0] && cmd[1] == SERVO_CODES[i][1]) {
        adjustTrim(i, cmd[2] == '+' ? 1 : -1);
        return;
      }
    }
  }
  Serial.println("ERR unknown command. Send HELP.");
}

void setup() {
  Serial.begin(115200);
  eepromOK = EEPROM.begin(512);
  if (eepromOK) {
    for (int i = 0; i < 4; ++i) {
      savedRaw[i] = EEPROM.read(i);
      trims[i] = decodeTrim(savedRaw[i]);
    }
    updateDirty();
  }
  // No Otto.init() here: no servo attachment on boot.
  menu();
  if (!OTTO_VERIFIED_POWER) Serial.println("MOTION LOCKED - verify servo power before enabling");
  showTrims();
}

void loop() {
  if (holding && millis() - lastMotion >= HOLD_TIMEOUT_MS) {
    Serial.println("Idle hold timeout.");
    releaseOutputs();
  }
  while (Serial.available() > 0) {
    char c = Serial.read();
    if (c == '\r') continue;
    if (c == '\n') {
      if (!overflow && used) {
        input[used] = '\0';
        handleCommand(input);
      } else if (overflow) Serial.println("ERR command too long.");
      used = 0;
      overflow = false;
      return;
    }
    if (used < sizeof(input) - 1) input[used++] = (char)toupper((unsigned char)c);
    else overflow = true;
  }
  delay(1);
}
