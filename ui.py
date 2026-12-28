"""Look of the app: colour themes, CSS and the HTML/SVG cards."""
import base64
import calendar
from datetime import date, timedelta
from html import escape

import streamlit as st

from session_stats import fmt, summarise

THEMES = {
    "light": {"page": "#f7f3fc", "side": "#f3e3fb", "card": "#ffffff", "soft": "#f6f0fc",
              "text": "#232238", "muted": "#85819c", "line": "#ece6f4",
              "shadow": "0 6px 22px rgba(122,62,170,.10)"},
    "dark": {"page": "#1f2140", "side": "#232648", "card": "#2a2d52", "soft": "#343761",
             "text": "#f4f2ff", "muted": "#a7a6c9", "line": "#3d406b",
             "shadow": "0 6px 22px rgba(0,0,0,.25)"},
}
PINK, PURPLE = "#ee4fb0", "#9b6bf2"
GRADIENT = f"linear-gradient(90deg,{PURPLE},{PINK})"
STATE_COLORS = {"focused": "#2fbf8f", "looking_away": "#f0a93b", "phone": "#ee4f7a",
                "away": "#9a98b8", "eyes_closed": "#9b6bf2"}


def apply_theme(name):
    t = THEMES[name]
    st.html(f"""<style>
    .stApp, [data-testid="stHeader"] {{background:{t['page']}; color:{t['text']};}}
    [data-testid="stSidebar"] {{background:{t['side']};}}
    .block-container {{padding-top:2.6rem; max-width:1400px;}}
    .stApp h1,.stApp h2,.stApp h3,.stApp p,.stApp label,.stApp summary,
    [data-testid="stMetricValue"],[data-testid="stWidgetLabel"] * {{color:{t['text']};}}
    .stButton button,.stDownloadButton button,[data-testid="stFormSubmitButton"] button
      {{background:{t['card']}; color:{t['text']}; border:1px solid {t['line']}; border-radius:14px;}}
    .stButton button:hover,.stDownloadButton button:hover {{border-color:{PINK}; color:{PINK};}}
    .stButton button[kind="primary"], .stButton button[data-testid="stBaseButton-primary"]
      {{background:{GRADIENT}; color:#fff; border:0;}}
    .stButton button[kind="primary"] p {{color:#fff;}}
    [data-testid="stSidebar"] .stButton button {{justify-content:flex-start; background:transparent; border:0;}}
    [data-testid="stSidebar"] .stButton button[kind="primary"] {{background:{GRADIENT};}}
    [data-baseweb="input"],[data-baseweb="base-input"],[data-baseweb="select"]>div,
    [data-testid="stNumberInput"] button,[data-testid="stForm"]
      {{background:{t['card']} !important; border-color:{t['line']} !important;}}
    [data-testid="stTextInputRootElement"],[data-testid="stTextInputRootElement"] *,
    [data-testid="stNumberInputContainer"],[data-testid="stNumberInputContainer"] *,
    [data-testid="stSelectbox"] div[role="group"], .stApp input
      {{background-color:{t['card']} !important;}}
    [data-testid="stSelectbox"] * {{color:{t['text']} !important; background-color:{t['card']};}}
    [data-testid="stSelectboxVirtualDropdown"], [data-testid="stSelectboxVirtualDropdown"] *
      {{background-color:{t['card']}; color:{t['text']};}}
    [data-testid="stSidebar"] .stButton button > div {{justify-content:flex-start; width:100%;}}
    .stApp input,[data-baseweb="select"] * {{color:{t['text']} !important; -webkit-text-fill-color:{t['text']};}}
    [data-baseweb="popover"] ul, [data-baseweb="popover"] li {{background:{t['card']}; color:{t['text']};}}
    .card {{background:{t['card']}; border-radius:20px; padding:18px 20px; box-shadow:{t['shadow']};
            margin-bottom:4px; color:{t['text']}; font-size:14px;}}
    .card h4 {{margin:0 0 12px; padding:0; font-size:15px; color:{t['text']};}}
    .muted {{color:{t['muted']}; font-size:12px;}}
    .banner {{display:flex; justify-content:space-between; align-items:center; gap:12px;
              background:linear-gradient(120deg,{t['card']} 55%,{t['soft']});}}
    .banner b {{font-size:20px; display:block; margin:4px 0;}}
    .stats {{display:grid; grid-template-columns:repeat(auto-fit,minmax(130px,1fr)); gap:14px;}}
    .stat {{display:flex; gap:12px; align-items:center;}}
    .stat b {{font-size:19px; display:block;}}
    .row {{display:flex; justify-content:space-between; gap:10px; align-items:center;
           background:{t['soft']}; border-radius:14px; padding:10px 14px; margin-top:8px;}}
    .pill {{background:{GRADIENT}; color:#fff; border-radius:20px; padding:3px 12px; font-size:12px; white-space:nowrap;}}
    .dot {{display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:7px;}}
    .avatar {{width:52px; height:52px; border-radius:50%; background:{GRADIENT}; color:#fff;
              display:flex; align-items:center; justify-content:center; font-size:22px; flex:none;}}
    .cal {{display:grid; grid-template-columns:repeat(7,1fr); gap:5px; text-align:center; font-size:12px;}}
    .cal span {{padding:4px 0; border-radius:50%;}}
    .cal .studied {{background:{t['soft']}; color:{PINK}; font-weight:700;}}
    .cal .goal {{background:{GRADIENT}; color:#fff; font-weight:700;}}
    .cal .today {{outline:2px solid {PINK};}}
    .bar {{height:8px; border-radius:8px; background:{t['soft']}; overflow:hidden; margin:8px 0;}}
    .bar i {{display:block; height:100%; background:{GRADIENT};}}
    table.t {{width:100%; border-collapse:collapse; font-size:13px;}}
    table.t th,table.t td {{text-align:left; padding:8px; border-bottom:1px solid {t['line']};}}
    </style>""")


