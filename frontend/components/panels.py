import streamlit as st

from components.theme import RISK_COLOR, RISK_ICON


def section_header(title: str, subtitle: str | None = None) -> None:
    st.markdown(f"## {title}")
    if subtitle:
        st.caption(subtitle)
    st.markdown('<div class="hazard-bar"></div>', unsafe_allow_html=True)


def stat_tile(label: str, value: str, caption: str = "") -> None:
    st.markdown(
        f"""<div class="stat-tile">
            <div class="label">{label}</div>
            <div class="value">{value}</div>
            <div class="caption">{caption}</div>
        </div>""",
        unsafe_allow_html=True,
    )


def risk_badge(level: str) -> None:
    color = RISK_COLOR[level]
    icon = RISK_ICON[level]
    st.markdown(
        f"""<span class="risk-badge" style="color:{color}; border-color:{color};">
            {icon}&nbsp;RISK: {level}
        </span>""",
        unsafe_allow_html=True,
    )


def hero_rul(rul: float) -> None:
    st.markdown(
        f"""<div class="hero-rul">{rul:.0f}</div>
        <div class="hero-unit">CYCLES REMAINING (PREDICTED)</div>""",
        unsafe_allow_html=True,
    )
