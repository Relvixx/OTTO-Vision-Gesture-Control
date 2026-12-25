# Third-party components and publication review

- **Otto DIY / OttoDIYLib** — original open-source robot platform and locomotion library. Official repository: https://github.com/OttoDIY/OttoDIYLib (GPL-3.0; see its LICENSE file). Library code is installed separately, not vendored here. Identify the original chassis/design files and respective licenses if distributing those files later.
- **MediaPipe** — Google AI Edge: https://github.com/google-ai-edge/mediapipe. Hand Landmarker model: https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker. The model is not redistributed in this package.
- **OpenCV** — https://github.com/opencv/opencv
- **NumPy** — https://github.com/numpy/numpy
- **pySerial** — https://github.com/pyserial/pyserial
- **Arduino ESP32** — https://github.com/espressif/arduino-esp32

Each dependency remains subject to its own license and notices. Only integration source, tests, docs and a cropped user-provided prototype image are included, not library binaries or the original CAD models.

## Project license decision pending

The audit did not include a project license. The author must confirm ownership/permissions for the integration and select a license before public release. GPL-3.0 is a candidate to review for firmware compatibility with OttoDIYLib; do not assume a permissive license covers a combined firmware binary. No project-wide license is granted by this document. No compiled firmware is distributed. This is a publication checklist, not legal advice.
