"""Landing screen."""

from __future__ import annotations

import streamlit as st


def render_landing() -> None:
    st.markdown(
        """
        <div class="lex-hero">
            <h1>LexForge</h1>
            <p style="font-size:1.15rem; opacity:0.95;">Turning Global Legal Complexity into Intelligent Compliance.</p>
            <p style="font-size:0.95rem; opacity:0.85; margin-top:0.75rem;">
                Instead of a vague <em>"it depends"</em>, LexForge shows the exact rule, where it says so,
                what is still unknown, and what your engineering team should build next.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            '<div class="lex-card"><h4>Can Both Be Obeyed?</h4>'
            "<p>Different rules are not always conflicting. LexForge looks for a design that satisfies both "
            "before flagging a possible Direct Conflict.</p></div>",
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            '<div class="lex-card lex-card-purple"><h4>No Source, No Card</h4>'
            "<p>Every quote is verified in code against stored official texts, keeping deterministic quote checks "
            "separate from human legal review.</p></div>",
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            '<div class="lex-card"><h4>Time Matters</h4>'
            "<p>Pick any <em>as-of</em> date to see what is in force today, what is upcoming in phases "
            "(like India's DPDP Act &amp; Rules), and what is proposed.</p></div>",
            unsafe_allow_html=True,
        )

    st.info(
        "Demo Scenario Ready: **CarePulse AI** — an AI health app launching in **India** and **Germany**. "
        "Sign in via the **Login** page in the sidebar to run the full end-to-end journey."
    )
