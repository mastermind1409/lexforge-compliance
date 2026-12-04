"""Tests for corpus loading, secure upload, and missing-document honesty behavior."""

from pathlib import Path

import pytest

from lexforge.auth.audit import AuditLogger
from lexforge.ingestion.loader import ingest_uploaded_file, load_corpus_from_manifest
from lexforge.ingestion.retriever import CorpusRetriever
from lexforge.models.db import Database


def test_missing_document_returns_not_enough_evidence(tmp_path: Path) -> None:
    db = Database(tmp_path / "missing.db")
    retriever = CorpusRetriever(db)

    result = retriever.search(
        query="patient health data cross-border transfer",
        jurisdictions=["US"],
    )
    assert result.has_sufficient_evidence is False
    assert "US" in result.missing_jurisdictions
    assert "we don't have enough evidence" in result.message.lower()


def test_corpus_manifest_loads_gdpr_and_dpdp(tmp_path: Path) -> None:
    db = Database(tmp_path / "corpus.db")
    corpus_dir = Path(__file__).resolve().parent.parent / "data" / "corpus"
    count = load_corpus_from_manifest(corpus_dir, db)
    assert count == 3

    retriever = CorpusRetriever(db)
    res = retriever.search("health data consent transfer security", ["IN", "DE"])
    assert res.has_sufficient_evidence is True
    assert len(res.sections) >= 5


def test_secure_upload_rejects_disallowed_extension(tmp_path: Path) -> None:
    db = Database(tmp_path / "upload.db")
    audit = AuditLogger(db)

    with pytest.raises(ValueError, match="Unsupported file type"):
        ingest_uploaded_file(
            filename="malware.exe",
            file_bytes=b"MZ...",
            jurisdiction="IN",
            title="Bad",
            version="1.0",
            official_url="",
            uploads_dir=tmp_path / "uploads",
            db=db,
            audit=audit,
            username="admin",
            role="admin",
        )
