"""All tunable settings in one place."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATASET_DIR = ROOT / "dataset"      # labelled recordings used by evaluate.py
DATA_DIR = ROOT / "data"            # your study history, tasks and settings

YOLO_MODEL = str(ROOT / "yolov8n.pt")
PHONE_CLASS_ID = 67                 # COCO class "cell phone"
PHONE_CONFIDENCE = 0.25
PHONE_IMAGE_SIZE = 640
PHONE_EVERY_SECONDS = 0.4           # YOLO is slow, so do not run it on every frame
PHONE_MEMORY_SECONDS = 5.0          # keep "phone" active after the last sighting

CALIBRATION_SECONDS = 5.0
YAW_LIMIT = 25.0                    # degrees left/right from your normal pose
PITCH_DOWN_LIMIT = 22.0
PITCH_DOWN_LIMIT_DESK = 45.0        # "writing / reading on desk" mode
PITCH_UP_LIMIT = 15.0
EYES_CLOSED_RATIO = 0.55            # fraction of your normal eye opening
EYES_CLOSED_SECONDS = 3.0

# A new state must last this long before it is accepted (stops flickering).
SWITCH_DELAY = {
    "focused": 0.5,
    "looking_away": 1.5,
    "phone": 0.0,
    "away": 2.0,
    "eyes_closed": 0.0,
}

STATE_NAMES = {
    "focused": "Focused",
    "looking_away": "Looking away",
    "phone": "Using phone",
    "away": "Away from desk",
    "eyes_closed": "Eyes closed",
}
