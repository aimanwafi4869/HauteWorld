import json
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.panels import hero_rul, risk_badge, section_header, stat_tile
from components.theme import ACCENT, inject_theme, plotly_layout
from utils.api_client import ApiError, model_info, predict

SAMPLE_DIR = Path(__file__).resolve().parents[2] / "data" / "sample_test"

st.set_page_config(page_title="Engine Diagnostics", page_icon="🔧", layout="wide")
inject_theme()

section_header(
    "🔧 Engine Diagnostics",
    "Feed recent sensor cycles — get RUL, risk level and a recommendation",
)


def load_samples() -> dict[str, dict[str, Any]]:
    samples = {}
    for path in sorted(SAMPLE_DIR.glob("*.json")):
        name = path.stem.replace("sample_request_", "").replace("_", " ")
        samples[name] = json.loads(path.read_text())
    return samples


source = st.radio(
    "Input source",
    ["Sample payload", "Upload JSON", "Paste JSON"],
    horizontal=True,
)

payload: dict[str, Any] | None = None
if source == "Sample payload":
    samples = load_samples()
    if not samples:
        st.warning(f"No sample payloads found in {SAMPLE_DIR}")
    else:
        choice = st.selectbox("Sample engine", list(samples))
        payload = samples[choice]
elif source == "Upload JSON":
    uploaded = st.file_uploader("Engine payload (.json)", type="json")
    if uploaded is not None:
        try:
            payload = json.load(uploaded)
        except json.JSONDecodeError as exc:
            st.error(f"Not valid JSON: {exc}")
else:
    pasted = st.text_area(
        "Engine payload JSON",
        height=200,
        placeholder='{"engine_id": 3, "cycles": [{"time_in_cycles": 1, ...}]}',
    )
    if pasted.strip():
        try:
            payload = json.loads(pasted)
        except json.JSONDecodeError as exc:
            st.error(f"Not valid JSON: {exc}")

if payload is None:
    st.info("Provide an engine payload to run diagnostics.")
    st.stop()

cycles_df = pd.DataFrame(payload.get("cycles", []))
st.caption(
    f"Engine **{payload.get('engine_id', '?')}** · "
    f"{len(cycles_df)} cycle(s) received"
)

if st.button("▶ RUN DIAGNOSTIC", type="primary"):
    try:
        st.session_state["diagnostic"] = predict(payload)
    except ApiError as exc:
        st.error(f"**DIAGNOSTIC FAILED** — {exc}")
        st.stop()

result = st.session_state.get("diagnostic")
if result is None:
    st.stop()

st.divider()
left, right = st.columns([1, 2])
with left:
    hero_rul(result["predicted_rul"])
    st.write("")
    risk_badge(result["risk_level"])
    st.markdown(f"**{result['recommendation']}**")
with right:
    col1, col2, col3 = st.columns(3)
    with col1:
        stat_tile("Engine", str(result["engine_id"]), "unit under diagnosis")
    with col2:
        stat_tile("Cycles used", str(result["cycles_received"]),
                  "recent history provided")
    with col3:
        window_ok = result["full_rolling_window"]
        stat_tile("Rolling window", "FULL" if window_ok else "PARTIAL",
                  "8+ cycles gives smoothest trend" if window_ok
                  else "prediction valid, less smoothed")

    if not cycles_df.empty:
        try:
            sensors = model_info()["keep_sensors"]
        except ApiError:
            sensors = [c for c in cycles_df.columns if c.startswith("sensor_")]
        sensor = st.selectbox("Telemetry channel", sensors)
        fig = go.Figure(
            go.Scatter(
                x=cycles_df["time_in_cycles"],
                y=cycles_df[sensor],
                mode="lines+markers",
                line={"color": ACCENT, "width": 2},
                marker={"size": 9},
                hovertemplate="cycle %{x} · %{y:.2f}<extra></extra>",
            )
        )
        fig.update_layout(**plotly_layout(
            title=f"{sensor} — recent telemetry",
            xaxis_title="cycle",
            height=300,
        ))
        st.plotly_chart(fig, width="stretch")

with st.expander("Raw cycle data (table view)"):
    st.dataframe(cycles_df, width="stretch")
