# OTTO Vision Gesture Control

**Webcam-driven human–robot interaction for an ESP32-powered biped robot**

[![Host checks](https://github.com/Relvixx/OTTO-Vision-Gesture-Control/actions/workflows/checks.yml/badge.svg)](https://github.com/Relvixx/OTTO-Vision-Gesture-Control/actions/workflows/checks.yml) [![GPL-3.0](https://img.shields.io/badge/license-GPL--3.0-blue)](LICENSE)

A robotics integration project by **Rahul Chaudhari**. A laptop detects hand landmarks, classifies five gestures and sends bounded movement commands to an open-source Otto DIY biped over USB serial. The focus is reliable perception-to-actuation communication and explicit handling of ambiguous observations and hardware faults.

| Physical prototype | Engineering scope |
|---|---|
| <img src="assets/prototype.jpg" alt="Cropped photo of the actual OTTO physical prototype" width="320"> | **Perception:** MediaPipe Hand Landmarker + OpenCV<br>**Decision:** rule-based gesture classification and temporal gating<br>**Interface:** request IDs, acknowledgements and one in-flight command<br>**Actuation:** ESP32, OttoDIYLib and four SG90 servos<br>**Status:** v1.4 release candidate; camera-only verified, packaged hardware retest pending |

The prototype photo is from earlier development, not evidence of a new hardware test.

> [!IMPORTANT]
> The default host mode is camera-only and both firmware sketches are motion-locked. Earlier USB-powered servo tests produced over-current events and device disconnects. Do not repeat that unverified arrangement. See [Hardware safety and setup](docs/hardware_setup.md). Software acknowledgements are not electrical or locomotion measurements.

## Demonstrations

**Earlier physical prototype — hand gesture commands controlling the biped.**

https://github.com/user-attachments/assets/58dad34b-929f-4a7c-8f7a-9193d0441b5c

**Webcam recognition — hand landmarks, classification and command generation.**

https://github.com/user-attachments/assets/68efd2aa-c2d6-4814-902d-3aa97ae6a112

The physical footage predates this packaged revision. No repeatable walking distance or turning angle is claimed.

## System architecture

```mermaid
flowchart LR
    A["Webcam"] --> B["MediaPipe<br/>21 hand landmarks"]
    B --> C["Geometry classifier"]
    C --> D["Temporal gesture gate"]
    D --> E["USB serial<br/>one request at a time"]
    E --> F["ESP32 + OttoDIYLib"]
    F --> G["Four SG90 servos"]
    F -->|"BUSY / DONE + request ID"| E
    E --> D
    H["Camera / serial fault"] --> I["Latch motion off"]
    I --> E
```

The vision pipeline runs locally and uses a pretrained hand-landmark model plus deterministic geometric rules. It is not a custom-trained model or autonomous navigation system.

## Gesture mapping

| Gesture (one hand) | Command | Robot action |
|---|:---:|---|
| Open palm, four fingers extended | 1 | Walk forward |
| Index finger extended, others curled | 2 | Walk backward |
| Index and middle fingers extended | 3 | Turn left |
| Thumb–index pinch, other three fingers extended | 4 | Turn right |
| Closed fist | 0 | Home once |
| No hand, uncertain pose or multiple hands | — | No new movement |

Neutral arms the controller. Hold a directional gesture to repeat only after the previous action completes. Releasing the gesture stops new commands; it does not interrupt a gait that was already accepted. Home is **not** an emergency stop.

## Engineering decisions

| Challenge | Implementation | Practical boundary |
|---|---|---|
| Noisy gesture observations | 350 ms neutral arming, 400 ms stable gesture; reject ambiguity | Recognition accuracy is not quantified |
| Stale camera frames | Disarm after a gap greater than 750 ms | No new motion until a fresh, valid observation |
| Serial backlog | One outstanding request; match request ID and completion | A five-second timeout stops new commands; no movement retry |
| USB failures or controller reset | Session fault latch and bounded camera-only recovery | Hardware cannot reattach in the same session |
| Servo calibration | Signed EEPROM trims, explicit save after preview | No automatic power/current or joint-angle measurement |
| Repeatable comparison | Three configurable gait profiles | Distances and turning angles still need measurement |

See [architecture and serial protocol](docs/architecture.md) for message examples and implementation boundaries.

## Camera-only quick start

No robot, Arduino, servo power or serial connection is required.

1. Clone or extract the repository. Use Python 3.10–3.12 where the pinned dependencies are available; the recorded development environment is Ubuntu 24.04 / Python 3.12.3.
2. Obtain the pretrained full Hand Landmarker task bundle from the [official MediaPipe model page](https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker#models), or copy the existing local bundle from the original development workspace. Name it `hand_landmarker.task` at the repository root. The model is intentionally not redistributed. See [model provenance](docs/model.md).
3. Run:

```bash
bash run.sh
```

The script creates a local virtual environment and installs pinned dependencies if needed. If venv support is missing on Ubuntu, install the matching Python venv package.

Start from neutral, try the mapped gestures and press Q/Esc or Ctrl+C to exit.

```bash
bash run.sh --camera 1    # alternate webcam
bash run.sh --list-ports  # list ports without starting vision
```

A Windows launcher is included but has not been validated for this packaged revision.

## Hardware architecture

| Component | Configuration |
|---|---|
| Microcontroller | ESP32 Dev Module / ESP32-WROOM-32D |
| Actuators | 4 × SG90 micro servos |
| Joint pin assignments | Left leg 16, right leg 13, left foot 17, right foot 14 |
| Transport | USB serial, 115200 baud, newline-delimited |
| Control | OttoDIYLib, signed EEPROM trim offsets |

The firmware includes three gait profiles, with profile 2 as the default; nominal gait times exclude Home and other overhead.

| Profile | Cycles | Period | Nominal gait time |
|---|---:|---:|---:|
| 1 — short | 1 | 1000 ms | 1.0 s |
| 2 — baseline | 2 | 1000 ms | 2.0 s |
| 3 — slow comparison | 2 | 1250 ms | 2.5 s |

**Read [hardware setup and calibration](docs/hardware_setup.md) before any powered test.** The gesture and calibration sketches are separate uploads. Arduino core/library versions for the earlier prototype were not fully recorded. Keep the default motion lock until the servo supply, wiring and power arrangement are independently verified under competent supervision.

## Validation evidence

| Check | Result |
|---|---|
| Python geometry, gesture gate, serial protocol and fault tests | 24/24 passed in host verification |
| C++ firmware mock scenarios | 5/5 passed in host verification |
| Existing GitHub Actions host checks | Passed |
| Live webcam recognition (December 25, 2026) | All five gestures and hold-to-move reported working |
| Earlier physical prototype command acknowledgements | BUSY/DONE reported for all five actions |
| Packaged Arduino/ESP32 build and powered hardware retest | Pending |
| Repeatable measured locomotion and verified servo power | Pending |

Host tests run without webcam, serial hardware or third-party Python dependencies:

```bash
python3 -m unittest discover -s tests -v
bash tests/run_firmware_mocks.sh   # requires g++
```

Firmware mocks stub Arduino, EEPROM and Otto library calls; they do not establish actual microcontroller compilation or electrical safety. See the [validation record](docs/validation.md) for test scope and limitations.

## Repository layout

```text
Hand_Gesture.py          Webcam, inference loop and UI
gesture_logic.py         Landmark classification and gesture gate
serial_link.py           Request/acknowledgement transport
runtime_safety.py        Fault handling and diagnostics
firmware/
  OTTO_Gesture_USB/      Gesture-controlled ESP32 firmware
  OTTO_Calibration/      Separate calibration tool
tests/                   Python unit tests and C++ host mocks
docs/                    Architecture, hardware, model and validation
assets/                  Actual prototype photo
run.sh / run.bat         Launch helpers
```

## Documentation

- [Architecture and protocol](docs/architecture.md)
- [Hardware setup and calibration](docs/hardware_setup.md)
- [Model provenance](docs/model.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Validation and limitations](docs/validation.md)
- [Release notes](CHANGELOG.md)

## Attribution and license

This integration extends the open-source **Otto DIY** biped platform. It does not claim authorship of the original robot body, locomotion library or pretrained vision model.

The project uses [OttoDIYLib](https://github.com/OttoDIY/OttoDIYLib), [MediaPipe Hand Landmarker](https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker), OpenCV, NumPy and pySerial. The integration source is licensed under [GPL-3.0](LICENSE). See [third-party notices](THIRD_PARTY_NOTICES.md).

**Rahul Chaudhari** · B.Tech, Automation and Robotics · [GitHub](https://github.com/Relvixx)
