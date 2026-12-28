# Validation record — release candidate v1.4

## Source reconciliation

The December 25 source audit ZIP was the authoritative source for the Python controller. It contained v1.3 runtime code, an older one-cycle firmware and stale tests. The firmware has been reconciled against the user's later pasted three-profile sketch (profile 2 default). Both firmware sketches now default to motion locked. The original four pin and EEPROM mappings were retained. The geometry thresholds were not retuned.

## 1. Verified software and camera-only functionality

On December 25, 2026, the packaged v1.4 release candidate was tested successfully on an Ubuntu 24.04 LTS laptop with Python 3.12.3:

- All 24 Python unit tests passed locally.
- All required Python dependencies installed successfully.
- Live webcam inference worked with the existing MediaPipe model.
- All five gestures were recognized successfully: Walk Forward, Walk Backward, Turn Left, Turn Right, and Home.
- Hold-to-move repetition worked.
- Controller shutdown completed successfully.
- The GitHub Actions "Host checks" workflow passed.

These results verify the packaged software and camera-based recognition on the listed host environment. They do not establish Arduino compilation, servo actuation, electrical safety, or physical robot performance.

## 2. Host-side simulated firmware testing

The host-side validation also includes 5 successful C++ firmware mock scenarios:

- Locked firmware with valid and invalid trims.
- Simulated permitted motion with valid and invalid trims.
- Locked calibration.

The motion mocks verify profile timings, pin mapping, signed trims, all five commands, and discarding a queued command. The calibration lock test verifies no attachment, movement, or EEPROM writes. Host mocks stub Arduino, EEPROM, and Otto library calls; they are not actual Arduino compilation or electrical testing.

## 3. Earlier physical prototype observations

- During development the five gestures were recognized and manual commands returned BUSY/DONE.
- Stored trims reported on December 25: four +0 values; the operator said motion was better following gait tuning.
- Earlier mobile/screen recordings showed prototype actuation; they are not footage of this packaged revision. The included still is a cropped frame from the mobile recording, not a claim of successful distance or turning.
- Earlier powered USB-only trials showed repeated over-current and camera/serial disconnects. The exact electrical cause/PCB routing remains unverified.

## 4. Pending physical hardware validation for the packaged revision

- Arduino IDE compilation with the original laptop's installed ESP32 core and library versions for this revision.
- Physical servo actuation and gait behavior with the packaged revision.
- Repeatable motion and safety under a verified servo power arrangement.
- Quantified command latency, recognition accuracy, forward distance, yaw angle, stall current or long-duration operation.

The project is a functional integration prototype with reproducible host checks, not a safety-certified or production-ready robot. Do not publish unsupported performance claims.

## 5. Portfolio engineering review (December 28, 2026)

The source at commit `659eb3360f9852df40b39de006d40406f251dad6` was independently exercised using the existing dependency-free host test commands:

- Python unit tests: 24/24 passed.
- C++ host firmware mock scenarios: 5/5 passed.
- GitHub Actions [Host checks run](https://github.com/Relvixx/OTTO-Vision-Gesture-Control/actions/runs/51825242927) on that commit: success.

This review did not repeat webcam inference, Arduino compilation or powered hardware tests. It does not change the outstanding electrical and physical validation requirements.
