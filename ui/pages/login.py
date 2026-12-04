"""Login and Audit Log screen."""

from __future__ import annotations

import streamlit as st

from lexforge.auth.audit import AuditLogger
from lexforge.auth.auth import AuthService
from lexforge.models.db import Database
from lexforge.models.domain import Role


def render_login(db: Database, auth: AuthService, audit: AuditLogger) -> None:
    st.title("Sign In to LexForge")
    st.caption("Demo accounts: `admin / admin123!`, `lawyer / lawyer123!`, `developer / dev123!`, `viewer / viewer123!`")

    with st.form("login_form"):
        username = st.text_input("Username", value="lawyer")
        password = st.text_input("Password", type="password", value="lawyer123!")
        submitted = st.form_submit_button("Sign In")

    if submitted:
        user = auth.authenticate(username.strip(), password)
        if user:
            st.session_state["user"] = user
            st.success(f"Signed in as **{user.username}** (`{user.role.value}`)")
        else:
            st.error("Invalid username or password.")

    user = st.session_state.get("user")
    if user and user.role == Role.ADMIN:
        st.subheader("Recent Audit Log (Admin)")
        st.dataframe(audit.recent(20), use_container_width=True)
