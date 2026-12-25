# Third-party components and publication review

- **Otto DIY / OttoDIYLib** — original open-source robot platform and locomotion library. Official repository: https://github.com/OttoDIY/OttoDIYLib (GPL-3.0; see its LICENSE file). Library code is installed separately, not vendored here. Identify the original chassis/design files and respective licenses if distributing those files later.
- **MediaPipe** — Google AI Edge: https://github.com/google-ai-edge/mediapipe. Hand Landmarker model: https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker. The model is not redistributed in this package.
- **OpenCV** — https://github.com/opencv/opencv
- **NumPy** — https://github.com/numpy/numpy
- **pySerial** — https://github.com/pyserial/pyserial
- **Arduino ESP32** — https://github.com/espressif/arduino-esp32

Each dependency remains subject to its own license and notices. Only integration source, tests, docs and a cropped user-provided prototype image are included, not library binaries or the original CAD models.

## Project license

The project integration source code is licensed under the GNU General Public License v3.0 (GPL-3.0). See the existing [LICENSE](LICENSE) file for the full terms.

This GPL-3.0 license applies to the integration code authored for this project. It does not claim ownership of the original Otto DIY robot design, OttoDIYLib, or the MediaPipe model; those components remain subject to their respective owners' licenses and terms.
