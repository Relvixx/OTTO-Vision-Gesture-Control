"""Read-only fault diagnostics and fail-closed output for OTTO."""
import errno
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time
from datetime import datetime

from gesture_logic import GestureGate, NAMES


class CameraFault(RuntimeError):
    pass


class PortBusy(RuntimeError):
    pass


def setup_logger(path):
    logger = logging.getLogger("otto")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(fmt)
    logger.addHandler(console)
    try:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        log = RotatingFileHandler(path, maxBytes=256 * 1024, backupCount=2,
                                  encoding="utf-8")
        log.setFormatter(fmt)
        logger.addHandler(log)
        logger.info("Diagnostics: %s", path)
    except OSError as exc:
        logger.warning("Cannot save diagnostics: %s; console logging only", exc)
    return logger


def check_port_owner(port, run=subprocess.run):
    """Best-effort Linux check; never kill, clear or take over other processes."""
    if not sys.platform.startswith("linux") or not port:
        return
    try:
        result = run(["fuser", "--", port], capture_output=True, text=True,
                     timeout=2, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return  # pySerial still handles open errors
    if result.returncode == 0:
        pids = re.findall(r"\b[0-9]+\b", result.stdout)
        if pids:
            raise PortBusy(f"{port} already used by PID(s) {', '.join(pids)}")


def close_quietly(obj, method, logger):
    if obj is None:
        return
    try:
        getattr(obj, method)()
    except Exception as exc:
        logger.warning("Cleanup %s failed: %s", method, exc)


def camera_hint(index, exc=None):
    if isinstance(exc, OSError) and exc.errno == errno.ENODEV:
        return f"Camera {index}: ENODEV (errno 19: device unavailable)"
    if sys.platform.startswith("linux") and not Path(f"/dev/video{index}").exists():
        return f"Camera {index}: /dev/video{index} missing (device unavailable)"
    return f"Camera {index}: frame unavailable (device, driver or camera busy)"


def read_frame(cv2, cap, index):
    try:
        ok, frame = cap.read()
    except (cv2.error, OSError) as exc:
        raise CameraFault(f"{camera_hint(index, exc)}: {exc}") from exc
    if not ok or frame is None or frame.size == 0:
        raise CameraFault(camera_hint(index))
    return frame


def open_camera(cv2, index, logger):
    """One attempt, returning a tested frame. Failed handles are released."""
    cap = None
    try:
        if sys.platform.startswith("linux"):
            cap = cv2.VideoCapture(index, cv2.CAP_V4L2)
        else:
            cap = cv2.VideoCapture(index)
        if not cap.isOpened():
            raise CameraFault(f"Cannot open camera {index}: {camera_hint(index)}")
        return cap, read_frame(cv2, cap, index)
    except (CameraFault, cv2.error, OSError) as exc:
        close_quietly(cap, "release", logger)
        if isinstance(exc, CameraFault):
            raise
        raise CameraFault(f"Camera {index} open failed: {exc}") from exc
    except BaseException:
        close_quietly(cap, "release", logger)
        raise


def retry_preview_camera(cv2, index, logger, quit_requested=lambda: False,
                         sleep=time.sleep):
    """Only camera/demo/latched preview may retry. Never opens a serial port."""
    last = None
    for i, delay in enumerate((0.3, 0.6, 1.0), 1):
        logger.warning("Preview camera retry %d/3 (no hardware commands)", i)
        sleep(delay)
        if quit_requested():
            return None, None
        try:
            return open_camera(cv2, index, logger)
        except CameraFault as exc:
            last = exc
            logger.warning("%s", exc)
    raise CameraFault(f"Preview camera unavailable after 3 attempts: {last}")


class MotionSession:
    """No command queue. Once latched, hardware can never reattach in-session."""
    def __init__(self, hardware, logger):
        self.hardware = hardware
        self.logger = logger
        self.gate = GestureGate()
        self.link = None
        self.latched = False
        self.simulated_until = 0.0
        self.last_sent = "NONE"

    def attach(self, link):
        if not self.hardware or self.latched or self.link is not None:
            raise RuntimeError("Hardware attachment not permitted")
        self.link = link

    def close(self):
        link, self.link = self.link, None
        close_quietly(link, "close", self.logger)

    def latch(self):
        self.latched = True
        self.close()  # Close before diagnostics or camera recovery
        self.gate = GestureGate()

    def reset_demo(self):
        if self.hardware:
            raise RuntimeError("Hardware motion cannot be re-armed during recovery")
        self.gate = GestureGate()
        self.simulated_until = 0.0

    def step(self, pose, now):
        if self.latched:
            return "PREVIEW ONLY - MOTION LOCKED", False
        if self.hardware:
            if self.link is None:
                raise RuntimeError("Hardware link missing")
            self.link.poll()  # Serial failure propagates to the fault handler
            ready = self.link.ready
        else:
            ready = now >= self.simulated_until
        command = self.gate.update(pose, now, ready)
        if command is not None:
            self.last_sent = NAMES[command]
            if self.hardware:
                self.link.send(command)
            else:
                self.simulated_until = now + (0.5 if command == "0" else 1.5)
            self.logger.info("%s: %s %s", "ESP32" if self.hardware else "DEMO",
                             command, self.last_sent)
            ready = False
        status = self.link.status if self.hardware else ("DEMO READY" if ready else "DEMO BUSY")
        return status, ready


USB_EVENT = re.compile(r"over[- ]current|USB disconnect|uvcvideo|cp210x|ttyUSB|xhci.*reset",
                       re.IGNORECASE)
OVERCURRENT = re.compile(r"over[- ]current", re.IGNORECASE)


def kernel_snapshot(started, run=subprocess.run):
    """Best effort; normal Ubuntu users may not have access to kernel journal."""
    if not sys.platform.startswith("linux"):
        return [], "Kernel journal not supported on this OS"
    since = datetime.fromtimestamp(started).strftime("%Y-%m-%d %H:%M:%S")
    try:
        result = run(["journalctl", "-k", "--since", since, "--no-pager",
                      "-n", "250", "-o", "short-iso"], capture_output=True,
                     text=True, timeout=2, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return [], f"Kernel journal unavailable: {exc}"
    if result.returncode != 0 or "not seeing messages" in result.stderr.lower():
        return [], "Kernel journal unavailable to this user"
    lines = [line for line in result.stdout.splitlines() if USB_EVENT.search(line)]
    return lines, "Current-session kernel snapshot (best effort)"


def report_fault(logger, kind, exc, port, camera, started, snapshot=kernel_snapshot):
    logger.error("%s: %s", kind, exc)
    events, status = snapshot(started)
    logger.info("%s", status)
    overcurrent = any(OVERCURRENT.search(line) for line in events)
    if overcurrent:
        logger.critical("USB OVER-CURRENT REPORTED. Disconnect OTTO USB and servo power. Do not retry powered movement.")
    for line in events[-16:]:
        logger.info("KERNEL: %s", line[:400])
    if not events:
        logger.info("No matching events available; this does NOT rule out a USB fault.")
    if sys.platform.startswith("linux"):
        logger.info('Manual kernel check: sudo journalctl -k --since "10 minutes ago"')
    if port:
        raw = str(exc).lower()
        if (isinstance(exc, PortBusy) or getattr(exc, "errno", None) in
                (errno.EBUSY, errno.EAGAIN) or "resource busy" in raw or "exclusive lock" in raw):
            logger.warning("Close Arduino Serial Monitor / old controller; inspect: sudo fuser -v %s",
                           shlex.quote(port))
        elif getattr(exc, "errno", None) in (errno.EACCES, errno.EPERM) or "permission denied" in raw:
            logger.warning("Check serial device permissions (dialout on Ubuntu). Do not run this controller as root.")
        else:
            logger.info("Serial device check: bash run.sh --list-ports")
    if kind == "CAMERA_FAULT":
        logger.info("Selected camera index %d; inspect /dev/video* on Linux.", camera)
    return overcurrent
