#include "Arduino.h"
#include "EEPROM.h"
#include <cassert>
#include <iostream>
SerialMock Serial;
EEPROMMock EEPROM;
unsigned long testMillis = 0;
#include "../../firmware/OTTO_Calibration/OTTO_Calibration.ino"
void feed(const std::string& s) { Serial.inject(s+"\n"); while(Serial.available()) loop(); }
int main() {
  setup();
  assert(Otto.attached == 0);
  feed("SHOW"); feed("CENTER"); feed("YL+"); feed("SAVE");
  assert(Otto.attached == 0 && Otto.centers == 0);
  assert(EEPROM.writes == 0 && EEPROM.commits == 0);
  assert(Serial.output.find("ERR motion locked") != std::string::npos);
  std::cout << "PASS: calibration default lock and no flash writes\n";
}
