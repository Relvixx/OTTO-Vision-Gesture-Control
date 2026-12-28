# Changelog

## Unreleased — portfolio documentation
- Reorganized the README around the actual prototype, demonstration evidence, technical architecture and engineering decisions.
- Recorded an independent re-run of the existing host checks and retained the distinction between verified software and pending physical hardware validation.
- No host controller, firmware, dependency or safety-lock behavior changed.

## v1.4 — release candidate (2026-12-25)
- Reconciled archived Python v1.3 with the user's latest three-profile ESP32 sketch; kept profile 2 as the default.
- Added separate guarded calibration tool; renamed macro-conflicting parameter.
- Kept original geometry thresholds, pin map and hold-to-move rules.
- Made locked firmware handshake errors actionable.
- Pinned four dependency versions to the original laptop's reported environment.
- Revised tests for the current hold-to-move behavior and added mock fault/firmware coverage.
- Removed model binary from distribution pending provenance/terms; excluded local logs, environments and caches.
- Added architecture, setup, evidence, limitations, attribution and a privacy-cropped prototype image.

## Prior development
- v1.3: diagnostic logging, port ownership checks, fault latch and camera-only recovery.
- v1.2: hold gesture to repeat after DONE; release to stop new actions.
- v1.1: landmark geometry refinement, bounded actions and command handshake.
- v1.0: original camera-to-ESP32 integration.
