"""Legal Corpus Browser, Temporal Status & Secure Upload screen."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import streamlit as st

from lexforge.auth.audit import AuditLogger
from lexforge.auth.auth import AuthService
from lexforge.ingestion.loader import ingest_uploaded_file
from lexforge.models.db import Database
from lexforge.verification.temporal import evaluate_section_as_of


def render_research(db: Database, audit: AuditLogger, uploads_dir: Path, max_mb: int) -> None:
    st.title("Legal Research & Official Corpus")

    as_of = st.date_input("Inspect commencement status as of", value=date(2026, 12, 4))
    docs = db.list_documents()
    sections = db.list_sections()

    st.subheader(f"Stored Official Documents ({len(docs)})")
    for doc in docs:
        with st.expander(f"[{doc.jurisdiction}] {doc.title} — {doc.version}"):
            st.write(f"**Official URL:** {doc.official_url}")
            st.write(f"**SHA-256:** `{doc.sha256}`")
            doc_secs = [s for s in sections if s.document_id == doc.id]
            for sec in doc_secs:
                status, note = evaluate_section_as_of(sec, as_of)
                st.markdown(f"- **{sec.section_ref}** ({sec.title}) — `{status.value}`: {note}")

    st.divider()
    st.subheader("Secure Document Upload (PDF / TXT / MD)")
    user = st.session_state.get("user")
    if not user or not AuthService.can_upload_documents(user):
        st.info("Sign in as `admin` or `lawyer` to upload new official texts.")
        return

    with st.form("upload_doc_form"):
        uploaded = st.file_uploader("Choose legal text", type=["pdf", "txt", "md"])
        jur = st.text_input("Jurisdiction code (e.g. IN, EU, DE, US)", value="IN")
        title = st.text_input("Document Title")
        version = st.text_input("Version / Notification No.")
        url = st.text_input("Official Source URL")
        submit_up = st.form_submit_button("Verify & Ingest Document")

    if submit_up and uploaded is not None:
        try:
            doc = ingest_uploaded_file(
                filename=uploaded.name,
                file_bytes=uploaded.getvalue(),
                jurisdiction=jur,
                title=title,
                version=version,
                official_url=url,
                uploads_dir=uploads_dir,
                db=db,
                audit=audit,
                username=user.username,
                role=user.role.value,
                max_mb=max_mb,
            )
            st.success(f"Ingested `{doc.title}` (SHA-256 `{doc.sha256[:12]}...`).")
        except Exception as exc:
            st.error(f"Upload rejected: {exc}")
