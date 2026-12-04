"""Solution Designs (3 Tiers) & Developer Tickets screen."""

from __future__ import annotations

import streamlit as st


def render_solutions() -> None:
    st.title("Three Architecture Designs & Developer Tickets")
    state = st.session_state.get("analysis_state")
    if not state:
        st.info("Run an analysis on the **Product Form** page first.")
        return

    designs = state.get("designs", [])
    cols = st.columns(len(designs) or 1)
    for col, d in zip(cols, designs):
        with col:
            st.markdown(
                f'<div class="lex-card"><h4>{d.title}</h4><p>{d.summary}</p></div>',
                unsafe_allow_html=True,
            )
            st.markdown("**Architecture Changes**")
            for ch in d.architecture_changes:
                st.write(f"- {ch}")
            st.markdown("**Tradeoffs**")
            for tr in d.tradeoffs:
                st.write(f"- {tr}")
            st.markdown("**Open Questions**")
            for oq in d.open_questions:
                st.caption(f"• {oq}")

    st.divider()
    tickets = state.get("tickets", [])
    st.subheader(f"Developer Tickets with Acceptance Tests ({len(tickets)})")
    for t in tickets:
        with st.expander(f"{t.id} [{t.priority}] — {t.title}"):
            st.markdown(t.description)
            st.markdown("**Acceptance Tests**")
            for idx, at in enumerate(t.acceptance_tests):
                st.checkbox(at, key=f"ticket_{t.id}_{idx}")
