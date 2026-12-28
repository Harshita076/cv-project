"""Measure accuracy on labelled recordings in dataset/.  Run: python evaluate.py"""
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report

import config
from focus_logic import FocusClassifier

NAMES = {"focused": "focused", "looking_away": "looking_away", "eyes_closed": "looking_away",
         "phone": "phone_present", "away": "away_from_camera"}


def load(path):
    df = pd.read_csv(path)
    # Recordings from the old code have pitch near +/-180; convert to the new angles.
    if df["pitch"].abs().median() > 90:
        df["pitch"] = df["pitch"] % 360 - 180
        df.loc[df["roll"].abs() > 90, ["yaw", "pitch", "roll"]] = float("nan")
    return df


def predict(df):
    calibration = df[(df.label == "focused") & (df.face_present == 1)].dropna(subset=["yaw"]).head(10)
    if calibration.empty:
        raise ValueError("needs some 'focused' samples for calibration")
    classifier = FocusClassifier(calibration[["yaw", "pitch", "ear"]].median().to_dict())
    times = df["time"] if "time" in df else [i * 0.5 for i in range(len(df))]
    # Unsmoothed per-sample decision (phone memory and eye timer included).
    return [NAMES[classifier.raw_state(row, t)] for row, t in zip(df.to_dict("records"), times)]


def main():
    for path in sorted(config.DATASET_DIR.glob("*.csv")):
        df = load(path)
        predicted = predict(df)
        print(f"\n=== {path.name}: accuracy {accuracy_score(df.label, predicted):.1%} ===")
        print(classification_report(df.label, predicted, zero_division=0))


if __name__ == "__main__":
    main()
