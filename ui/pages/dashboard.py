"""Executive Dashboard screen."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from lexforge.models.domain import HumanReviewStatus


def render_dashboard() -> None:
    st.title("Compliance & Architecture Dashboard")
    state = st.session_state.get("analysis_state")
    if not state:
        st.info("No analysis has been run yet. Open **Product Form** in the sidebar to run the CarePulse AI demo.")
        return

    risk = state["risk"]
    cards = state.get("verified_cards", [])
    conflicts = state.get("conflicts", [])
    tickets = state.get("tickets", [])
    human_queue = state.get("human_review_queue", [])

    unreviewed = sum(1 for c in cards if c.interpretation_review_status == HumanReviewStatus.UNREVIEWED)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Overall Risk", risk.overall_level.value)
    m2.metric("Verified Proof Cards", len(cards))
    m3.metric("Awaiting Human Review", unreviewed + len(human_queue))
    m4.metric("Developer Tickets", len(tickets))

    st.warning(risk.disclaimer)

    c1, c2 = st.columns(2)
    with c1:
        if cards:
            status_counts = {}
            for c in cards:
                k = c.temporal_status.value.replace("_", " ").title()
                status_counts[k] = status_counts.get(k, 0) + 1
            fig = px.bar(
                x=list(status_counts.keys()),
                y=list(status_counts.values()),
                title="Findings by Temporal Status",
                labels={"x": "Status", "y": "Proof Cards"},
                color_discrete_sequence=["#2563EB"],
            )
            st.plotly_chart(fig, use_container_width=True)

    with c2:
        if conflicts:
            conf_counts = {}
            for cf in conflicts:
                k = cf.classification.value
                conf_counts[k] = conf_counts.get(k, 0) + 1
            fig2 = px.pie(
                names=list(conf_counts.keys()),
                values=list(conf_counts.values()),
                title="Conflict Matrix Breakdown",
                color_discrete_sequence=["#2563EB", "#6D28D9", "#0F1E36"],
            )
            st.plotly_chart(fig2, use_container_width=True)
