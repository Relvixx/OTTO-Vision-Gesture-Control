# Validation record — release candidate v1.4

## Source reconciliation

The December 25 source audit ZIP was the authoritative source for the Python controller. It contained v1.3 runtime code, an older one-cycle firmware and stale tests. The firmware has been reconciled against the user's later pasted three-profile sketch (profile 2 default). Both firmware sketches now default to motion locked. The original four pin and EEPROM mappings were retained. The geometry thresholds were not retuned.

## Automated checks

Executed in a host workspace with Python 3.12.16 and g++:

- 24 Python unittest cases passed: geometry (synthetic and approximate manual landmarks from earlier recordings), neutral arming, hold/release, stale frames, protocol and matched IDs, timeout, reset, explicit handshake rejection, mocked errno 19, port ownership, kernel over-current response, latched fault and bounded preview retries.
- 5 C++ host mock scenarios passed: locked firmware with valid and invalid trims; simulated permitted motion with valid and invalid trims; locked calibration. Motion mocks also verify profile timings, pin mapping, signed trims, all five commands and discarding a queued command. Calibration lock test verifies no attachment, movement or EEPROM writes.
- Host mocks stub Arduino, EEPROM and Otto library calls. They are not actual Arduino compilation or electrical testing.

## Original physical observations (developer's report)

- During development the five gestures were recognized and manual commands returned BUSY/DONE.
- Stored trims reported on December 25: four +0 values; the operator said motion was better following gait tuning.
- Earlier mobile/screen recordings showed prototype actuation; they are not footage of this packaged revision. The included still is a cropped frame from the mobile recording, not a claim of successful distance or turning.
- Earlier powered USB-only trials showed repeated over-current and camera/serial disconnects. The exact electrical cause/PCB routing remains unverified.

## Not yet established

- Arduino IDE compilation with the original laptop's installed ESP32 core and library versions for this revision.
- Live camera inference with the newly packaged source or any newly downloaded model.
- Quantified command latency, recognition accuracy, forward distance, yaw angle, stall current or long-duration operation.
- Repeatable gait and safety under a verified servo power arrangement.

The project is a functional integration prototype with reproducible host checks, not a safety-certified or production-ready robot. Do not publish unsupported performance claims.
