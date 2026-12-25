#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/firmware_mock"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cxx="${CXX:-g++}"
"$cxx" -std=c++17 -Wall -Wextra -I. test_gesture.cpp -o "$tmp/locked"
"$tmp/locked"
"$tmp/locked" invalid
# This flag is used ONLY with a host mock (no ESP32 or physical devices).
"$cxx" -std=c++17 -Wall -Wextra -I. -DOTTO_VERIFIED_POWER=1 test_gesture.cpp -o "$tmp/motion_mock"
"$tmp/motion_mock"
"$tmp/motion_mock" invalid
"$cxx" -std=c++17 -Wall -Wextra -I. test_calibration.cpp -o "$tmp/calibration"
"$tmp/calibration"
