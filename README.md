# OTTO — Vision-Based Gesture-Controlled Biped Robot

**Human–robot interaction · Computer vision · Embedded robotics**

A webcam-driven interface for an open-source Otto DIY biped, built and integrated by [Rahul (@relvixx)](https://github.com/relvixx). Hand landmarks are interpreted on a laptop and mapped to five commands. An ESP32 executes bounded walking and turning gaits over USB serial, with explicit command acknowledgements and fault handling.

## Project Demonstration

### Physical Robot Demonstration

An earlier prototype demonstration of webcam-based hand gesture
commands controlling the physical OTTO biped robot.


https://github.com/user-attachments/assets/58dad34b-929f-4a7c-8f7a-9193d0441b5c


### Live Hand Gesture Recognition

Real-time hand landmark detection, gesture classification
and motion command generation using MediaPipe and OpenCV.

https://github.com/user-attachments/assets/68efd2aa-c2d6-4814-902d-3aa97ae6a112


**Release candidate v1.4** • Python 3.12 • ESP32 • MediaPipe Tasks • OpenCV

> **Prototype status:** The vision-to-serial pipeline and manual command acknowledgements worked on the original hardware. The operator reported improved movement after gait tuning. Repeatable walking distances, turning angles, and safe servo power have not been validated for this packaged revision. The repository defaults to camera-only mode; both firmware sketches default to diagnostics-only.

## How it works

```mermaid
flowchart LR
    A[Webcam] --> B[MediaPipe hand landmarks]
    B --> C[Geometry classifier]
    C --> D[Gesture stability gate]
    D --> E[USB serial: one request]
    E --> F[ESP32 + OttoDIYLib]
    F --> G[Four SG90 servos]
    F -->|BUSY / DONE| E
    E --> D
    H[Camera / serial fault] --> I[Latch motion off]
    I --> E
```

The camera runs locally. The hand classifier uses an aspect-corrected 21-landmark representation, relative finger reach, straightness and thumb–index distance. It is a **rule-based classifier on pretrained landmarks**, not a custom-trained model. Uncertain and multi-hand observations produce no movement.

### Gesture controls

| Pose (one hand) | Command | Action |
| --- | :---: | --- |
| Open palm, four fingers extended | 1 | Walk forward |
| Index finger extended; other three curled | 2 | Walk backward |
| Index and middle fingers extended | 3 | Turn left |
| Thumb–index pinch, other three fingers extended | 4 | Turn right |
| Closed fist | 0 | Home once |
| No hand / uncertain / two hands | — | No new gait |

Start with a neutral pose (no hand or fist). Hold a direction to repeat it after the previous action completes. Release the gesture to stop issuing new actions; a gait already accepted can still finish. Home is **not** an emergency stop.

## Try it safely — camera-only

Tested development environment: Ubuntu 24.04, Python 3.12.3; the supplied launch script supports Python 3.10–3.12 where dependencies are available. No Arduino, robot or serial connection is required for this mode.

1. Extract the repository and open a terminal inside its root.
2. Obtain the MediaPipe model. For the original development laptop, copy the **existing** `hand_landmarker.task` from the old project to the root of this folder. For a fresh system, download Hand Landmarker (full) from the [official Google model page](https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker#models) and save the task bundle as `hand_landmarker.task`. See [model notes](docs/model.md).
3. Start the controller:

   ```bash
   bash run.sh
   ```

   The first launch creates a virtual environment and installs the pinned dependencies. If Ubuntu reports missing venv support, install the matching `python3-venv` package. Subsequent launches reuse the environment.

4. Show a fist or remove your hand, then try each gesture. The overlay displays recognition and simulated commands. Press **Q** or **Esc** to quit; Ctrl+C in the terminal is also supported.

For another webcam: `bash run.sh --camera 1`. To list serial ports without starting vision: `bash run.sh --list-ports`.

A Windows starter (`run.bat`) is included from the original project, but has not been validated in this release.

## Hardware integration

| Component | Configuration |
| --- | --- |
| Microcontroller | ESP32 Dev Module / ESP32-WROOM-32D setup |
| Actuators | 4 × SG90 micro servos |
| Left leg / right leg | GPIO 16 / 13 |
| Left foot / right foot | GPIO 17 / 14 |
| Communication | USB serial, 115200 baud, newline-delimited |
| Movement | OttoDIYLib, signed EEPROM trim offsets |

**Read [hardware setup](docs/hardware_setup.md) before any powered servo test.** Earlier development encountered repeated USB over-current events and device disconnections while the laptop USB was powering the servos. A software retry cannot repair an electrical fault. Do not run the motors from that unverified setup. Both firmware sketches ship with the motion lock enabled. The host also requires an explicit operator power acknowledgement in hardware mode; neither acknowledgement measures current.

Use Arduino IDE with the Espressif ESP32 board package and OttoDIYLib; library/core versions used successfully on the original laptop were not fully recorded. Upload the matching `firmware/OTTO_Gesture_USB/OTTO_Gesture_USB.ino` only after reading the guide. The calibration sketch is a separate upload, not a second concurrent program.

| Profile | Gait cycles / command | Period per cycle | Nominal motion |
| --- | ---: | ---: | ---: |
| 1 — Early short gait | 1 | 1000 ms | 1.0 s |
| 2 — Original baseline (default) | 2 | 1000 ms | 2.0 s |
| 3 — Slow comparison | 2 | 1250 ms | 2.5 s |

Profile selection is RAM-only. Nominal durations omit library Home and other overhead. The release does not claim one profile universally improves walking.

## Reliability and engineering decisions

- Neutral arming, 400 ms stable gesture, uncertainty rejection and disarming after a frame gap.
- `HELLO` handshake and request IDs; only one outstanding movement until matched `DONE`.
- Camera faults, serial errors and controller resets stop new commands; hardware faults latch for the session.
- Camera-only preview has bounded retries. No auto-reconnect to the robot after a fault and no forced termination of another serial-port owner.
- EEPROM offsets are read using signed-byte decoding; calibration can save explicitly, but only after a preview. Trim limits reject invalid stored values.
- Rotating local diagnostics record faults and best-effort Linux kernel context. Logs are ignored by Git.

## Validation

| Check | Result |
| --- | --- |
| Python geometry, gate, protocol and fault tests | **24 passed** |
| Host C++ firmware mock scenarios | **5 passed** |
| Original hardware manual action responses | Reported BUSY/DONE for all five actions |
| Original webcam five-gesture recognition | User reported working |
| Packaged firmware Arduino build / live hardware retest | Pending |
| Continuous, repeatable walking with verified power | Pending |

Run checks without a webcam, serial device or third-party Python libraries:

```bash
python3 -m unittest discover -s tests -v
bash tests/run_firmware_mocks.sh   # requires g++
```

The C++ mocks do not use actual Arduino/ESP32 libraries or exercise electronics. See [validation report](docs/validation.md).

## Repository layout

```text
Hand_Gesture.py          Webcam, inference loop and UI
gesture_logic.py         Pure landmark geometry and gesture state machine
serial_link.py           Request/acknowledgement transport
runtime_safety.py        Fault handling and diagnostics
firmware/
  OTTO_Gesture_USB/      ESP32 gait and serial controller
  OTTO_Calibration/     Separate trim calibration tool
tests/                   Python tests and C++ host mocks
docs/                    Architecture, setup, validation and troubleshooting
assets/                  Cropped physical prototype photo
run.sh / run.bat         Launch helpers
```

- [Architecture and protocol](docs/architecture.md)
- [Hardware setup and calibration](docs/hardware_setup.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Validation & known limitations](docs/validation.md)
- [Release notes](CHANGELOG.md)

## Attribution

This project extends the open-source **Otto DIY** biped platform; it does not claim authorship of the original robot body or locomotion library. Robot control uses [OttoDIYLib](https://github.com/OttoDIY/OttoDIYLib), published under GPL-3.0, and vision uses Google's [MediaPipe Hand Landmarker](https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker), with OpenCV, NumPy and pySerial.

## License

Copyright (c) 2026 Rahul (@relvixx).

The project integration source code is licensed under the
GNU General Public License v3.0.

See [LICENSE](LICENSE) and
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)
for licensing details and third-party attribution.
