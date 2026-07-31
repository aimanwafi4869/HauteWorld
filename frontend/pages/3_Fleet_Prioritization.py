import json
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.panels import section_header, stat_tile
from components.theme import ACCENT, INK_MUTED, RISK_ICON, inject_theme, plotly_layout
from utils.api_client import ApiError, model_info, prioritize

SAMPLE_FLEET = (Path(__file__).resolve().parents[2]
                / "data" / "sample_test" / "sample_fleet.json")
UNSELECTED = "#5A6470"

st.set_page_config(page_title="Fleet Prioritization", page_icon="🏭", layout="wide")
inject_theme()

section_header(
    "🏭 Fleet Prioritization — Advanced Module",
    "K maintenance slots, N engines — which ones come first?",
)

source = st.radio("Fleet source", ["Sample fleet", "Upload JSON"], horizontal=True)

fleet: dict[str, Any] | None = None
if source == "Sample fleet":
    if SAMPLE_FLEET.exists():
        fleet = json.loads(SAMPLE_FLEET.read_text())
    else:
        st.warning(f"Sample fleet not found at {SAMPLE_FLEET}")
else:
    uploaded = st.file_uploader('Fleet payload (.json with an "engines" list)',
                                type="json")
    if uploaded is not None:
        try:
            fleet = json.load(uploaded)
        except json.JSONDecodeError as exc:
            st.error(f"Not valid JSON: {exc}")

if fleet is None or not fleet.get("engines"):
    st.info("Provide a fleet payload to run prioritization.")
    st.stop()

n_engines = len(fleet["engines"])
st.caption(f"Fleet of **{n_engines}** engines loaded")

col_k, col_costs = st.columns([1, 2])
with col_k:
    k_slots = st.slider("Maintenance slots (K)", min_value=1,
                        max_value=n_engines, value=min(3, n_engines))
with col_costs:
    with st.expander("Cost assumptions (illustrative)"):
        cost_scheduled = st.number_input("Planned maintenance ($)",
                                         min_value=1.0, value=10_000.0, step=1_000.0)
        cost_unscheduled = st.number_input("Unplanned failure ($)",
                                           min_value=1.0, value=50_000.0, step=1_000.0)

if st.button("▶ RUN PRIORITIZATION", type="primary"):
    try:
        st.session_state["prioritization"] = prioritize({
            "engines": fleet["engines"],
            "k_slots": k_slots,
            "cost_scheduled": cost_scheduled,
            "cost_unscheduled": cost_unscheduled,
        })
    except ApiError as exc:
        st.error(f"**PRIORITIZATION FAILED** — {exc}")
        st.stop()

result = st.session_state.get("prioritization")
if result is None:
    st.stop()

summary = result["summary"]
ranked_df = pd.DataFrame(result["ranked"])

st.divider()
col1, col2, col3, col4 = st.columns(4)
with col1:
    stat_tile("Slots used", f"{summary['slots_used']} / {summary['engines_total']}",
              "inspections scheduled this cycle")
with col2:
    stat_tile("Predicted critical", str(summary["predicted_critical"]),
              "engines with predicted RUL below threshold")
with col3:
    stat_tile("Critical covered", f"{summary['critical_covered']} / "
              f"{summary['predicted_critical']}",
              "critical engines inside the K slots")
with col4:
    stat_tile("Est. savings", f"${summary['estimated_savings']:,.0f}",
              f"${summary['cost_no_prioritization']:,.0f} → "
              f"${summary['cost_with_prioritization']:,.0f}")

try:
    critical_below = model_info()["risk_thresholds"]["high_below"]
except ApiError:
    critical_below = None

plot_df = ranked_df.sort_values("rank", ascending=False)
labels = [f"{RISK_ICON[r]} ENG {e}" for r, e
          in zip(plot_df["risk_level"], plot_df["engine_id"])]

fig = go.Figure()
for selected, name, color in [(True, "Selected for maintenance", ACCENT),
                              (False, "Monitoring only", UNSELECTED)]:
    group = plot_df[plot_df["selected"] == selected]
    group_labels = [lbl for lbl, sel in zip(labels, plot_df["selected"])
                    if sel == selected]
    fig.add_bar(
        x=group["predicted_rul"],
        y=group_labels,
        orientation="h",
        name=name,
        marker={"color": color},
        hovertemplate="rank %{customdata} · predicted RUL %{x:.1f}<extra></extra>",
        customdata=group["rank"],
    )
if critical_below is not None:
    fig.add_vline(x=critical_below, line_dash="dash", line_color=INK_MUTED,
                  annotation_text=f"critical < {critical_below}",
                  annotation_font_color=INK_MUTED)
fig.update_layout(**plotly_layout(
    title="Fleet ranked by risk — most urgent on top",
    xaxis_title="predicted RUL (cycles)",
    height=max(340, 34 * n_engines + 120),
    bargap=0.35,
    legend={"orientation": "h", "y": 1.08},
))
st.plotly_chart(fig, width="stretch")

with st.expander("Ranked fleet (table view)"):
    st.dataframe(ranked_df, width="stretch")

st.caption(summary["note"])
