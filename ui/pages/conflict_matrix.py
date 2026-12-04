"""Conflict Matrix ('Can Both Be Obeyed?') and Proof Cards screen."""

from __future__ import annotations

import streamlit as st

from lexforge.models.db import Database
from ui.components.proof_card import render_proof_card


def render_conflict_matrix(db: Database) -> None:
    st.title("Conflict Matrix — \"Can Both Be Obeyed?\"")
    state = st.session_state.get("analysis_state")
    if not state:
        st.info("Run an analysis on the **Product Form** page first.")
        return

    if not state.get("has_sufficient_evidence", True):
        st.warning(state.get("evidence_message", "We don't have enough evidence."))

    conflicts = state.get("conflicts", [])
    cards = state.get("verified_cards", [])
    user = st.session_state.get("user")

    st.subheader("Rule-Pair Comparisons in Plain English")
    for cf in conflicts:
        with st.container():
            st.markdown(
                f"""
                <div class="lex-card lex-card-purple">
                    <h4 style="margin:0;">{cf.duty_a_label} <span style="color:#6D28D9;">vs.</span> {cf.duty_b_label}</h4>
                    <p><strong>Classification:</strong> {cf.classification.value} |
                       <strong>Can both be obeyed?</strong> {cf.can_both_be_obeyed}</p>
                    <p>{cf.plain_english_summary}</p>
                    <p><strong>Design that satisfies both:</strong> {cf.satisfying_design}</p>
                    <p><strong>Facts that would change the answer:</strong> {"; ".join(cf.fact_flip_conditions)}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.divider()
    st.subheader(f"Verified Proof Cards ({len(cards)})")
    for card in cards:
        render_proof_card(card, db, user=user, key_prefix="cm")

    human_queue = state.get("human_review_queue", [])
    if human_queue:
        st.divider()
        st.subheader(f"Flagged / Unverified Cards Routed to Human Review ({len(human_queue)})")
        for card in human_queue:
            render_proof_card(card, db, user=user, key_prefix="hq")