def card(body, title=None, css=""):
    heading = f"<h4>{title}</h4>" if title else ""
    st.html(f'<div class="card {css}">{heading}{body}</div>')


def _img(svg, style="width:100%"):
    data = base64.b64encode(svg.encode()).decode()
    return f'<img src="data:image/svg+xml;base64,{data}" style="{style}" alt="">'


def _svg(width, height, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" '
            f'height="{height}" font-family="sans-serif"><defs><linearGradient id="g" x1="0" y1="1" x2="1" y2="0">'
            f'<stop offset="0" stop-color="{PURPLE}"/><stop offset="1" stop-color="{PINK}"/>'
            f'</linearGradient></defs>{body}</svg>')


def banner(greeting, name, line):
    art = _svg(190, 100, (
        '<rect x="8" y="14" width="30" height="34" rx="4" fill="#f4a6d7" transform="rotate(-10 23 31)"/>'
        '<rect x="42" y="50" width="30" height="34" rx="4" fill="url(#g)" transform="rotate(9 57 67)"/>'
        '<rect x="92" y="18" width="84" height="56" rx="7" fill="url(#g)"/>'
        '<path d="M103 48 l13 12 l26 -28" stroke="#fff" stroke-width="7" fill="none" stroke-linecap="round"/>'
        '<rect x="80" y="78" width="108" height="8" rx="4" fill="#b9a7e8"/>'))
    card(f'<div><span class="muted">{greeting}, {escape(name)}</span><b>{line}</b>'
         f'<span class="muted">Have a good study day</span></div>{_img(art, "width:180px")}', css="banner")


def stat_cards(items):
    """items: list of (value, label)."""
    spark = _img(_svg(34, 30, "".join(
        f'<rect x="{i * 7}" y="{30 - h}" width="3" height="{h}" rx="1.5" fill="url(#g)"/>'
        for i, h in enumerate((14, 24, 10, 28, 18)))), "width:34px")
    st.html('<div class="stats">' + "".join(
        f'<div class="card stat">{spark}<div><b>{value}</b><span class="muted">{label}</span></div></div>'
        for value, label in items) + "</div>")


def donut(percent, theme, label="Focused"):
    t = THEMES[theme]
    length = 2 * 3.14159 * 48
    arc = "" if percent <= 0 else (
        f'<circle cx="60" cy="60" r="48" fill="none" stroke="url(#g)" stroke-width="11" stroke-linecap="round" '
        f'stroke-dasharray="{length * min(percent, 100) / 100:.1f} {length:.1f}" transform="rotate(-90 60 60)"/>')
    return _img(_svg(120, 120, (
        f'<circle cx="60" cy="60" r="48" fill="none" stroke="{t["soft"]}" stroke-width="11"/>{arc}'
        f'<text x="60" y="62" text-anchor="middle" font-size="22" font-weight="700" fill="{t["text"]}">{percent:.0f}%</text>'
        f'<text x="60" y="80" text-anchor="middle" font-size="11" fill="{t["muted"]}">{label}</text>')),
        "width:150px; max-width:100%")


def state_legend(seconds, names):
    total = sum(seconds.values())
    return "".join(
        f'<div style="margin:5px 0"><span class="dot" style="background:{STATE_COLORS[k]}"></span>{names[k]} '
        f'<span class="muted">{fmt(v)} ({100 * v / total if total else 0:.0f}%)</span></div>'
        for k, v in seconds.items())


