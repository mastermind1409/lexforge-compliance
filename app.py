"""LexForge Streamlit & FastAPI application entry point."""

from __future__ import annotations

from fastapi import FastAPI
import streamlit as st

from config.settings import get_settings
from lexforge.auth.audit import AuditLogger
from lexforge.auth.auth import AuthService
from lexforge.ingestion.loader import load_corpus_from_manifest
from lexforge.models.db import Database
from ui.pages.conflict_matrix import render_conflict_matrix
from ui.pages.dashboard import render_dashboard
from ui.pages.landing import render_landing
from ui.pages.login import render_login
from ui.pages.product_form import render_product_form
from ui.pages.report import render_report
from ui.pages.research import render_research
from ui.pages.risk import render_risk
from ui.pages.simulator import render_simulator
from ui.pages.solutions import render_solutions
from ui.theme import inject_theme

app = FastAPI()


@app.get("/")
def home():
    return {"message": "LexForge is running successfully!"}


@st.cache_resource
def _bootstrap():
    settings = get_settings()
    db = Database(settings.db_path)
    audit = AuditLogger(db)
    auth = AuthService(db, audit)
    auth.ensure_demo_users()
    if not db.list_documents():
        load_corpus_from_manifest(settings.corpus_dir, db)
    return settings, db, audit, auth


def main() -> None:
    st.set_page_config(
        page_title="LexForge — Intelligent Compliance",
        page_icon="⚖️",
        layout="wide",
    )
    settings, db, audit, auth = _bootstrap()
    inject_theme(settings.demo_mode)

    user = st.session_state.get("user")
    st.sidebar.title("LexForge")
    st.sidebar.caption("Turning Global Legal Complexity into Intelligent Compliance.")
    if user:
        st.sidebar.success(f"{user.username} ({user.role.value})")
    else:
        st.sidebar.info("Not signed in")

    page = st.sidebar.radio(
        "Navigation",
        options=[
            "Landing",
            "Login",
            "Dashboard",
            "Product Form",
            "Research",
            "Conflict Matrix",
            "Risk",
            "Solutions",
            "Simulator",
            "Report",
        ],
    )

    if page == "Landing":
        render_landing()
    elif page == "Login":
        render_login(db, auth, audit)
    elif page == "Dashboard":
        render_dashboard()
    elif page == "Product Form":
        render_product_form(db, settings.risk_rules_path, audit, settings.demo_mode)
    elif page == "Research":
        render_research(db, audit, settings.uploads_dir, settings.upload_max_mb)
    elif page == "Conflict Matrix":
        render_conflict_matrix(db)
    elif page == "Risk":
        render_risk(settings.risk_rules_path)
    elif page == "Solutions":
        render_solutions()
    elif page == "Simulator":
        render_simulator(settings.risk_rules_path)
    elif page == "Report":
        render_report(settings.demo_mode)


if __name__ == "__main__":
    main()
