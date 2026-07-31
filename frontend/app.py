import streamlit as st

from components.panels import section_header, stat_tile
from components.theme import inject_theme
from utils.api_client import ApiError, health, model_info

st.set_page_config(
    page_title="HauteWorld · Engine Control Room",
    page_icon="⚙️",
    layout="wide",
)
inject_theme()

section_header(
    "⚙️ Engine Control Room",
    "Explainable RUL prediction · NASA C-MAPSS FD001 · HauteWorld",
)

try:
    status = health()
    info = model_info()
except ApiError as exc:
    st.error(f"**BACKEND OFFLINE** — {exc}")
    st.stop()

st.success(f"Backend online — serving **{status['model_name']}**")

metrics = info["validation_metrics"]
col1, col2, col3, col4 = st.columns(4)
with col1:
    stat_tile("Model", info["model_name"], info["model_class"])
with col2:
    stat_tile("MAE", f"{metrics['MAE']:.1f}", "cycles · validation set")
with col3:
    stat_tile("RMSE", f"{metrics['RMSE']:.1f}", "cycles · validation set")
with col4:
    stat_tile("R²", f"{metrics['R2']:.3f}", "validation set")

st.markdown("### Pipeline configuration")
col1, col2, col3, col4 = st.columns(4)
with col1:
    stat_tile("Sensors monitored", str(len(info["keep_sensors"])),
              "selected on train engines only")
with col2:
    stat_tile("Rolling window", f"{info['roll_window']} cycles",
              "trend features (mean + std)")
with col3:
    stat_tile("RUL clip", f"{info['rul_clip']} cycles",
              "training target ceiling")
with col4:
    thresholds = info["risk_thresholds"]
    stat_tile("Risk thresholds",
              f"<{thresholds['high_below']} / <{thresholds['medium_below']}",
              "High / Medium (cycles)")

st.markdown("### How to use this console")
st.markdown(
    """
- **Engine Diagnostics** — feed recent sensor cycles of one engine, get its
  predicted Remaining Useful Life, a risk level and a maintenance recommendation.
- **Telemetry Analysis** — see which sensors drive the model's predictions and
  how much to trust them.

The dashboard never computes predictions itself: every number comes from the
FastAPI backend, which serves the exact pipeline exported from the modeling
notebook.
"""
)

st.caption(f"Model exported {info['exported_at']} · seed-fixed training · "
           f"{info['feature_count']} features")
