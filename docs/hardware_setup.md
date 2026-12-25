# Hardware setup and calibration

## Electrical prerequisite — do not skip

The original laptop-only arrangement produced kernel USB over-current events and disconnected the built-in camera and CP2102 serial device. Disconnect that setup and do not repeat powered tests until the servo supply, connector wiring, PCB power routing and total load have been checked by a competent supervisor. Use a suitably rated regulated servo supply within the specific servo manufacturer's specifications (including simultaneous peak/stall current), common signal ground with the ESP32, and verify that the supply cannot backfeed the PC's USB 5 V rail. The purple carrier PCB's routing and regulator limits are not verified here; do not guess its power inputs or bridge rails. A battery alone does not establish safe voltage or current capability.

Keep the robot supported, joints clear, and an accessible power disconnect. Do not force servo horns while powered. If servos bind, buzz, heat up, the PC reports over-current, or either USB device disconnects, stop and disconnect power. Do not bypass USB protection or retry powered motion.

The release firmware's compile-time acknowledgement defaults to 0, which blocks servo initialization and movement. Calibration firmware has the same default. Only a verified, supervised hardware arrangement qualifies for changing this acknowledgement. It is not a current sensor or an automatic safety certification.

## Diagnostics-only bring-up (servos disconnected)

1. With all servo power disconnected, connect ESP32 via USB. Close the Python controller.
2. In Arduino IDE install the Espressif ESP32 core and OttoDIYLib. Use the board and libraries previously known to compile on this specific machine (ESP32 Dev Module). The upstream library describes ESP32 support as in development. A missing SoftwareSerial.h may require the ESP32-compatible EspSoftwareSerial dependency; inspect the exact compile error rather than installing unrelated libraries.
3. Open `firmware/OTTO_Gesture_USB/OTTO_Gesture_USB.ino`. Verify and upload. Avoid full flash erase when preserving calibration.
4. Serial Monitor: 115200 baud, New Line. Send TRIMS, MAP, GAIT, PROFILE 1, PROFILE 2, PROFILE 3, and HELLO. Expect diagnostics and motion locked. PROFILE 2 is the default after reset. HELLO should reject the locked sketch; this is intentional.
5. Close Serial Monitor before the host opens the serial port.

## Pin and EEPROM layout

| Joint (robot's perspective) | Code | GPIO | EEPROM address |
| --- | --- | ---: | ---: |
| Left leg | YL | 16 | 0 |
| Right leg | YR | 13 | 1 |
| Left foot | RL | 17 | 2 |
| Right foot | RR | 14 | 3 |

All four trims were reported as +0 degrees on December 25; this is an observation, not a universal calibration preset. All raw bytes 255 can instead mean erased storage or four real -1 values. Do not automatically zero a working calibration.

## Calibration workflow (only after power and mechanics are verified)

Upload `firmware/OTTO_Calibration/OTTO_Calibration.ino` separately. No automatic centering occurs at boot. In the default locked build inspect via SHOW and HELP only; powered operations require the verified-power prerequisite. With an approved setup, support the robot before centering. Use small trim corrections, verify that neutral legs align and feet are level, save only confirmed offsets, then release and reboot to verify persistence.

| Command | Meaning |
| --- | --- |
| SHOW / HELP | Read stored + current trims / menu |
| CENTER | Apply nominal 90° logical targets with working trims |
| YL+ / YL- etc. | Adjust one trim by one degree while holding |
| SAVE | Commit explicitly after a valid preview |
| RELEASE | Release servo outputs; support robot |
| LOAD / ZERO | Restore saved / zero RAM offsets, outputs released |

Software trim limit: ±25°. This is not the physical joint limit. If a large correction is needed, inspect horn orientation and mechanical mounting. Calibration is open-loop. The sketch releases outputs after 30 seconds of inactivity; joints can become loose. An active blocking movement may complete first.

Restore the gesture firmware afterward; verify TRIMS. For supervised, electrically verified motion, the controller's hardware command-line interface is documented by `python3 Hand_Gesture.py --help`. Keep the firmware and host power acknowledgements tied to this prerequisite. Start with neutral, test single actions on a clear level surface, verify direction and weight transfer, then test repeated gait. A received DONE does not prove the robot advanced.

## Closing

Release the gesture, allow any accepted bounded action to return Home if safe, then Q/Esc or Ctrl+C. Close the Arduino Serial Monitor. Disconnect power before changing servo wiring. Never rely on Home as an emergency stop.
