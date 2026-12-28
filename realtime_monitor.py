"""Simple webcam-window version (no browser).  Press q to stop, p to pause."""
import argparse
import time

import cv2

import config
from monitor import StudyEngine, open_camera
from session_stats import Session, fmt, save_session, summarise
from vision_utils import FaceAnalyzer, PhoneDetector


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--subject", default="General")
    parser.add_argument("--desk", action="store_true", help="writing/reading on desk")
    args = parser.parse_args()

    face, phone = FaceAnalyzer(), PhoneDetector()
    camera = open_camera(args.camera)
    if not camera.isOpened():
        raise SystemExit("Could not open webcam.")
    engine = StudyEngine(Session(args.subject), desk_mode=args.desk, pomodoro=False)
    next_phone, found = 0.0, None
    try:
        while True:
            ok, frame = camera.read()
            if not ok:
                break
            features = face.process(frame)
            now = time.monotonic()
            fresh = None
            if now >= next_phone:
                found = fresh = phone.detect(frame)
                next_phone = now + config.PHONE_EVERY_SECONDS
            features["phone_detected"] = int(fresh is not None)
            engine.step(features, now)

            stats = summarise(engine.session.segments)
            if engine.phase == "calibrating":
                label = f"Look at the screen: {engine.calibrator.progress:.0%}"
            elif engine.phase == "paused":
                label = "Paused"
            else:
                label = config.STATE_NAMES[engine.state]
            if found:
                cv2.rectangle(frame, found[:2], found[2:], (255, 0, 0), 2)
            for row, text in enumerate([label, f"Focused {fmt(stats['focused'])} / {fmt(stats['total'])}"]):
                cv2.putText(frame, text, (15, 32 + 32 * row), cv2.FONT_HERSHEY_SIMPLEX,
                            0.75, (0, 255, 0), 2)
            cv2.imshow("FocusVision AI (q = quit, p = pause)", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            if key == ord("p"):
                engine.resume() if engine.phase == "paused" else engine.pause()
    finally:
        camera.release()
        face.close()
        cv2.destroyAllWindows()
        save_session(engine.session)
    stats = summarise(engine.session.segments)
    print(f"Focused {fmt(stats['focused'])} of {fmt(stats['total'])} ({stats['focus_percent']:.0f}%)")


if __name__ == "__main__":
    main()
