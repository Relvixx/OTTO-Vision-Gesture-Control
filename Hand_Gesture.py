#!/usr/bin/env python3
"""OTTO v1.4: hold-to-move, diagnostic logs and latched hardware faults."""
import argparse
from pathlib import Path
import sys
import time

from gesture_logic import classify_with_details, NAMES
from serial_link import OttoLink, LinkError
from runtime_safety import (
    CameraFault, MotionSession, check_port_owner, close_quietly,
    open_camera, read_frame, retry_preview_camera, report_fault, setup_logger,
)

MODEL_FILE = Path(__file__).with_name("hand_landmarker.task")
WINDOW = "OTTO Gesture Controller v1.4"
CONNECTIONS = [(0,1),(1,2),(2,3),(3,4),(0,5),(5,9),(9,13),(13,17),
               (5,6),(6,7),(7,8),(9,10),(10,11),(11,12),
               (13,14),(14,15),(15,16),(17,18),(18,19),(19,20),(0,17)]


def options(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", help="USB serial port, e.g. /dev/ttyUSB0 or COM3")
    p.add_argument("--list-ports", action="store_true")
    p.add_argument("--camera", type=int, default=0)
    p.add_argument("--confirm-safe-power", action="store_true",
                   help="Confirm that servo power and wiring have been verified; NOT a safety detector")
    p.add_argument("--log", type=Path, default=Path(__file__).with_name("otto_diagnostics.log"))
    args = p.parse_args(argv)
    if args.camera < 0:
        p.error("--camera must be non-negative")
    return args


def serial_factory(*args, **kwargs):
    import serial
    if sys.platform.startswith("linux"):
        kwargs["exclusive"] = True  # cooperative POSIX lock; still close other monitors
    return serial.Serial(*args, **kwargs)


def quit_key(cv2, delay=1):
    return (cv2.waitKey(delay) & 0xFF) in (ord("q"), 27)


def fault_screen(cv2, np, title):
    """Explicit choice after hardware fault; R can only enter locked preview."""
    panel = np.zeros((360, 760, 3), dtype=np.uint8)
    lines = ["OTTO - MOTION LOCKED", title[:86],
             "Disconnect robot power and USB. Check terminal diagnostics.",
             "An accepted gait may finish. Not an emergency stop.",
             "R: camera-only preview AFTER disconnecting robot",
             "Q / Esc: quit. No hardware restart in this session."]
    try:
        for i, line in enumerate(lines):
            cv2.putText(panel, line, (20, 48+i*49), cv2.FONT_HERSHEY_SIMPLEX,
                        .62, (90,190,255) if i == 0 else (235,235,235), 1, cv2.LINE_AA)
        cv2.imshow(WINDOW, panel)
        while True:
            key = cv2.waitKey(100) & 0xFF
            if key in (ord("r"), ord("R")):
                return True
            if key in (ord("q"), 27):
                return False
            if cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                return False
    except cv2.error:
        return False


def preview_panel(cv2, frame, raw, details, session, status, ready):
    panel = cv2.copyMakeBorder(frame, 154, 0, 0, 0,
                              cv2.BORDER_CONSTANT, value=(22,28,35))
    if session.latched:
        hint = "Motion locked; restart only after hardware repair"
    elif not ready:
        hint = "Action finishing; no queued commands"
    elif not session.gate.armed:
        hint = "Show fist / remove hand to arm"
    else:
        hint = "Hold gesture to repeat; release to stop"
    labels = [f"OTTO v1.4 | {status}", f"Gesture: {NAMES[raw]}",
              f"Last command: {session.last_sent}", hint]
    if details is not None:
        states = " ".join(f"{k}:{v}" for k,v in zip("IMRP", details.states))
        pinch = f"{details.pinch_ratio:.2f}" if details.pinch_ratio is not None else "--"
        labels.append(f"Fingers {states} | Pinch {pinch}")
    else:
        labels.append("No hand / uncertain = no new movement")
    for i, line in enumerate(labels):
        cv2.putText(panel, line, (12, 24+29*i), cv2.FONT_HERSHEY_SIMPLEX,
                    .58, (230,242,245), 1, cv2.LINE_AA)
    cv2.imshow(WINDOW, panel)


def main(argv=None):
    args = options(argv)
    if args.list_ports:
        from serial.tools.list_ports import comports
        ports = list(comports())
        if not ports:
            print("No serial devices found.")
        for port in ports:
            print(f"{port.device}  {port.description}")
        return 0
    if args.port and not args.confirm_safe_power:
        print("Hardware blocked: verify safe servo power and wiring first. "
              "Known laptop-only over-current setup is NOT safe to use.", file=sys.stderr)
        print("Camera-only test: bash run.sh", file=sys.stderr)
        return 2

    logger = setup_logger(args.log)
    started = time.time()
    cap = None
    session = MotionSession(bool(args.port), logger)
    cv2 = None
    try:
        if not MODEL_FILE.is_file():
            raise FileNotFoundError(f"Model missing: {MODEL_FILE}. See README model setup.")
        if args.port:
            check_port_owner(args.port)
        import cv2
        import numpy as np
        import serial
        from mediapipe.tasks.python.core import base_options
        from mediapipe.tasks.python.vision import hand_landmarker
        from mediapipe.tasks.python.vision.core import image as mp_image
        from mediapipe.tasks.python.vision.core import vision_task_running_mode as running_mode

        detector_options = hand_landmarker.HandLandmarkerOptions(
            base_options=base_options.BaseOptions(model_asset_path=str(MODEL_FILE)),
            running_mode=running_mode.VisionTaskRunningMode.VIDEO,
            num_hands=2, min_hand_detection_confidence=0.6,
            min_hand_presence_confidence=0.6, min_tracking_confidence=0.6)

        # No retry for hardware startup. Demo can retry a camera that is late.
        if args.port:
            cap, frame = open_camera(cv2, args.camera, logger)
            link = OttoLink(args.port, serial_factory=serial_factory)
            session.attach(link)
            link.connect()
        else:
            try:
                cap, frame = open_camera(cv2, args.camera, logger)
            except CameraFault as exc:
                overcurrent = report_fault(logger, "CAMERA_FAULT", exc, None, args.camera, started)
                if overcurrent:
                    session.latch()
                    if not fault_screen(cv2, np, "USB OVER-CURRENT"):
                        return 1
                cap, frame = retry_preview_camera(cv2, args.camera, logger)
        logger.info("Ready. Neutral pose to arm; hold gesture to repeat after DONE.")
        logger.info("Q/Esc=quit. Fist=Home once. Release=no further commands.")
        last_timestamp = -1
        # Initialize the detector once. Timestamps remain monotonic after recovery.
        with hand_landmarker.HandLandmarker.create_from_options(detector_options) as detector:
            while True:
                try:
                    # Discard startup/pre-handshake frame; use only a fresh read.
                    frame = read_frame(cv2, cap, args.camera)
                    frame_time = time.monotonic()
                    frame = cv2.flip(frame, 1)
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    image = mp_image.Image(image_format=mp_image.ImageFormat.SRGB, data=rgb)
                    stamp = max(last_timestamp+1, int(frame_time*1000))
                    last_timestamp = stamp
                    result = detector.detect_for_video(image, stamp)
                    raw, details = None, None
                    if len(result.hand_landmarks) == 1:
                        h = result.hand_landmarks[0]
                        height, width = frame.shape[:2]
                        pts = [(int(p.x*width), int(p.y*height)) for p in h]
                        for a,b in CONNECTIONS:
                            cv2.line(frame, pts[a], pts[b], (75,210,255), 2)
                        for p in pts:
                            cv2.circle(frame, p, 3, (70,255,100), -1)
                        details = classify_with_details([(p.x*width,p.y*height) for p in h])
                        raw = details.command
                    elif len(result.hand_landmarks) > 1:
                        raw = "?"
                    if quit_key(cv2):
                        break
                    now = time.monotonic()
                    if now-frame_time > session.gate.max_frame_gap:
                        raw, details = "?", None
                    status, ready = session.step(raw, now)
                    preview_panel(cv2, frame, raw, details, session, status, ready)
                except (CameraFault, LinkError, serial.SerialException, OSError) as exc:
                    # Hardware fault must be latched before diagnostics or recovery.
                    hardware_fault = session.hardware and not session.latched
                    if hardware_fault:
                        session.latch()
                        logger.critical("HARDWARE FAULT: no more motion commands. Disconnect robot power and USB.")
                    close_quietly(cap, "release", logger)
                    cap = None
                    kind = "CAMERA_FAULT" if isinstance(exc, CameraFault) else "SERIAL_OR_IO_FAULT"
                    overcurrent = report_fault(logger, kind, exc, args.port, args.camera, started)
                    if hardware_fault:
                        if not fault_screen(cv2, np, kind):
                            return 1
                        logger.info("User selected locked preview; serial will not reopen.")
                    elif overcurrent:
                        session.latch()
                        if not fault_screen(cv2, np, "USB OVER-CURRENT"):
                            return 1
                    elif session.latched:
                        # A preview recovery fault leaves hardware permanently locked.
                        if not fault_screen(cv2, np, "PREVIEW CAMERA LOST"):
                            return 1
                    elif not isinstance(exc, CameraFault):
                        raise
                    else:
                        session.reset_demo()
                    cap, frame = retry_preview_camera(cv2, args.camera, logger,
                                                      quit_requested=lambda: quit_key(cv2))
                    if cap is None:
                        return 1
                    # No attach/connect path exists here. Latched state persists.
        return 1 if session.latched else 0
    except KeyboardInterrupt:
        logger.info("Stopped by user")
        return 130
    except Exception as exc:
        if session.hardware:
            session.latch()
        kind = "CAMERA_FAULT" if isinstance(exc, CameraFault) else "STARTUP_OR_RUNTIME_FAULT"
        report_fault(logger, kind, exc, args.port, args.camera, started)
        logger.exception("Controller stopped")
        return 1
    finally:
        session.close()
        close_quietly(cap, "release", logger)
        if cv2 is not None:
            try:
                cv2.destroyAllWindows()
            except cv2.error:
                pass
        logger.info("Controller closed. An accepted gait may finish. Home is not an emergency stop.")


if __name__ == "__main__":
    sys.exit(main())
