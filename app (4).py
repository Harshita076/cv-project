"""FocusVision AI study app.  Run with:  streamlit run app.py"""
import io
import math
import os
import struct
import time
import wave
from datetime import date, datetime
from html import escape

import av
import pandas as pd
import streamlit as st
from streamlit_webrtc import VideoProcessorBase, webrtc_streamer

import config
import ui
from monitor import CameraMonitor, StudyEngine
from session_stats import (Session, day_streak, fmt, focused_by_day, load_json,
                           save_json, save_session, summarise)

os.environ["TZ"] = "Asia/Kolkata"     # cloud servers run on UTC
if hasattr(time, "tzset"):
    time.tzset()

st.config.set_option("theme.primaryColor", ui.PINK)   # toggles and sliders
st.set_page_config(page_title="FocusVision AI", page_icon="👁️", layout="wide")

st.session_state.setdefault("monitor", None)   # one per browser tab
monitor = st.session_state.monitor
running = monitor is not None and monitor.is_alive()


class Relay(VideoProcessorBase):
    """Passes browser frames to the monitor and shows its drawings."""

    def __init__(self):
        self.monitor = None

    def recv(self, frame):
        img = frame.to_ndarray(format="bgr24")
        out = img
        if self.monitor is not None:
            self.monitor.push(img.copy())
            if self.monitor.annotated is not None:
                out = self.monitor.annotated
        return av.VideoFrame.from_ndarray(out, format="bgr24")


@st.cache_data
def beep_sound():
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as sound:
        sound.setnchannels(1)
        sound.setsampwidth(2)
        sound.setframerate(22050)
        sound.writeframes(b"".join(
            struct.pack("<h", int(12000 * math.sin(2 * math.pi * 880 * i / 22050)))
            for i in range(7700)))
    return buffer.getvalue()


settings = {"goal": 120, "focus": 25, "break": 5, "pomodoro": True, "desk": False,
            "yaw": int(config.YAW_LIMIT), "alert": 10, "subject": "General",
            "name": "Harshita", "dark": False}
settings.update(load_json("settings.json", {}))
history = load_json("sessions.json", [])
tasks = load_json("tasks.json", [])
NAMES = config.STATE_NAMES
PAGES = {"Dashboard": ":material/dashboard:", "Tracking": ":material/videocam:",
         "Analytics": ":material/monitoring:", "Tasks": ":material/checklist:",
         "Settings": ":material/settings:"}
st.session_state.setdefault("page", "Dashboard")


def remember(**changes):
    settings.update(changes)
    save_json("settings.json", settings)


def go_to(page):
    st.session_state.page = page


def start_session():
    current = st.session_state.monitor
    if current is None or not current.is_alive():
        engine = StudyEngine(
            Session(settings["subject"].strip() or "General"),
            desk_mode=settings["desk"], yaw_limit=settings["yaw"],
            focus_minutes=settings["focus"], break_minutes=settings["break"],
            pomodoro=settings["pomodoro"], alert_seconds=settings["alert"])
        st.session_state.monitor = CameraMonitor(engine)
        st.session_state.monitor.start()
    go_to("Tracking")


theme = "dark" if st.session_state.get("dark", settings["dark"]) else "light"
ui.apply_theme(theme)
totals = focused_by_day(history)
goal = settings["goal"] * 60
today_key = date.today().isoformat()
today_focus = totals.get(today_key, 0)
todays = [s for s in history if s["started"][:10] == today_key]

# ------------------------------------------------------------------ Sidebar
with st.sidebar:
    st.markdown("## 👁️ FocusVision")
    st.button("Session running" if running else "Start new session", type="secondary",
              icon=":material/add_circle:", on_click=start_session, width="stretch")
    for name, icon in PAGES.items():
        st.button(name, icon=icon, on_click=go_to, args=(name,), width="stretch",
                  type="primary" if st.session_state.page == name else "secondary")
    ui.card(f'<b>{fmt(today_focus)}</b> <span class="muted">of {fmt(goal)}</span>'
            f'{ui.progress(today_focus, goal)}<span class="muted">Video is analysed live and not saved.</span>',
            title="Daily goal")
    # Kept in the sidebar so tracking continues while you change pages.
    ctx = webrtc_streamer(
        key="camera",
        video_processor_factory=Relay,
        desired_playing_state=running,
        media_stream_constraints={"video": {"width": 640, "height": 480}, "audio": False},
        rtc_configuration={"iceServers": [{"urls": ["stun:stun.l.google.com:19302"]}]},
    )
    if ctx.video_processor:
        ctx.video_processor.monitor = monitor
    dark = st.toggle("Dark theme", settings["dark"], key="dark")
    if dark != settings["dark"]:
        remember(dark=dark)

page = st.session_state.page


