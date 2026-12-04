"""Reusable Proof Card UI component."""

from __future__ import annotations

import streamlit as st

from lexforge.auth.auth import AuthService, AuthenticatedUser
from lexforge.models.db import Database
from lexforge.models.domain import HumanReviewStatus, ProofCard, TemporalStatus


def render_proof_card(
    card: ProofCard,
    db: Database,
    user: AuthenticatedUser | None = None,
    key_prefix: str = "pc",
) -> None:
    q_badge = (
        '<span class="lex-badge badge-verified">Quote Verified (Code)</span>'
        if card.quote_verified
        else '<span class="lex-badge badge-unverified">Quote Unverified</span>'
    )
    t_class = {
        TemporalStatus.IN_FORCE: "badge-inforce",
        TemporalStatus.UPCOMING: "badge-upcoming",
    }.get(card.temporal_status, "badge-proposed")
    t_badge = f'<span class="lex-badge {t_class}">{card.temporal_status.value.replace("_", " ").title()}</span>'
    h_badge = f'<span class="lex-badge badge-proposed">Human Review: {card.interpretation_review_status.value}</span>'

    st.markdown(
        f"""
        <div class="lex-card">
            <div style="margin-bottom:0.4rem;">{q_badge}{t_badge}{h_badge}</div>
            <h4 style="margin:0.2rem 0; color:#0F1E36;">[{card.jurisdiction} {card.section_ref}] {card.claim}</h4>
            <p style="font-style:italic; color:#334155; background:#F8FAFC; padding:0.6rem; border-radius:6px; margin:0.5rem 0;">
                "{card.exact_quote}"
            </p>
            <p style="margin:0.25rem 0; font-size:0.9rem;">
                <strong>Applies to product:</strong> {card.applies_to_product} — {card.applicability_reason}<br/>
                <strong>Effective date:</strong> {card.effective_date or "Unnotified / Phased"} |
                <strong>Confidence:</strong> {card.confidence.value.title()} ({card.confidence_reason})<br/>
                <strong>Source:</strong> <a href="{card.official_url}" target="_blank">{card.document_version}</a><br/>
                <strong>Developer task:</strong> {card.developer_task}
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if user and AuthService.can_review_interpretations(user):
        cols = st.columns([1, 1, 4])
        with cols[0]:
            if st.button("Approve Interpretation", key=f"{key_prefix}_app_{card.id}"):
                db.update_human_review(card.id, HumanReviewStatus.APPROVED, user.username)
                st.success(f"Approved by {user.username}")
        with cols[1]:
            if st.button("Flag for Lawyer", key=f"{key_prefix}_flag_{card.id}"):
                db.update_human_review(card.id, HumanReviewStatus.NEEDS_LAWYER, user.username)
                st.warning(f"Flagged for lawyer by {user.username}")
