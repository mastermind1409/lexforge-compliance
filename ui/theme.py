"""Calm, trustworthy Navy & White theme with Blue & Purple accents."""

from __future__ import annotations

import streamlit as st

CUSTOM_CSS = """
<style>
    .stApp {
        background-color: #F8FAFC;
        color: #0F1E36;
    }
    section[data-testid="stSidebar"] {
        background-color: #0F1E36;
        color: #FFFFFF;
    }
    section[data-testid="stSidebar"] * {
        color: #F1F5F9 !important;
    }
    .lex-hero {
        background: linear-gradient(135deg, #0F1E36 0%, #1E3A8A 60%, #5B21B6 100%);
        color: #FFFFFF;
        padding: 2rem 2.25rem;
        border-radius: 14px;
        margin-bottom: 1.5rem;
        box-shadow: 0 8px 24px rgba(15, 30, 54, 0.14);
    }
    .lex-hero h1, .lex-hero p {
        color: #FFFFFF !important;
        margin: 0.25rem 0;
    }
    .lex-card {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left: 4px solid #2563EB;
        border-radius: 10px;
        padding: 1.1rem 1.25rem;
        margin-bottom: 1rem;
        box-shadow: 0 2px 8px rgba(15, 30, 54, 0.04);
    }
    .lex-card-purple {
        border-left-color: #6D28D9;
    }
    .lex-badge {
        display: inline-block;
        padding: 0.2rem 0.6rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        margin-right: 0.35rem;
    }
    .badge-verified { background: #DCFCE7; color: #166534; }
    .badge-unverified { background: #FEE2E2; color: #991B1B; }
    .badge-inforce { background: #DBEAFE; color: #1E40AF; }
    .badge-upcoming { background: #EDE9FE; color: #5B21B6; }
    .badge-proposed { background: #F1F5F9; color: #475569; }
    .badge-high { background: #FEE2E2; color: #991B1B; }
    .badge-medium { background: #FEF3C7; color: #92400E; }
    .badge-low { background: #DCFCE7; color: #166534; }
    .lex-demo-banner {
        background: #EEF2FF;
        border: 1px solid #C7D2FE;
        color: #3730A3;
        padding: 0.6rem 1rem;
        border-radius: 8px;
        font-size: 0.9rem;
        margin-bottom: 1rem;
    }
</style>
"""


def inject_theme(demo_mode: bool) -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
    if demo_mode:
        st.markdown(
            '<div class="lex-demo-banner">'
            "<strong>DEMO MODE ACTIVE</strong> — Running deterministically over stored official corpus texts "
            "without a live LLM API key. Quotes are code-verified; legal interpretation still requires human review."
            "</div>",
            unsafe_allow_html=True,
        )
