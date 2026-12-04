"""Product Profile & As-Of Date intake form."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import streamlit as st

from lexforge.agents.orchestrator import run_lexforge_pipeline
from lexforge.auth.audit import AuditLogger
from lexforge.auth.auth import AuthService
from lexforge.models.db import Database
from lexforge.models.domain import ProductProfile


def render_product_form(db: Database, rules_path: Path, audit: AuditLogger, demo_mode: bool) -> None:
    st.title("Product & Architecture Intake")
    user = st.session_state.get("user")

    with st.form("product_intake_form"):
        name = st.text_input("Product Name", value="CarePulse AI")
        description = st.text_area(
            "Product Description",
            value="AI health triage app for patients in India and Germany storing patient records and running AI symptom analysis.",
        )
        col1, col2 = st.columns(2)
        with col1:
            jurisdictions = st.multiselect(
                "Target Jurisdictions",
                options=["IN", "DE", "EU", "US"],
                default=["IN", "DE"],
            )
            data_categories = st.multiselect(
                "Data Categories",
                options=["health", "pii", "financial", "biometric"],
                default=["health", "pii"],
            )
            storage_topology = st.selectbox(
                "Storage Topology",
                options=["single_cloud", "regional_split", "eu_only"],
                index=0,
            )
            access_model = st.selectbox(
                "Access Model",
                options=["central_team", "regional_rbac", "zero_trust"],
                index=0,
            )
        with col2:
            encryption = st.selectbox(
                "Encryption",
                options=["standard_tls_at_rest", "customer_managed_keys", "e2ee"],
                index=0,
            )
            consent_mechanism = st.selectbox(
                "Consent Mechanism",
                options=["bundled_terms", "granular_explicit", "double_opt_in"],
                index=0,
            )
            retention_days = st.number_input("Retention (days)", min_value=30, max_value=3650, value=730)
            as_of_date = st.date_input("As-of Date (Time Matters)", value=date(2026, 12, 4))

        vendors_raw = st.text_input("External Vendors (comma-separated)", value="CloudLLM")
        submitted = st.form_submit_button("Run LexForge Analysis", type="primary")

    if submitted:
        if user and not AuthService.can_run_analysis(user):
            st.error("Your role (`viewer`) cannot run new analyses.")
            return

        profile = ProductProfile(
            name=name.strip() or "Unnamed Product",
            description=description.strip(),
            jurisdictions=jurisdictions or ["IN", "DE"],
            data_categories=data_categories or ["health"],
            storage_topology=storage_topology,
            access_model=access_model,
            encryption=encryption,
            retention_days=int(retention_days),
            vendors=[v.strip() for v in vendors_raw.split(",") if v.strip()],
            consent_mechanism=consent_mechanism,
            as_of_date=as_of_date,
        )

        with st.spinner("Running multi-agent legal research, verification, and conflict analysis..."):
            state = run_lexforge_pipeline(profile, db, rules_path, demo_mode=demo_mode)

        st.session_state["profile"] = profile
        st.session_state["analysis_state"] = state
        if user:
            audit.log(user.username, user.role.value, "ANALYSIS_RUN", details=profile.name)
        st.success("Analysis complete! Explore **Dashboard**, **Conflict Matrix**, **Risk**, **Solutions**, and **Simulator**.")
