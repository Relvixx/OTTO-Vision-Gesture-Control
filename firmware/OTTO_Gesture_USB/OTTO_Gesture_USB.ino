#include <Arduino.h>
#include <EEPROM.h>
#include <Otto.h>
#include <stdio.h>
#include <string.h>

// Public release: diagnostics only by default. Acknowledgement is not a current sensor.
#ifndef OTTO_VERIFIED_POWER
#define OTTO_VERIFIED_POWER 0
#endif
static_assert(OTTO_VERIFIED_POWER == 0 || OTTO_VERIFIED_POWER == 1, "Power flag must be 0 or 1");
// Same servo wiring as Rahul's original sketch.
Otto Otto;
#define LeftLeg   16
#define RightLeg  13
#define LeftFoot  17
#define RightFoot 14

struct GaitProfile { int cycles; int periodMs; };
const GaitProfile profiles[] = {{1, 1000}, {2, 1000}, {2, 1250}};
const int DEFAULT_PROFILE = 2;
static_assert(DEFAULT_PROFILE >= 1 && DEFAULT_PROFILE <= 3, "Invalid default gait profile");
int selectedProfile = DEFAULT_PROFILE;
bool trimValid = false;
bool eepromOK = false;
const int TRIM_LIMIT = 25;
int loadedTrims[4] = {0, 0, 0, 0};
char line[48];
size_t length = 0;
bool overflow = false;
bool calibrated = false;

void discardPendingInput() {
  // Do not execute any bytes received during a blocking gait.
  while (Serial.available() > 0) Serial.read();
  length = 0;
  overflow = false;
}

int readTrim(int address) {
  int value = EEPROM.read(address);
  return value >= 128 ? value - 256 : value; // Signed 8-bit trim.
}

void printTrims() {
  if (!eepromOK) { Serial.println("ERR EEPROM unavailable"); return; }
  const char* labels[4] = {"Left Leg", "Right Leg", "Left Foot", "Right Foot"};
  Serial.println("===== SAVED CALIBRATION =====");
  for (int i = 0; i < 4; ++i)
    Serial.printf("%s: %+d deg (raw %u)\n", labels[i], loadedTrims[i], (unsigned)EEPROM.read(i));
  Serial.println(calibrated ? "CONTROL READY" :
                 (!OTTO_VERIFIED_POWER ? "CONTROL LOCKED (diagnostics only)" : "CONTROL NOT READY"));
}

void printProfile() {
  const GaitProfile &p = profiles[selectedProfile - 1];
  Serial.printf("PROFILE %d | cycles %d | period %d ms | nominal gait %d ms\n",
                selectedProfile, p.cycles, p.periodMs, p.cycles * p.periodMs);
  Serial.println(OTTO_VERIFIED_POWER ? "POWER CONFIRMED BY OPERATOR (not measured)" :
                                       "MOTION LOCKED - verify servo power before enabling");
  Serial.println("Use PROFILE 1 (old), PROFILE 2 (original), PROFILE 3 (slow comparison)");
}

void printMap() {
  Serial.printf("YL Left Leg GPIO %d | YR Right Leg GPIO %d\n", LeftLeg, RightLeg);
  Serial.printf("RL Left Foot GPIO %d | RR Right Foot GPIO %d\n", LeftFoot, RightFoot);
}

void executeAction(char cmd) {
  const GaitProfile &p = profiles[selectedProfile - 1];
  switch (cmd) {
    case '1': Otto.walk(p.cycles, p.periodMs, 1); break;
    case '2': Otto.walk(p.cycles, p.periodMs, -1); break;
    case '3': Otto.turn(p.cycles, p.periodMs, 1); break;
    case '4': Otto.turn(p.cycles, p.periodMs, -1); break;
    case '0': break;
  }
  // The library's Home is a normal resting pose, NOT an emergency stop.
  // Even if the laptop disconnects, the bounded action returns Home.
  Otto.home();
}

void handleLine(const char* command) {
  if (strcmp(command, "GAIT") == 0) { printProfile(); return; }
  if (strcmp(command, "MAP") == 0) { printMap(); return; }
  if (strcmp(command, "TRIMS") == 0) { printTrims(); return; }
  if (strncmp(command, "PROFILE ", 8) == 0) {
    if (strlen(command) != 9 || command[8] < '1' || command[8] > '3') {
      Serial.println("ERR invalid profile; choose PROFILE 1, 2 or 3");
      return;
    }
    selectedProfile = command[8] - '0';
    printProfile();
    return;
  }
  if (strcmp(command, "HELLO") == 0) {
    if (calibrated) Serial.println("OTTO_GESTURE_V1");
    else Serial.println(!OTTO_VERIFIED_POWER ? "ERR motion locked: diagnostics only" :
                        "ERR calibration unavailable or outside trim limit");
    return;
  }
  unsigned long requestId = 0;
  char movement = 0, extra = 0;
  if (!calibrated) {
    Serial.println(!OTTO_VERIFIED_POWER ? "ERR motion locked: diagnostics only" :
                   "ERR calibration unavailable or outside trim limit");
    return;
  }
  if (sscanf(command, "DO %lu %c %c", &requestId, &movement, &extra) != 2 ||
      requestId < 1 || requestId > 999999 || movement < '0' || movement > '4') {
    Serial.println("ERR invalid command");
    return;
  }
  Serial.print("BUSY ");
  Serial.println(requestId);
  executeAction(movement);
  discardPendingInput();
  Serial.print("DONE ");
  Serial.println(requestId);
}

void setup() {
  Serial.begin(115200);
  Serial.println("BOOT");
  eepromOK = EEPROM.begin(512);
  if (!eepromOK) { Serial.println("ERR EEPROM unavailable"); return; }
  trimValid = true;
  bool allFF = true;
  for (int i = 0; i < 4; ++i) {
    loadedTrims[i] = readTrim(i);
    if (loadedTrims[i] < -TRIM_LIMIT || loadedTrims[i] > TRIM_LIMIT) trimValid = false;
    if (EEPROM.read(i) != 255) allFF = false;
  }
  if (allFF) Serial.println("NOTE all trim bytes are 255; verify with calibration tool");
  if (!trimValid) {
    printTrims();
    Serial.println("ERR trim outside +/-25; servo attachment blocked");
    return;
  }
  printProfile();
  if (!OTTO_VERIFIED_POWER) {
    Serial.println("DIAGNOSTICS READY. NO SERVO ATTACHMENT.");
    return;
  }
  Otto.init(LeftLeg, RightLeg, LeftFoot, RightFoot, false, 0);
  Otto.setTrims(loadedTrims[0], loadedTrims[1], loadedTrims[2], loadedTrims[3]);
  Otto.home();
  delay(1000);
  calibrated = true;
}

void loop() {
  while (Serial.available() > 0) {
    char c = Serial.read();
    if (c == '\r') continue;
    if (c == '\n') {
      if (!overflow && length > 0) {
        line[length] = '\0';
        // Handle only one complete request per iteration.
        handleLine(line);
      } else if (overflow) {
        Serial.println("ERR line too long");
      }
      length = 0;
      overflow = false;
      return;
    }
    if (length < sizeof(line) - 1) line[length++] = c;
    else overflow = true;
  }
  delay(1);
}
