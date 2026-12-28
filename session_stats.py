"""Time accounting, statistics and saved history."""
import json
import os
from datetime import date, datetime, timedelta

import config

STATES = list(config.STATE_NAMES)


class Session:
    """A study session stored as segments: [state, start_second, end_second].

    Time is counted only while monitoring (not during pause, break or calibration).
    """

    def __init__(self, subject="General", note=""):
        self.id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        self.started = datetime.now().isoformat(timespec="seconds")
        self.subject = subject
        self.note = note
        self.segments = []
        self.clock = 0.0

    def add(self, state, seconds):
        if seconds <= 0:
            return
        end = self.clock + seconds
        if self.segments and self.segments[-1][0] == state:
            self.segments[-1][2] = end
        else:
            self.segments.append([state, self.clock, end])
        self.clock = end

    def to_dict(self):
        return {"id": self.id, "started": self.started, "subject": self.subject,
                "note": self.note, "segments": [list(s) for s in self.segments]}


def summarise(segments):
    seconds = {s: 0.0 for s in STATES}
    for state, start, end in segments:
        seconds[state] += end - start
    total = sum(seconds.values())
    focus_runs = [end - start for state, start, end in segments if state == "focused"]
    distractions = [s for s in segments if s[0] != "focused"]
    return {
        "total": total,
        "focused": seconds["focused"],
        "focus_percent": 100 * seconds["focused"] / total if total else 0.0,
        "longest_streak": max(focus_runs, default=0.0),
        "average_streak": sum(focus_runs) / len(focus_runs) if focus_runs else 0.0,
        "distractions": len(distractions),
        "phone_pickups": sum(1 for s in segments if s[0] == "phone"),
        "seconds": seconds,
    }


def fmt(seconds):
    seconds = int(round(seconds))
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return f"{hours}h {minutes:02d}m"
    return f"{minutes}m {secs:02d}s"


def focused_by_day(sessions):
    totals = {}
    for s in sessions:
        day = s["started"][:10]
        totals[day] = totals.get(day, 0.0) + summarise(s["segments"])["focused"]
    return totals


def day_streak(sessions, goal_minutes, today=None):
    """Consecutive days that reached the goal. Today does not break it if unfinished."""
    totals = focused_by_day(sessions)
    day = today or date.today()
    if totals.get(day.isoformat(), 0) < goal_minutes * 60:
        day -= timedelta(days=1)
    streak = 0
    while totals.get(day.isoformat(), 0) >= goal_minutes * 60:
        streak += 1
        day -= timedelta(days=1)
    return streak


# ---------- saved files ----------

def load_json(name, default):
    path = config.DATA_DIR / name
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except (json.JSONDecodeError, OSError):
        if path.exists():                       # keep the damaged file for recovery
            os.replace(path, path.with_suffix(".damaged"))
        return default


def save_json(name, value):
    config.DATA_DIR.mkdir(exist_ok=True)
    path = config.DATA_DIR / name
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, indent=1), encoding="utf-8")
    os.replace(temp, path)


def save_session(session):
    """Insert or update one session in the history."""
    if not session.segments:
        return
    history = [s for s in load_json("sessions.json", []) if s["id"] != session.id]
    history.append(session.to_dict())
    save_json("sessions.json", history)
