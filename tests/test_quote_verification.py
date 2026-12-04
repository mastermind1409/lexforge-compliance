"""Tests for deterministic code-enforced quote verification."""

from pathlib import Path

from lexforge.models.db import Database
from lexforge.models.domain import (
    ConfidenceLevel,
    HumanReviewStatus,
    LegalDocument,
    ProofCard,
)
from lexforge.verification.quote_checker import verify_proof_card


def _seed_doc(db: Database) -> LegalDocument:
    doc = LegalDocument(
        id="doc-gdpr-1",
        jurisdiction="EU",
        title="GDPR",
        version="Regulation (EU) 2016/679",
        official_url="https://eur-lex.europa.eu/eli/reg/2016/679/oj",
        sha256="abc123",
        raw_text=(
            "Article 9(1): Processing of personal data revealing racial or ethnic origin, "
            "political opinions, religious or philosophical beliefs, or trade union membership, "
            "and the processing of genetic data, biometric data for the purpose of uniquely "
            "identifying a natural person, data concerning health or data concerning a natural "
            "person's sex life or sexual orientation shall be prohibited."
        ),
    )
    db.save_document(doc)
    return doc


def test_real_quote_is_verified_and_human_review_stays_separate(tmp_path: Path) -> None:
    db = Database(tmp_path / "test.db")
    doc = _seed_doc(db)

    card = ProofCard(
        claim="Health data processing is restricted under GDPR Article 9.",
        jurisdiction="EU",
        section_ref="Article 9(1)",
        exact_quote="data concerning health or data concerning a natural person's sex life or sexual orientation shall be prohibited.",
        official_url=doc.official_url,
        document_id=doc.id,
        document_version=doc.version,
        applicability_reason="Product processes patient health records.",
        confidence=ConfidenceLevel.HIGH,
        confidence_reason="Exact match on health data.",
        developer_task="Gate health data processing behind explicit Article 9(2) basis.",
    )

    verified = verify_proof_card(card, db)
    assert verified.quote_verified is True
    assert verified.verification_attempts == 1
    # Quote verification must NEVER auto-approve human legal interpretation.
    assert verified.interpretation_review_status == HumanReviewStatus.UNREVIEWED


def test_fabricated_citation_is_rejected(tmp_path: Path) -> None:
    """Hypothetical test case: AI invents a plausible-sounding quote that is not in the document."""
    db = Database(tmp_path / "test.db")
    doc = _seed_doc(db)

    fabricated_card = ProofCard(
        claim="All AI health apps must store data exclusively in Frankfurt.",
        jurisdiction="EU",
        section_ref="Article 9(99)",
        exact_quote="All AI health apps shall store patient records exclusively on servers located in Frankfurt.",
        official_url=doc.official_url,
        document_id=doc.id,
        document_version=doc.version,
        applicability_reason="Hypothetical fabricated citation test.",
        confidence=ConfidenceLevel.HIGH,
        confidence_reason="Simulated AI hallucination.",
        developer_task="None — must be rejected.",
    )

    checked = verify_proof_card(fabricated_card, db)
    assert checked.quote_verified is False
    assert "not found" in checked.verification_notes.lower()


def test_version_mismatch_is_rejected(tmp_path: Path) -> None:
    db = Database(tmp_path / "test.db")
    doc = _seed_doc(db)

    card = ProofCard(
        claim="Health data processing is restricted.",
        jurisdiction="EU",
        section_ref="Article 9(1)",
        exact_quote="data concerning health or data concerning a natural person's sex life",
        official_url=doc.official_url,
        document_id=doc.id,
        document_version="Wrong Version 1995",
        applicability_reason="Testing version check.",
        confidence=ConfidenceLevel.MEDIUM,
        confidence_reason="Version mismatch test.",
        developer_task="Check version.",
    )

    checked = verify_proof_card(card, db)
    assert checked.quote_verified is False
    assert "version mismatch" in checked.verification_notes.lower()
