"""Industrial control-room theme.

Data-mark colors validated for the dark surface with the dataviz palette
validator (lightness band, chroma floor, CVD separation, contrast).
"""

from typing import Any

import streamlit as st

SURFACE = "#16191D"
PANEL = "#1D2127"
PANEL_BORDER = "#2C333C"
GRID = "#242A31"
INK = "#D7DBE0"
INK_MUTED = "#8B939E"

ACCENT = "#D96A16"
SERIES = [ACCENT, "#26A6A0", "#9179E8"]

RISK_COLOR = {"Low": "#3FAE5A", "Medium": "#BC8318", "High": "#E2493B"}
RISK_ICON = {"Low": "●", "Medium": "▲", "High": "■"}

MONO = "'JetBrains Mono', ui-monospace, 'Cascadia Mono', monospace"

_CSS = f"""
<style>
h1, h2, h3 {{
    font-family: {MONO};
    text-transform: uppercase;
    letter-spacing: 0.08em;
}}
.hazard-bar {{
    height: 8px;
    margin: 0.2rem 0 1.2rem 0;
    background: repeating-linear-gradient(
        -45deg, {RISK_COLOR["Medium"]} 0 12px, {SURFACE} 12px 24px);
    border: 1px solid {PANEL_BORDER};
}}
.stat-tile {{
    background: {PANEL};
    border: 1px solid {PANEL_BORDER};
    border-left: 3px solid {ACCENT};
    padding: 0.7rem 1rem;
    margin-bottom: 0.5rem;
}}
.stat-tile .label {{
    font-family: {MONO};
    font-size: 0.7rem;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: {INK_MUTED};
}}
.stat-tile .value {{
    font-family: {MONO};
    font-size: 1.6rem;
    font-weight: 700;
    color: {INK};
}}
.stat-tile .caption {{
    font-size: 0.75rem;
    color: {INK_MUTED};
}}
.risk-badge {{
    display: inline-block;
    font-family: {MONO};
    font-weight: 700;
    letter-spacing: 0.1em;
    padding: 0.45rem 1.1rem;
    border: 2px solid;
    text-transform: uppercase;
}}
.hero-rul {{
    font-family: {MONO};
    font-size: 4.2rem;
    font-weight: 800;
    line-height: 1;
    color: {INK};
}}
.hero-unit {{
    font-family: {MONO};
    font-size: 1rem;
    color: {INK_MUTED};
    letter-spacing: 0.1em;
}}
</style>
"""


def inject_theme() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)


def plotly_layout(**overrides: Any) -> dict[str, Any]:
    layout: dict[str, Any] = {
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "font": {"family": MONO, "color": INK_MUTED, "size": 12},
        "xaxis": {"gridcolor": GRID, "linecolor": PANEL_BORDER, "zeroline": False},
        "yaxis": {"gridcolor": GRID, "linecolor": PANEL_BORDER, "zeroline": False},
        "margin": {"l": 10, "r": 10, "t": 36, "b": 10},
        "hoverlabel": {"bgcolor": PANEL, "bordercolor": PANEL_BORDER,
                       "font": {"family": MONO, "color": INK}},
    }
    layout.update(overrides)
    return layout
