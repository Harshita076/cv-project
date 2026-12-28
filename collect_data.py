"""Record labelled samples so you can measure accuracy with evaluate.py.

Keys: 1 focused | 2 looking_away | 3 phone_present | 4 away_from_camera | q save
Start on label 1 and look at the screen for the first few seconds.
"""
import argparse
import re
import time

import cv2
import pandas as pd

import config
from monitor import open_camera
from vision_utils import FaceAnalyzer, PhoneDetector

LABELS = {"1": "focused", "2": "looking_away", "3": "phone_present", "4": "away_from_camera"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--session", required=True, help="example: session_4")
    parser.add_argument("--camera", type=int, default=0)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.session):
        raise SystemExit("Use a simple session name such as session_4")
    output = config.DATASET_DIR / f"{args.session}.csv"
    if output.exists():
        raise SystemExit(f"{output.name} already exists. Choose a new session name.")

    face, phone = FaceAnalyzer(), PhoneDetector()
    camera = open_camera(args.camera)
    if not camera.isOpened():
        raise SystemExit("Could not open webcam.")
    rows, label, last = [], "focused", 0.0
    try:
        while True:
            ok, frame = camera.read()
            if not ok:
                break
            now = time.time()
            if now - last >= 0.5:
                features = face.process(frame)
                features["phone_detected"] = int(phone.detect(frame) is not None)
                rows.append({"time": now, **features, "label": label})
                last = now
            cv2.putText(frame, f"{label}  ({len(rows)} samples)", (15, 32),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.imshow("Data collection (1-4 = label, q = save)", frame)
            key = chr(cv2.waitKey(1) & 0xFF)
            if key in LABELS:
                label = LABELS[key]
            elif key == "q":
                break
    finally:
        camera.release()
        face.close()
        cv2.destroyAllWindows()
    if rows:
        config.DATASET_DIR.mkdir(exist_ok=True)
        pd.DataFrame(rows).to_csv(output, index=False)
        print(f"Saved {len(rows)} samples to {output}")


if __name__ == "__main__":
    main()
