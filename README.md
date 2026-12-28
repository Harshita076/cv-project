# FocusVision AI

Measures how long you actually studied: focused, looking away, on your phone, away from
the desk, or with eyes closed. Everything runs on your computer; video is never saved.

## Run it (Windows)

1. Install **Python 3.11** from python.org.
2. Unzip into a **new folder** (do not copy over the old project or reuse its `venv`).
3. Double-click `setup_windows.bat` (first time only, needs internet).
4. Double-click `run_app.bat`. The app opens in your browser.
5. Press **Start session** and look at your screen for 5 seconds.

Manual alternative (macOS/Linux):

    python3.11 -m venv venv && . venv/bin/activate
    pip install -r requirements.txt
    streamlit run app.py

## Features
- Live focused time, focus score, distraction count and focus streaks
- Pomodoro focus/break timer, pause, recalibrate, distraction beep
- Daily goal, goal streak, subjects, session notes, task list
- Charts per day and per subject, session timeline, CSV export

## Models (pretrained CNNs)
| Model | Job |
|---|---|
| YOLOv8n (COCO weights) | finds a mobile phone |
| MediaPipe Face Mesh | finds the face and 468+ landmarks |

Head direction (solvePnP) and eye openness are calculated from the landmarks and compared
with **your own** calibrated position. No CNN is trained or fine-tuned in this project.

## What was wrong before
1. Head pitch jumped between +180 and -180 degrees for almost the same pose.
2. The Random Forest scored 54-57% on an unseen session and rarely recognised "focused".
3. YOLO saw the phone in only about 31% of `phone_present` samples, so the other 69%
   were training examples that looked like normal studying.
4. Unpinned requirements could install a MediaPipe without the `solutions` module.

## Accuracy
`python evaluate.py` on the two included recordings: **76.5%** and **81.9%**.
Read this with care: the limits were chosen while looking at these same two recordings,
they come from one person, and calibration uses the first "focused" samples. It also
scores single samples without the on-screen smoothing. For a fair number, record a new
session (`python collect_data.py --session session_4`) and run `evaluate.py` again.

## Limitations
- Looking away is judged by head direction; moving only your eyes is not detected.
- A phone that is hidden, very small or below the camera view can be missed.
- "Phone" stays on for 5 seconds after the last sighting.
- It measures visible behaviour, not real attention.

## Tuning
Edit `config.py`, or use the sidebar. Writing notes on paper: turn on
**I write/read on my desk**. Second monitor: raise **Head turn allowed**, or look between
both screens' midpoint while calibrating.

## Files
`app.py` study app · `monitor.py` camera thread and timers · `focus_logic.py` decisions ·
`vision_utils.py` CNN models · `session_stats.py` statistics and history ·
`realtime_monitor.py` window-only version · `config.py` settings · `tests/` run with `pytest`
