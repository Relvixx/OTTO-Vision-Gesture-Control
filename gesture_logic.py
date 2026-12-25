"""Pure geometry and gesture gating. No camera or serial dependencies."""
import math
from dataclasses import dataclass

NAMES = {"1": "WALK FORWARD", "2": "WALK BACKWARD", "3": "TURN LEFT",
         "4": "TURN RIGHT", "0": "HOME", "?": "UNKNOWN", None: "NO HAND"}
FINGERS = ((5, 6, 7, 8), (9, 10, 11, 12), (13, 14, 15, 16), (17, 18, 19, 20))


# Distances are evaluated in pixels: x and y use the same physical scale.
# These pilot thresholds intentionally leave an uncertain band between
# curled and extended fingers. Retest before connecting hardware.
EXTENDED_STRAIGHTNESS = 0.80
EXTENDED_RADIAL_GAIN = 0.38
CURLED_STRAIGHTNESS = 0.70
CURLED_RADIAL_GAIN = 0.12
PINCH_MAX = 0.22
PINCH_CLEAR = 0.30


@dataclass(frozen=True)
class GestureReading:
    command: str
    states: tuple[str, str, str, str]
    pinch_ratio: float | None
    straightness: tuple[float, ...] = ()
    radial_gain: tuple[float, ...] = ()


def finger_geometry(points, indices):
    """Shape and outward reach, invariant to in-plane rotation and scale."""
    a, b, c, d = (points[i] for i in indices)
    chain = math.dist(a,b) + math.dist(b,c) + math.dist(c,d)
    if chain <= 1e-8:
        return "?", 0.0, 0.0
    straightness = math.dist(a,d) / chain
    radial_gain = (math.dist(points[0],d) - math.dist(points[0],a)) / chain
    if straightness >= EXTENDED_STRAIGHTNESS and radial_gain >= EXTENDED_RADIAL_GAIN:
        state = "U"
    elif straightness <= CURLED_STRAIGHTNESS or radial_gain <= CURLED_RADIAL_GAIN:
        state = "D"
    else:
        state = "?"
    return state, straightness, radial_gain


def classify_with_details(points):
    """Use aspect-corrected 2D image landmarks (not raw normalized X/Y).

    No forced classification if pose is ambiguous. Pinch is measured relative
    to the larger of palm length and width, so a narrow angled palm does not
    artificially inflate the ratio.
    """
    invalid = GestureReading("?", ("?",)*4, None)
    if len(points) != 21 or not points or len(points[0]) not in (2,3):
        return invalid
    if not all(len(p) == len(points[0]) and all(math.isfinite(v) for v in p) for p in points):
        return invalid
    palm_length = math.dist(points[0], points[9])
    palm_width = math.dist(points[5], points[17])
    scale = max(palm_length, palm_width)
    if min(palm_length, palm_width) < 1e-8 or scale < 1e-8:
        return invalid
    # If the palm is extremely edge-on or degenerate, reject it.
    if palm_width / palm_length < 0.16 or palm_length / palm_width < 0.20:
        return invalid
    geometry = tuple(finger_geometry(points, f) for f in FINGERS)
    states = tuple(g[0] for g in geometry)
    ratio = math.dist(points[4], points[8]) / scale
    command = "?"
    # Pinch takes precedence: a nearly extended index can still form a
    # valid pinch (observed in the 25-second screen-recording pose).
    if ratio <= PINCH_MAX and states[1:] == ("U","U","U"):
        command = "4"
    elif states == ("U","U","U","U") and ratio >= PINCH_CLEAR:
        command = "1"
    elif states == ("D","D","D","D"):
        command = "0"
    elif states == ("U","D","D","D"):
        command = "2"
    elif states == ("U","U","D","D"):
        command = "3"
    return GestureReading(command, states, ratio,
                          tuple(g[1] for g in geometry),
                          tuple(g[2] for g in geometry))


def classify(points):
    return classify_with_details(points).command


@dataclass
class GestureGate:
    """Hold-to-move with one outstanding request and fresh observations."""
    stable_seconds: float = 0.40
    neutral_seconds: float = 0.35
    max_frame_gap: float = 0.75
    last: str | None = "?"
    since: float = 0.0
    home_sent: bool = False
    armed: bool = False
    last_frame: float | None = None

    def update(self, gesture, now, ready):
        if (self.last_frame is not None and
                (now < self.last_frame or now - self.last_frame > self.max_frame_gap)):
            self.armed = False
            self.last = "?"
            self.since = now
            self.home_sent = False
        self.last_frame = now
        if gesture != self.last:
            self.last = gesture
            self.since = now
            self.home_sent = False
        elapsed = now - self.since
        if gesture in (None, "0"):
            if elapsed >= self.neutral_seconds:
                self.armed = True
                if ready and gesture == "0" and not self.home_sent:
                    self.home_sent = True
                    return "0"
            return None
        if gesture not in ("1", "2", "3", "4"):
            return None
        if self.armed and ready and elapsed >= self.stable_seconds:
            return gesture
        return None
