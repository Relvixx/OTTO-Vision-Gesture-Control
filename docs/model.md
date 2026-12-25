# MediaPipe model asset

The controller needs the pretrained MediaPipe Hand Landmarker task bundle, named `hand_landmarker.task` in the repository root. It does not train a model. Download from the [official Hand Landmarker model table](https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker#models), full float16 task bundle, and review the linked model card and terms. The original laptop's existing model can be copied locally instead.

The user-provided audit contained a 7,819,037-byte bundle; SHA-256:

```
2ed44f10872e87a5834b9b1130fb9ada30e107af2c6fcc4562ad788aca4e7bc4
```

This hash records that specific local file only. It is not a verified upstream hash or a guarantee that a newly downloaded revision is identical. A different model revision requires a live gesture retest. The model is deliberately not bundled or tracked, pending verification of distribution terms and version provenance. There is no runtime upload of webcam frames.