def last_days(totals, today=None, days=7):
    """[(date, focused seconds)] for the last week, oldest first."""
    today = today or date.today()
    return [(d, totals.get(d.isoformat(), 0.0))
            for d in (today - timedelta(days=i) for i in range(days - 1, -1, -1))]


def line_chart(week, theme):
    t = THEMES[theme]
    top = max(max(v for _, v in week), 60)
    pts = [(28 + i * 60, 135 - 105 * v / top) for i, (_, v) in enumerate(week)]
    path = f"M{pts[0][0]},{pts[0][1]:.1f}"
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        mid = (x1 + x2) / 2
        path += f" C{mid},{y1:.1f} {mid},{y2:.1f} {x2},{y2:.1f}"
    body = (f'<path d="{path} L{pts[-1][0]},140 L{pts[0][0]},140 Z" fill="url(#g)" opacity=".16"/>'
            f'<path d="{path}" fill="none" stroke="url(#g)" stroke-width="3"/>')
    for (x, y), (day, value) in zip(pts, week):
        body += (f'<circle cx="{x}" cy="{y:.1f}" r="4" fill="{t["card"]}" stroke="{PINK}" stroke-width="2"/>'
                 f'<text x="{x}" y="{y - 10:.1f}" text-anchor="middle" font-size="11" fill="{t["muted"]}">{value / 60:.0f}m</text>'
                 f'<text x="{x}" y="165" text-anchor="middle" font-size="12" fill="{t["muted"]}">{day:%a}</text>')
    return _img(_svg(420, 175, body))


def bar_chart(items, theme):
    """items: list of (label, seconds)."""
    t = THEMES[theme]
    items = items[:7]
    top = max([v for _, v in items] + [60])
    body = ""
    for i, (label, value) in enumerate(items):
        x, h = 16 + i * 58, 110 * value / top
        body += (f'<rect x="{x}" y="15" width="28" height="110" rx="9" fill="{t["soft"]}"/>'
                 f'<rect x="{x}" y="{125 - h:.1f}" width="28" height="{h:.1f}" rx="9" fill="url(#g)"/>'
                 f'<text x="{x + 14}" y="143" text-anchor="middle" font-size="12" fill="{t["muted"]}">{escape(str(label))[:9]}</text>'
                 f'<text x="{x + 14}" y="159" text-anchor="middle" font-size="11" fill="{t["text"]}">{value / 60:.0f}m</text>')
    return _img(_svg(420, 168, body))


def session_rows(history, limit=4):
    if not history:
        return '<span class="muted">No sessions yet. Press "Start new session".</span>'
    rows = ""
    for s in reversed(history[-limit:]):
        m = summarise(s["segments"])
        rows += (f'<div class="row"><div>{escape(s["subject"])}<br><span class="muted">'
                 f'{s["started"][:16].replace("T", " ")} · {fmt(m["focused"])} focused</span></div>'
                 f'<span class="pill">{m["focus_percent"]:.0f}%</span></div>')
    return rows


def timeline(segments, names):
    """Coloured strip showing the order of states in one session."""
    total = segments[-1][2] if segments else 0
    if not total:
        return '<span class="muted">No data</span>'
    parts = "".join(f'<i title="{names[s]}: {fmt(b - a)}" style="width:{100 * (b - a) / total:.3f}%;'
                    f'background:{STATE_COLORS[s]}"></i>' for s, a, b in segments)
    keys = "".join(f'<span style="margin-right:14px"><span class="dot" style="background:{c}"></span>{names[k]}</span>'
                   for k, c in STATE_COLORS.items())
    return f'<div style="display:flex;height:26px;border-radius:9px;overflow:hidden">{parts}</div><p class="muted">{keys}</p>'


def month_calendar(totals, goal_seconds, today=None):
    today = today or date.today()
    cells = "".join(f'<span class="muted">{d}</span>' for d in ("Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"))
    for week in calendar.Calendar().monthdatescalendar(today.year, today.month):
        for d in week:
            if d.month != today.month:
                cells += "<span></span>"
                continue
            seconds = totals.get(d.isoformat(), 0)
            css = "goal" if seconds >= goal_seconds else "studied" if seconds > 0 else ""
            cells += f'<span class="{css}{" today" if d == today else ""}">{d.day}</span>'
    return f'<p class="muted">{today:%B %Y}</p><div class="cal">{cells}</div>'


def progress(value, goal):
    return f'<div class="bar"><i style="width:{min(100 * value / goal, 100):.0f}%"></i></div>'
