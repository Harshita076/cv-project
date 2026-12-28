"""Decides what you are doing from the camera features.

No camera or CNN code here, so it can be tested on its own.
"""
import math
from statistics import median

import config


def _valid(value):
    return value is not None and not math.isnan(value)


class Calibrator:
    """Learns your normal head pose and eye opening at the start of a session."""

    def __init__(self, seconds=config.CALIBRATION_SECONDS, min_samples=10):
        self.seconds = seconds
        self.min_samples = min_samples
        self.samples = []
        self.collected = 0.0
        self._last = None

    def add(self, features, now):
        """Returns the baseline once enough face samples exist, else None."""
        if not (features["face_present"] and _valid(features["yaw"])):
            self._last = None
            return None
        if self._last is not None:
            self.collected += min(now - self._last, 0.5)
        self._last = now
        self.samples.append(features)
        if self.collected < self.seconds or len(self.samples) < self.min_samples:
            return None
        return {k: median(s[k] for s in self.samples) for k in ("yaw", "pitch", "ear")}

    @property
    def progress(self):
        return min(self.collected / self.seconds, 1.0)


class FocusClassifier:
    def __init__(self, baseline, desk_mode=False, yaw_limit=config.YAW_LIMIT):
        self.baseline = baseline
        self.desk_mode = desk_mode
        self.yaw_limit = yaw_limit
        self.state = "focused"
        self._candidate = None
        self._candidate_since = 0.0
        self._phone_seen = None
        self._eyes_closed_since = None

    def raw_state(self, f, now):
        """The state suggested by this moment alone, before smoothing."""
        if f["phone_detected"]:
            self._phone_seen = now
        if self._phone_seen is not None and now - self._phone_seen <= config.PHONE_MEMORY_SECONDS:
            return "phone"
        if not f["face_present"]:
            self._eyes_closed_since = None
            return "away"
        if not _valid(f["yaw"]):
            return "looking_away"

        yaw = f["yaw"] - self.baseline["yaw"]
        pitch = f["pitch"] - self.baseline["pitch"]   # positive = looking down
        down_limit = config.PITCH_DOWN_LIMIT_DESK if self.desk_mode else config.PITCH_DOWN_LIMIT
        if abs(yaw) > self.yaw_limit or pitch > down_limit or pitch < -config.PITCH_UP_LIMIT:
            self._eyes_closed_since = None
            return "looking_away"

        # Looking down narrows the eyes, so desk mode skips this check when head is lowered.
        head_lowered = self.desk_mode and pitch > config.PITCH_DOWN_LIMIT
        closed = f["ear"] < self.baseline["ear"] * config.EYES_CLOSED_RATIO
        if closed and not head_lowered:
            if self._eyes_closed_since is None:
                self._eyes_closed_since = now
            if now - self._eyes_closed_since >= config.EYES_CLOSED_SECONDS:
                return "eyes_closed"
        else:
            self._eyes_closed_since = None
        return "focused"

    def update(self, features, now):
        new = self.raw_state(features, now)
        if new == self.state:
            self._candidate = None
        else:
            if new != self._candidate:
                self._candidate, self._candidate_since = new, now
            if now - self._candidate_since >= config.SWITCH_DELAY[new]:
                self.state, self._candidate = new, None
        return self.state
