# Publication and maintenance checklist

Published repository: `OTTO-Vision-Gesture-Control`.
Suggested description: Webcam-based hand gesture control of an Otto DIY biped using MediaPipe, OpenCV, USB serial and ESP32.
Suggested topics: robotics, computer-vision, esp32, mediapipe, opencv, human-robot-interaction, embedded-systems, biped-robot.

1. Keep the old laptop directory unchanged; copy the model locally to this release folder if running a demo.
2. Run Python tests and firmware mock tests. Verify camera-only mode with the original model. Do not reconnect the unsafe USB-only motor power arrangement.
3. Review the project license and attribution with the author; confirm the original chassis provenance.
4. Review public media privacy: the full older recordings are not included. Use only a reviewed demo clip, with permission for identifiable bystanders and private desktop content removed. Label it as earlier prototype footage, not a final-gait benchmark.
5. Inspect the staged file list before committing. Do not add .venv, diagnostics logs, model binaries or personal data. The Host checks workflow has already passed; verify subsequent changes using the current workflow results.
6. For future public releases, push only after the author confirms the release scope and license. Publish the LinkedIn post afterward, using the actual repository link. Do not claim autonomous navigation, a trained custom model, verified walking performance or a solved electrical issue.

Suggested LinkedIn angle: building a complete perception-to-actuation pipeline, learning stateful gesture gating and serial acknowledgements, debugging calibration and USB reliability, and documenting what still requires validation.
