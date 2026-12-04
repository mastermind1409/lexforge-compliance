"""Transparent Risk Scoring screen."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from lexforge.engine.risk_scorer import load_risk_rules


def render_risk(rules_path: Path) -> None:
    st.title("Risk Rating & Written Rules")
    state = st.session_state.get("analysis_state")
    if not state:
        st.info("Run an analysis on the **Product Form** page first.")
        return

    risk = state["risk"]
    badge_cls = {
        "High": "badge-high",
        "Medium": "badge-medium",
        "Low": "badge-low",
    }.get(risk.overall_level.value, "badge-medium")

    st.markdown(
        f'<h3>Overall Risk: <span class="lex-badge {badge_cls}">{risk.overall_level.value}</span></h3>',
        unsafe_allow_html=True,
    )
    st.caption(risk.disclaimer)

    st.subheader("Triggered Rules")
    for hit in risk.triggered_rules:
        st.markdown(
            f'<div class="lex-card"><strong>[{hit.rule_id}] ({hit.level.value}) {hit.title}</strong><br/>{hit.reason}</div>',
            unsafe_allow_html=True,
        )

    if risk.missing_evidence_items:
        st.subheader("Open Questions / Missing Evidence")
        for item in risk.missing_evidence_items:
            st.warning(item)

    with st.expander("Read All Written Risk Rules (config/risk_rules.yaml)"):
        st.json(load_risk_rules(rules_path))
