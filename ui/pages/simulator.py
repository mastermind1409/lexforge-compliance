"""What-If Simulator screen."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from lexforge.engine.simulator import simulate_changes


def render_simulator(rules_path: Path) -> None:
    st.title("What-If Architecture Simulator")
    state = st.session_state.get("analysis_state")
    baseline = st.session_state.get("profile")
    if not state or not baseline:
        st.info("Run an analysis on the **Product Form** page first.")
        return

    with st.form("simulator_form"):
        c1, c2 = st.columns(2)
        with c1:
            storage = st.selectbox(
                "Storage Topology",
                options=["single_cloud", "regional_split", "eu_only"],
                index=["single_cloud", "regional_split", "eu_only"].index(baseline.storage_topology),
            )
            access = st.selectbox(
                "Access Model",
                options=["central_team", "regional_rbac", "zero_trust"],
                index=["central_team", "regional_rbac", "zero_trust"].index(baseline.access_model),
            )
            encryption = st.selectbox(
                "Encryption",
                options=["standard_tls_at_rest", "customer_managed_keys", "e2ee"],
                index=["standard_tls_at_rest", "customer_managed_keys", "e2ee"].index(baseline.encryption),
            )
        with c2:
            consent = st.selectbox(
                "Consent Mechanism",
                options=["bundled_terms", "granular_explicit", "double_opt_in"],
                index=["bundled_terms", "granular_explicit", "double_opt_in"].index(baseline.consent_mechanism),
            )
            retention = st.number_input("Retention (days)", min_value=30, max_value=3650, value=baseline.retention_days)
            vendors_raw = st.text_input("Vendors (comma-separated)", value=", ".join(baseline.vendors))

        analyse = st.form_submit_button("Analyse Changes", type="primary")

    if analyse:
        modified = baseline.model_copy(
            update={
                "storage_topology": storage,
                "access_model": access,
                "encryption": encryption,
                "consent_mechanism": consent,
                "retention_days": int(retention),
                "vendors": [v.strip() for v in vendors_raw.split(",") if v.strip()],
            }
        )
        sim = simulate_changes(
            baseline=baseline,
            modified=modified,
            conflicts=state.get("conflicts", []),
            rules_path=rules_path,
            missing_evidence=state["risk"].missing_evidence_items,
        )

        m1, m2 = st.columns(2)
        m1.metric("Baseline Risk", sim.baseline_risk.value)
        m2.metric("Simulated Risk", sim.new_risk.value)

        col_a, col_b, col_c = st.columns(3)
        with col_a:
            st.subheader("Improved")
            for item in sim.improved or ["No improvements triggered."]:
                st.success(item)
        with col_b:
            st.subheader("Worsened")
            for item in sim.worsened or ["No new risks introduced."]:
                st.error(item)
        with col_c:
            st.subheader("Still Open")
            for item in sim.still_open or ["No remaining rule hits."]:
                st.warning(item)