# ------------------------------------------------------------------ Dashboard
def dashboard():
    main, side = st.columns([2.7, 1.15], gap="medium")
    today_stats = [summarise(s["segments"]) for s in todays]
    seconds = {k: sum(m["seconds"][k] for m in today_stats) for k in NAMES}
    monitored = sum(seconds.values())
    week = ui.last_days(totals)
    open_tasks = [t for t in tasks if not t["done"]]
    hour = datetime.now().hour
    greeting = "Good morning" if hour < 12 else "Good afternoon" if hour < 17 else "Good evening"

    with main:
        ui.banner(greeting, settings["name"], "Check your study focus &amp; progress")
        ui.stat_cards([(len(todays), "Sessions today"), (fmt(today_focus), "Focused today"),
                       (sum(m["distractions"] for m in today_stats), "Distractions")])
        left, right = st.columns([1.35, 1])
        with left:
            ui.card(ui.line_chart(week, theme), title="Focused time, last 7 days")
        with right:
            percent = 100 * seconds["focused"] / monitored if monitored else 0
            ui.card(f'<div style="text-align:center">{ui.donut(percent, theme)}</div>'
                    f'{ui.state_legend(seconds, NAMES)}', title="Today's focus score")
        left, right = st.columns([1.35, 1])
        with left:
            ui.card(ui.bar_chart([(f"{d:%a}", v) for d, v in week], theme)
                    + f'<span class="muted">Week total: {fmt(sum(v for _, v in week))} · '
                      f'Goal streak: {day_streak(history, settings["goal"])} days</span>', title="This week")
        with right:
            ui.card(ui.session_rows(history), title="Recent sessions")

    with side:
        ui.card(f'<div style="display:flex;gap:14px;align-items:center">'
                f'<div class="avatar">{escape(settings["name"][:1].upper() or "?")}</div><div>'
                f'<b>{greeting}, {escape(settings["name"])}</b><br><span class="muted">'
                f'{len(open_tasks)} open study task(s)</span></div></div>', title="My profile")
        rows = "".join(f'<div class="row">{escape(t["text"])}</div>' for t in open_tasks[:4])
        ui.card(ui.month_calendar(totals, goal)
                + (rows or '<p class="muted">No open tasks.</p>'), title="My study calendar")
        st.button("Manage tasks", on_click=go_to, args=("Tasks",), width="stretch")


# ------------------------------------------------------------------ Tracking
def tracking():
    st.subheader("Live tracking")
    if not running:
        if monitor is not None and monitor.error:
            st.error(monitor.error)
        ui.card("Sit as you normally study and <b>look at your screen for the first 5 seconds</b> "
                "so the app can learn your normal position.")
        subject = st.text_input("Subject / topic", settings["subject"])
        if subject != settings["subject"]:
            remember(subject=subject)
        st.button("▶ Start session", type="primary", on_click=start_session)
        if monitor is not None and monitor.engine.session.segments:
            last = summarise(monitor.engine.session.segments)
            ui.card(f'{fmt(last["focused"])} focused out of {fmt(last["total"])} '
                    f'({last["focus_percent"]:.0f}%)', title="Last session")
            note = st.text_input("What did you study? (saved with the session)",
                                 monitor.engine.session.note)
            if st.button("Save note"):
                monitor.engine.session.note = note
                save_session(monitor.engine.session)
                st.toast("Note saved")
        return

    engine = monitor.engine
    c1, c2, c3, c4 = st.columns(4)
    if c1.button("⏸ Pause / ▶ Resume", width="stretch"):
        with monitor.lock:
            engine.resume() if engine.phase == "paused" else engine.pause()
    if c2.button("☕ Start / end break", width="stretch"):
        with monitor.lock:
            if engine.phase == "break":
                engine.end_break()
            elif engine.phase == "focus":
                engine.start_break()
    if c3.button("🎯 Recalibrate", width="stretch"):
        with monitor.lock:
            engine.recalibrate()
    if c4.button("⏹ Stop and save", type="primary", width="stretch"):
        monitor.stop()
        st.rerun()

    @st.fragment(run_every=1.0)
    def live_panel():
        if not monitor.is_alive():
            st.rerun()
        if not monitor.ready:
            ui.card("Loading the models and opening the camera...")
            return
        with monitor.lock:
            phase, state = engine.phase, engine.state
            stats = summarise(engine.session.segments)
            elapsed, pomodoros = engine.phase_elapsed, engine.pomodoros
            alert, ready = engine.alert, engine.calibrator.progress
        color = ui.STATE_COLORS[state]
        if phase == "calibrating":
            status, color = f"Calibrating {ready:.0%}: look at your screen", ui.PURPLE
        elif phase == "paused":
            status, color = "Paused. Nothing is being counted.", ui.PURPLE
        elif phase == "break":
            status, color = f"Break time: {fmt(max(0, engine.break_seconds - elapsed))} left", ui.PURPLE
        else:
            status = "Come back to your work!" if alert else NAMES[state]
        ui.card(f'<span class="dot" style="background:{color}"></span><b>{status}</b>')
        ui.card(f'<div style="text-align:center">{ui.donut(stats["focus_percent"], theme, "Focus score")}</div>')
        ui.stat_cards([(fmt(stats["focused"]), "Focused"), (fmt(stats["total"]), "Monitored"),
                       (stats["distractions"], "Distractions"), (pomodoros, "Pomodoros")])
        if alert:
            st.audio(beep_sound(), format="audio/wav", autoplay=True)
        if settings["pomodoro"] and phase == "focus":
            ui.card(f'Next break in {fmt(max(0, engine.focus_seconds - elapsed))}'
                    f'{ui.progress(elapsed, engine.focus_seconds)}')

    st.caption("Your camera preview is in the sidebar.")
    live_panel()


