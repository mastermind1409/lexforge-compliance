"""Downloadable Report & Agent Trace screen."""

from __future__ import annotations

import streamlit as st

from lexforge.engine.report_gen import build_json_report, build_markdown_report


def render_report(demo_mode: bool) -> None:
    st.title("Download Report & Agent Trace")
    state = st.session_state.get("analysis_state")
    profile = st.session_state.get("profile")
    if not state or not profile:
        st.info("Run an analysis on the **Product Form** page first.")
        return

    md = build_markdown_report(
        profile=profile,
        cards=state.get("verified_cards", []),
        conflicts=state.get("conflicts", []),
        risk=state["risk"],
        designs=state.get("designs", []),
        tickets=state.get("tickets", []),
        demo_mode=demo_mode,
    )
    js = build_json_report(
        profile=profile,
        cards=state.get("verified_cards", []),
        conflicts=state.get("conflicts", []),
        risk=state["risk"],
        designs=state.get("designs", []),
        tickets=state.get("tickets", []),
        demo_mode=demo_mode,
    )

    c1, c2 = st.columns(2)
    with c1:
        st.download_button(
            "Download Markdown Report (.md)",
            data=md,
            file_name=f"lexforge_{profile.name.lower().replace(' ', '_')}.md",
            mime="text/markdown",
        )
    with c2:
        st.download_button(
            "Download JSON Report (.json)",
            data=js,
            file_name=f"lexforge_{profile.name.lower().replace(' ', '_')}.json",
            mime="application/json",
        )

    with st.expander("Multi-Agent Orchestrator Trace"):
        for line in state.get("trace_log", []):
            st.text(line)

    st.subheader("Report Preview")
    st.markdown(md)
