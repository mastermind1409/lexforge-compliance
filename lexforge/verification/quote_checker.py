"""Deterministic code-enforced quote verification.

Never rely on an LLM to verify its own citations. This module checks that
every ProofCard's exact_quote actually appears in the stored LegalDocument.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from lexforge.models.db import Database
from lexforge.models.domain import ProofCard


def _normalize_whitespace(text: str) -> str:
    """Collapse runs of whitespace to single spaces for resilient line-wrap matching."""
    return re.sub(r"\s+", " ", text).strip()


@dataclass(frozen=True)
class QuoteVerificationResult:
    verified: bool
    reason: str


def verify_quote_against_text(exact_quote: str, document_text: str) -> QuoteVerificationResult:
    """Check that `exact_quote` exists verbatim (modulo whitespace) in `document_text`."""
    if not exact_quote or not exact_quote.strip():
        return QuoteVerificationResult(False, "Empty quote cannot be verified.")
    if not document_text or not document_text.strip():
        return QuoteVerificationResult(False, "Stored document text is empty.")

    norm_quote = _normalize_whitespace(exact_quote)
    norm_doc = _normalize_whitespace(document_text)

    if len(norm_quote) < 12:
        return QuoteVerificationResult(
            False, "Quote is too short (< 12 chars) to verify reliably."
        )

    if norm_quote in norm_doc:
        return QuoteVerificationResult(
            True, "Exact quote matched in stored official document."
        )

    return QuoteVerificationResult(
        False,
        "Quote not found in stored document. Possible fabrication or misquotation.",
    )


def verify_proof_card(card: ProofCard, db: Database) -> ProofCard:
    """Verify a ProofCard against the stored document in SQLite and update its status."""
    doc = db.get_document(card.document_id)
    card.verification_attempts += 1

    if doc is None:
        card.quote_verified = False
        card.verification_notes = (
            f"Document '{card.document_id}' not found in stored corpus."
        )
        return card

    if doc.version != card.document_version:
        card.quote_verified = False
        card.verification_notes = (
            f"Document version mismatch: card cites '{card.document_version}', "
            f"stored document is '{doc.version}'."
        )
        return card

    result = verify_quote_against_text(card.exact_quote, doc.raw_text)
    card.quote_verified = result.verified
    card.verification_notes = result.reason
    return card