# ------------------------------------------------------------------ Analytics
def analytics():
    st.subheader("Analytics")
    if not history:
        ui.card("Finish a session to see statistics here.")
        return
    ui.stat_cards([(fmt(sum(totals.values())), "All-time focused"), (len(history), "Sessions"),
                   (day_streak(history, settings["goal"]), "Goal streak (days)")])
    rows, subjects = [], {}
    for s in history:
        m = summarise(s["segments"])
        subjects[s["subject"]] = subjects.get(s["subject"], 0) + m["focused"]
        rows.append({"Date": s["started"].replace("T", " "), "Subject": s["subject"],
                     "Monitored (min)": round(m["total"] / 60, 1),
                     "Focused (min)": round(m["focused"] / 60, 1),
                     "Focus %": round(m["focus_percent"]),
                     "Longest streak (min)": round(m["longest_streak"] / 60, 1),
                     "Distractions": m["distractions"], "Phone pickups": m["phone_pickups"],
                     "Note": s.get("note", "")})
    left, right = st.columns(2)
    with left:
        ui.card(ui.line_chart(ui.last_days(totals), theme), title="Focused time, last 7 days")
    with right:
        top = sorted(subjects.items(), key=lambda item: -item[1])
        ui.card(ui.bar_chart(top, theme), title="Top subjects")

    index = st.selectbox("Session report", range(len(history) - 1, -1, -1),
                         format_func=lambda i: f"{rows[i]['Date']}  |  {rows[i]['Subject']}")
    m = summarise(history[index]["segments"])
    ui.stat_cards([(f"{m['focus_percent']:.0f}%", "Focus score"),
                   (fmt(m["longest_streak"]), "Longest streak"),
                   (fmt(m["average_streak"]), "Average streak"),
                   (m["phone_pickups"], "Phone pickups")])
    ui.card(ui.timeline(history[index]["segments"], NAMES), title="Session timeline")
    detail = "".join(f"<tr><td>{escape(str(k))}</td><td>{escape(str(v))}</td></tr>"
                     for k, v in rows[index].items())
    ui.card(f'<table class="t">{detail}</table>{ui.state_legend(m["seconds"], NAMES)}', title="Details")
    st.download_button("Download all sessions (CSV)", pd.DataFrame(rows).to_csv(index=False),
                       "focusvision_history.csv", "text/csv")


# ------------------------------------------------------------------ Tasks
def task_page():
    st.subheader("Study tasks")
    with st.form("add_task", clear_on_submit=True):
        text = st.text_input("New study task")
        if st.form_submit_button("Add task") and text.strip():
            tasks.append({"text": text.strip(), "done": False})
            save_json("tasks.json", tasks)
    for i, task in enumerate(tasks):
        done = st.checkbox(task["text"], task["done"], key=f"task_{i}_{task['text']}")
        if done != task["done"]:
            task["done"] = done
            save_json("tasks.json", tasks)
    if tasks:
        st.caption(f"{sum(t['done'] for t in tasks)} of {len(tasks)} done")
        if st.button("Clear completed"):
            save_json("tasks.json", [t for t in tasks if not t["done"]])
            st.rerun()


# ------------------------------------------------------------------ Settings
def settings_page():
    st.subheader("Settings")
    if running:
        st.info("Stop the session to change the tracking settings.")
    left, right = st.columns(2)
    with left:
        new = {
            "name": st.text_input("Your name", settings["name"]),
            "goal": st.number_input("Daily focus goal (minutes)", 5, 900, settings["goal"], 5),
            "pomodoro": st.toggle("Pomodoro breaks", settings["pomodoro"], disabled=running),
            "focus": st.number_input("Focus block (minutes)", 1, 120, settings["focus"], disabled=running),
            "break": st.number_input("Break (minutes)", 1, 60, settings["break"], disabled=running),
        }
    with right:
        new |= {
            "desk": st.toggle("I write/read on my desk", settings["desk"], disabled=running,
                              help="Looking down is then treated as studying."),
            "yaw": st.slider("Head turn allowed (degrees)", 15, 45, settings["yaw"], disabled=running,
                             help="Increase if you use a second monitor."),
            "alert": st.slider("Beep after distracted for (seconds, 0 = off)", 0, 60,
                               settings["alert"], disabled=running),
        }
    if any(settings[k] != v for k, v in new.items()):
        remember(**new)
        st.rerun()


{"Dashboard": dashboard, "Tracking": tracking, "Analytics": analytics,
 "Tasks": task_page, "Settings": settings_page}[page]()
