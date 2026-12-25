#include "Arduino.h"
#include "EEPROM.h"
#include <cassert>
#include <iostream>
SerialMock Serial;
EEPROMMock EEPROM;
unsigned long testMillis = 0;
#include "../../firmware/OTTO_Gesture_USB/OTTO_Gesture_USB.ino"
void feed(const std::string& s) { Serial.inject(s+"\n"); while(Serial.available()) loop(); }
int main(int argc, char**) {
  bool invalid = argc > 1;
  if (invalid) EEPROM.raw[0] = 128;
  setup();
  feed("TRIMS");
  feed("MAP");
  feed("GAIT");
  assert(Serial.output.find("SAVED CALIBRATION") != std::string::npos);
  assert(selectedProfile == 2);
  feed("PROFILE 3");
  assert(selectedProfile == 3);
  feed("PROFILE 4");
  assert(selectedProfile == 3);
  feed("HELLO");
  if (!OTTO_VERIFIED_POWER || invalid) {
    assert(!calibrated && Otto.attached == 0);
    feed("DO 1 1");
    assert(Otto.motions.empty());
    assert(Serial.output.find("OTTO_GESTURE_V1") == std::string::npos);
  } else {
    assert(calibrated && Otto.attached == 1);
    assert(Otto.trims[0] == 3 && Otto.trims[1] == -2 && Otto.trims[2] == -1);
    assert(Serial.output.find("OTTO_GESTURE_V1") != std::string::npos);
    feed("PROFILE 2");
    feed("DO 1 1\nDO 99 4"); // Second request is discarded.
    assert(Otto.motions.size() == 1 && Otto.cycles == 2 && Otto.period == 1000);
    feed("DO 2 2"); feed("DO 3 3"); feed("DO 4 4"); feed("DO 5 0");
    assert(Otto.motions == std::vector<char>({'1','2','3','4'}));
    assert(Serial.output.find("DONE 5") != std::string::npos);
    feed("PROFILE 3"); feed("DO 6 1");
    assert(Otto.cycles == 2 && Otto.period == 1250);
    feed("PROFILE 1"); feed("DO 7 1");
    assert(Otto.cycles == 1 && Otto.period == 1000);
  }
  assert(EEPROM.writes == 0);
  std::cout << "PASS: gesture firmware mock (lock=" << !OTTO_VERIFIED_POWER << ", invalid trim=" << invalid << ")\n";
}
