"""Runs the camera and the models in a background thread."""
import sys
import threading
import time

import cv2

import config
from focus_logic import Calibrator, FocusClassifier
from session_stats import Session, save_session


def open_camera(source):
    if isinstance(source, int) and sys.platform == "win32":
        camera = cv2.VideoCapture(source, cv2.CAP_DSHOW)
        if camera.isOpened():
            return camera
    return cv2.VideoCapture(source)


def beep():
    def play():
        if sys.platform == "win32":
            import winsound
            winsound.Beep(880, 350)
        else:
            print("\a", end="", flush=True)
    threading.Thread(target=play, daemon=True).start()


class StudyEngine:
    """Feed it features; it handles calibration, breaks, alerts and time."""

    def __init__(self, session, desk_mode=False, yaw_limit=config.YAW_LIMIT,
                 focus_minutes=25, break_minutes=5, pomodoro=True, alert_seconds=10):
        self.session = session
        self.desk_mode = desk_mode
        self.yaw_limit = yaw_limit
        self.focus_seconds = focus_minutes * 60
        self.break_seconds = break_minutes * 60
        self.pomodoro = pomodoro
        self.alert_seconds = alert_seconds
        self.phase = "calibrating"           # calibrating / focus / break / paused
        self.state = "focused"
        self.pomodoros = 0
        self.phase_elapsed = 0.0
        self.distracted_for = 0.0
        self.alert = False
        self.alert_count = 0
        self.calibrator = Calibrator()
        self.classifier = None
        self._focus_used = 0.0
        self._last = None
        self._resume_to = "focus"

    def pause(self):
        if self.phase != "paused":
            self._resume_to, self.phase = self.phase, "paused"
            self.alert = False

    def resume(self):
        if self.phase == "paused":
            self.phase = self._resume_to
            self._last = None

    def start_break(self):
        self.phase, self.phase_elapsed, self.alert = "break", 0.0, False

    def end_break(self):
        self.phase, self.phase_elapsed, self._focus_used = "focus", 0.0, 0.0
        self.distracted_for, self.state = 0.0, "focused"
        if self.classifier:
            self.classifier = self._new_classifier(self.classifier.baseline)

    def recalibrate(self):
        self.calibrator, self.classifier, self.phase = Calibrator(), None, "calibrating"
        self.alert, self._last = False, None

    def _new_classifier(self, baseline):
        return FocusClassifier(baseline, self.desk_mode, self.yaw_limit)

    def step(self, features, now):
        # A long gap (laptop asleep, camera stalled) is never counted as study.
        dt = 0.0 if self._last is None else max(0.0, min(now - self._last, 1.0))
        self._last = now

        if self.phase == "paused":
            return
        if self.phase == "calibrating":
            baseline = self.calibrator.add(features, now)
            if baseline:
                self.classifier = self._new_classifier(baseline)
                self.phase = "focus"
            return
        if self.phase == "break":
            self.phase_elapsed += dt
            if self.phase_elapsed >= self.break_seconds:
                self.end_break()
                beep()
            return

        self.state = self.classifier.update(features, now)
        self.session.add(self.state, dt)
        self._focus_used += dt
        self.phase_elapsed = self._focus_used

        self.distracted_for = 0.0 if self.state == "focused" else self.distracted_for + dt
        alert = self.alert_seconds > 0 and self.distracted_for >= self.alert_seconds
        if alert and not self.alert:
            self.alert_count += 1
            beep()
        self.alert = alert

        if self.pomodoro and self._focus_used >= self.focus_seconds:
            self.pomodoros += 1
            self.start_break()
            beep()


class CameraMonitor(threading.Thread):
    def __init__(self, engine):
        super().__init__(daemon=True)
        self.engine = engine
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.annotated = None               # latest frame with drawings
        self._incoming = None               # latest frame from the browser
        self._new_frame = threading.Event()
        self.error = None
        self.ready = False
        self._latest = self._box = None
        self._new_sighting = False

    def push(self, frame):
        """Called for every frame the browser sends."""
        self._incoming = frame
        self._new_frame.set()

    def _watch_for_phone(self, detector):
        """Runs YOLO in its own thread so a slow detection never freezes the video."""
        try:
            while not self.stop_event.is_set():
                frame = self._latest
                if frame is not None:
                    box = detector.detect(frame)
                    with self.lock:
                        self._box, self._new_sighting = box, box is not None
                self.stop_event.wait(config.PHONE_EVERY_SECONDS)
        except Exception as error:
            self.error = f"Phone detection failed: {error}"
            self.stop_event.set()

    def run(self):
        face = watcher = None
        try:
            from vision_utils import FaceAnalyzer, PhoneDetector
            face, phone = FaceAnalyzer(), PhoneDetector()
            self.ready = True
            watcher = threading.Thread(target=self._watch_for_phone, args=(phone,), daemon=True)
            watcher.start()
            next_save = time.monotonic() + 30
            last_frame = time.monotonic()
            while not self.stop_event.is_set():
                if not self._new_frame.wait(0.5):
                    # Tab closed or camera blocked: save and stop.
                    if time.monotonic() - last_frame > 120:
                        raise RuntimeError("No video from the browser. Allow camera access "
                                           "and start a new session.")
                    continue
                self._new_frame.clear()
                frame = self._incoming
                last_frame = time.monotonic()
                self._latest = frame.copy()      # clean copy, without drawings
                features = face.process(frame)
                now = time.monotonic()
                with self.lock:
                    box = self._box
                    features["phone_detected"] = int(self._new_sighting)
                    self._new_sighting = False
                    self.engine.step(features, now)
                    if now >= next_save:
                        save_session(self.engine.session)
                        next_save = now + 30
                if box:
                    cv2.rectangle(frame, box[:2], box[2:], (255, 0, 0), 2)
                    cv2.putText(frame, "Phone", (box[0], max(20, box[1] - 8)),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
                self.annotated = frame
        except Exception as error:               # shown to the user in the app
            self.error = str(error)
        finally:
            self.stop_event.set()
            if watcher is not None:
                watcher.join(timeout=5)
            if face is not None:
                face.close()
            with self.lock:
                save_session(self.engine.session)

    def stop(self):
        self.stop_event.set()
        if self.is_alive():
            self.join(timeout=10)

