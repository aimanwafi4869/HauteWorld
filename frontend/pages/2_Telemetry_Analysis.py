import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.panels import section_header, stat_tile
from components.theme import ACCENT, inject_theme, plotly_layout
from utils.api_client import ApiError, feature_importance, model_info

st.set_page_config(page_title="Telemetry Analysis", page_icon="📡", layout="wide")
inject_theme()

section_header(
    "📡 Telemetry Analysis",
    "What the model actually bases its predictions on",
)

try:
    info = model_info()
    top_n = st.slider("Features shown", min_value=3,
                      max_value=info["feature_count"], value=10)
    explanation = feature_importance(top_n)
except ApiError as exc:
    st.error(f"**BACKEND OFFLINE** — {exc}")
    st.stop()

if not explanation["top_features"]:
    st.warning(explanation["method"])
    st.stop()

imp_df = pd.DataFrame(explanation["top_features"]).sort_values("importance")

fig = go.Figure(
    go.Bar(
        x=imp_df["importance"],
        y=imp_df["feature"],
        orientation="h",
        marker={"color": ACCENT},
        hovertemplate="%{y} · %{x:.3f}<extra></extra>",
    )
)
fig.update_layout(**plotly_layout(
    title=f"{explanation['method']} — top {top_n}",
    xaxis_title="importance",
    height=max(300, 30 * top_n + 100),
    bargap=0.45,
))
st.plotly_chart(fig, width="stretch")
st.caption(explanation["note"])

with st.expander("Importance values (table view)"):
    st.dataframe(imp_df.sort_values("importance", ascending=False),
                 width="stretch")

st.markdown("### Reading this chart")
st.markdown(
    """
- **Rolling means dominate** — the model relies on smoothed sensor *trends*,
  not single noisy readings. That is the feature engineering doing its job.
- `sensor_04` (turbine outlet temperature) and `sensor_11` (compressor outlet
  static pressure) lead the ranking, consistent with the physical degradation
  story: as the high-pressure compressor wears, Ps30 rises and exhaust
  temperatures climb.
- If a physically meaningless feature ever topped this chart after retraining,
  treat it as a pipeline bug or leak, not a discovery.
"""
)

st.markdown("### Model confidence")
metrics = info["validation_metrics"]
col1, col2, col3 = st.columns(3)
with col1:
    stat_tile("MAE", f"±{metrics['MAE']:.1f}", "cycles · average error on "
              "engines the model never saw")
with col2:
    stat_tile("RMSE", f"{metrics['RMSE']:.1f}", "cycles · penalises large misses")
with col3:
    stat_tile("R²", f"{metrics['R2']:.3f}", "fraction of RUL variation explained")

st.caption(
    "Served by the backend from the exported model. The notebook cross-checks "
    "this ranking against permutation importance on validation engines."
)
