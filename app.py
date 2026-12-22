import tempfile
import time
from datetime import datetime
from pathlib import Path
import plotly.graph_objects as go
import streamlit as st
from utils import signal_controller as sc
from utils.traffic_analysis import LEVELS, density

ROOT = Path(__file__).parent
st.set_page_config("SmartFlow AI", "🚦", layout="wide")
st.html(f"<style>{(ROOT / 'styles/custom.css').read_text(encoding='utf-8')}</style>")
ss = st.session_state
ss.setdefault("result", None)
ss.setdefault("history", [])
ss.setdefault("alerts", [])
ss.setdefault("signal", sc.new_state())
ss.setdefault("limits", (8, 20))
ss.setdefault("counts", {"NORTH": 24, "SOUTH": 12, "EAST": 6, "WEST": 17})
PAGES = ["📊 Dashboard", "🎥 AI Vehicle Detection", "🚦 Traffic Signal Management",
         "📈 Traffic Analytics", "ℹ️ About Project"]

def goto(page):
    ss.page = page

def card(col, label, value, color="#22d3ee"):
    col.markdown(f'<div class="card" style="--c:{color}"><span>{label}</span><b>{value}</b></div>', unsafe_allow_html=True)

def style(fig, title):
    fig.update_layout(title=title, template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", height=320, margin=dict(l=10, r=10, t=50, b=10))
    return fig

def donut(counts):
    return style(go.Figure(go.Pie(labels=list(counts), values=list(counts.values()), hole=.65,
        marker_colors=["#22d3ee", "#a78bfa", "#3b82f6", "#818cf8"])), "Vehicle categories")

@st.fragment(run_every=1)
def header():
    st.markdown(f'<div class="top"><strong>🚦 SmartFlow AI</strong><span style="color:#4ade80">● System online</span>'
                f'<span>{datetime.now():%d %b %Y, %I:%M:%S %p}</span></div>', unsafe_allow_html=True)

with st.sidebar:
    st.image(str(ROOT / "assets/logo.png"), width=200)
    page = st.radio("Menu", PAGES, key="page", label_visibility="collapsed")
    st.divider()
    low = st.slider("LOW traffic: up to", 1, 30, ss.limits[0], help="Vehicles visible at once")
    medium = st.slider("MEDIUM traffic: up to", low + 1, 60, max(ss.limits[1], low + 1), help="Anything above this is HIGH")
    ss.limits = (low, medium)

header()
r = ss.result

if page == PAGES[0]:
    st.markdown('<div class="hero"><h1>Intelligent Traffic Management</h1><p>Making roads smarter with Artificial Intelligence.</p>'
                '<div class="road"></div><div class="car"></div><div class="car b"></div></div>', unsafe_allow_html=True)
    st.button("▶ Start Traffic Analysis", on_click=goto, args=(PAGES[1],))
    level = density(r["peak"], low, medium) if r else None
    cols = st.columns(4)
    card(cols[0], "Total vehicles detected", r["total"] if r else "—")
    card(cols[1], "Cars detected", r["counts"]["Car"] if r else "—")
    card(cols[2], "Motorcycles detected", r["counts"]["Motorcycle"] if r else "—")
    card(cols[3], "Traffic density", level or "—", LEVELS[level][0] if level else "#9fb4d8")
    if r:
        a, b = st.columns(2)
        a.plotly_chart(donut(r["counts"]), width="stretch")
        gauge = go.Figure(go.Indicator(mode="gauge+number", value=r["peak"], gauge={
            "axis": {"range": [0, max(medium * 1.5, r["peak"])]}, "bar": {"color": LEVELS[level][0]}}))
        b.plotly_chart(style(gauge, "Peak vehicles in one frame"), width="stretch")
        st.caption(f"Last analysis: {r['name']} at {r['time']} ({r['status']})")
    else:
        st.info("🛣️ No analysis yet. Press Start Traffic Analysis and upload a video.")
    st.subheader("Recent traffic alerts")
    for alert in ss.alerts[-5:][::-1]:
        st.warning(alert)
    if not ss.alerts:
        st.caption("No alerts. A HIGH density video will raise one.")

elif page == PAGES[1]:
    st.header("AI vehicle detection")
    upload = st.file_uploader("Upload a traffic video (MP4)", type=["mp4"])
    samples = sorted((ROOT / "sample_videos").glob("*.mp4"))
    sample = st.selectbox("Or choose a sample video", [None] + samples, format_func=lambda p: p.name if p else "None")
    if not samples:
        st.caption("No samples yet. Download a free traffic video from pexels.com or pixabay.com into the sample_videos folder.")
    confidence = st.slider("Detection confidence", .1, .9, .35, help="Higher means fewer but surer detections")
    skip = st.slider("Analyse every Nth frame", 1, 4, 1, help="Higher is faster, but tracking is less accurate")
    source, name = None, None
    if upload:
        key = f"{upload.name}-{upload.size}"
        if ss.get("upload_key") != key:
            with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as f:
                f.write(upload.getbuffer())
            ss.upload_key, ss.upload_path = key, f.name
        source, name = ss.upload_path, upload.name
    elif sample:
        source, name = str(sample), sample.name
    if source:
        with st.expander("Preview original video"):
            st.video(source)
    a, b = st.columns(2)
    start = a.button("▶ Start analysis", disabled=not source, width="stretch")
    b.button("■ Stop analysis", width="stretch", help="Stops and keeps the results so far")
    left, right = st.columns([3, 1])
    screen, panel = left.empty(), right.empty()

    def show_stats(data):
        with panel.container():
            card(st, "Unique vehicles (tracked)", data["total"])
            card(st, "In this frame", data["current"])
            for label, n in data["counts"].items():
                st.write(f"**{label}:** {n}")

    if start:
        bar = st.progress(0.0, "Loading the AI model…")
        ss.result = None
        try:
            from utils.video_processing import analyse
            for frame, done, stats in analyse(source, confidence, skip):
                ss.result = stats | {"name": name, "status": "stopped early", "time": f"{datetime.now():%I:%M %p}"}
                screen.image(frame, width="stretch")
                show_stats(stats)
                bar.progress(done, f"Analysing… {done:.0%}")
            ss.result["status"] = "complete"
            ss.history.append({"name": name, "peak": ss.result["peak"], "total": ss.result["total"]})
            if density(ss.result["peak"], low, medium) == "HIGH":
                ss.alerts.append(f"{ss.result['time']}: heavy traffic in {name} (peak {ss.result['peak']})")
            st.rerun()
        except Exception as e:
            st.error(f"Analysis failed: {e}. On first run, check your internet so the model can download.")
    elif r:
        if r["status"] == "complete" and Path(r["output"]).exists():
            screen.video(r["output"])
        else:
            screen.info("Analysis was stopped. The counts so far are on the right.")
        show_stats(r)
        level = density(r["peak"], low, medium)
        color, condition, action = LEVELS[level]
        st.markdown(f'<div class="card" style="--c:{color}"><span>{r["name"]}: peak {r["peak"]} vehicles in one frame</span>'
                    f'<b>{level}</b>{condition}. {action}</div>', unsafe_allow_html=True)
        st.caption(f"LOW: 0–{low}. MEDIUM: {low+1}–{medium}. HIGH: above {medium}. "
                   "A vehicle count does not measure road occupancy or speed. Tracking can miss or double count hidden vehicles.")
    else:
        screen.info("🎬 Upload a video or pick a sample, then press Start analysis.")

elif page == PAGES[2]:
    st.header("Traffic signal management")
    st.caption("A school simulation. It does not control real traffic lights.")
    for col, d in zip(st.columns(4), sc.DIRECTIONS):
        ss.counts[d] = col.number_input(f"{d} vehicles", 0, 200, ss.counts[d])
    levels = {d: density(n, low, medium) for d, n in ss.counts.items()}
    s = ss.signal
    a, b, c = st.columns(3)
    if a.button("▶ Start", width="stretch", disabled=s["running"]):
        s.update(running=True, last=time.time())
        st.rerun()
    if b.button("⏸ Pause", width="stretch", disabled=not s["running"]):
        sc.tick(s, time.time(), ss.counts, levels)
        s["running"] = False
        st.rerun()
    if c.button("↺ Reset", width="stretch"):
        ss.signal = sc.new_state()
        st.rerun()

    @st.fragment(run_every=1)
    def junction():
        s = sc.tick(ss.signal, time.time(), ss.counts, levels)
        if s["active"]:
            st.subheader(f'{s["active"]}: {s["phase"]}, {max(0, round(s["left"]))} s left' + ("" if s["running"] else " (paused)"))
        else:
            st.subheader("All signals red. Press Start.")
        for col, d in zip(st.columns(4), sc.DIRECTIONS):
            light = s["phase"] if d == s["active"] else "RED"
            lamps = "".join(f'<div class="lamp {"lit" if light == n else ""}" style="--l:{h}"></div>'
                            for n, h in [("RED", "#ef4444"), ("YELLOW", "#facc15"), ("GREEN", "#22c55e")])
            col.markdown(f'<div class="sig {"on" if d == s["active"] else ""}"><h3>{d}</h3><div class="pole">{lamps}</div>'
                         f'<p>{ss.counts[d]} vehicles<br><b style="color:{LEVELS[levels[d]][0]}">{levels[d]}</b><br>'
                         f'Green time: {sc.GREEN_TIME[levels[d]]} s</p></div>', unsafe_allow_html=True)
    junction()

elif page == PAGES[3]:
    st.header("Traffic analytics")
    levels = {d: density(n, low, medium) for d, n in ss.counts.items()}
    fig = go.Figure(go.Bar(x=list(ss.counts), y=list(ss.counts.values()), marker_color=[LEVELS[v][0] for v in levels.values()]))
    st.plotly_chart(style(fig, "Density by direction (sample counts from the signal page)"), width="stretch")
    if r:
        a, b = st.columns(2)
        a.plotly_chart(donut(r["counts"]), width="stretch")
        b.plotly_chart(style(go.Figure(go.Bar(x=list(r["counts"]), y=list(r["counts"].values()), marker_color="#22d3ee")),
                             "Unique vehicles detected"), width="stretch")
        st.info(f"{r['name']}: {r['total']} unique vehicles, peak {r['peak']} at once, density {density(r['peak'], low, medium)}.")
    else:
        st.info("📉 Video charts appear after you analyse a video.")
    if ss.history:
        fig = go.Figure(go.Bar(x=[f"{i+1}. {h['name']}" for i, h in enumerate(ss.history)],
                               y=[h["peak"] for h in ss.history], marker_color="#a78bfa"))
        st.plotly_chart(style(fig, "Peak traffic across analysed videos"), width="stretch")
    if st.button("🗑 Reset analysis results"):
        ss.result, ss.history, ss.alerts = None, [], []
        st.rerun()

else:
    st.header("SmartFlow AI: AI-powered traffic management system")
    for title, text in {
        "Introduction": "SmartFlow AI watches traffic videos, finds vehicles and shows how busy a road is.",
        "Problem statement": "Fixed-time signals give the same green light to empty and crowded roads, which wastes time and fuel.",
        "Objectives": "Detect cars, motorcycles, buses and trucks. Count each once. Classify density. Simulate smarter signals.",
        "Technologies": "Python, Streamlit, OpenCV, Ultralytics YOLO, ByteTrack, Plotly and NumPy.",
        "How AI helps": "A pretrained neural network recognises vehicles in video, so nobody has to count by hand.",
        "How it works": "1. OpenCV reads frames. 2. YOLO finds vehicles. 3. ByteTrack gives each an ID. 4. The peak count sets the density. 5. The simulator assigns green time.",
        "Advantages": "Free, runs on one computer, easy to explain, and uses real model predictions.",
        "Future improvements": "Live cameras, lane-wise counting, speed estimation and emergency vehicle priority.",
    }.items():
        st.markdown(f'<div class="card"><h3>{title}</h3><span>{text}</span></div>', unsafe_allow_html=True)
