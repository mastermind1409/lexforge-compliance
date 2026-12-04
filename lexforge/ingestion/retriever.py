"""Section retrieval with optional ChromaDB + SentenceTransformers and deterministic fallback."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from lexforge.models.db import Database
from lexforge.models.domain import DocumentSection


@dataclass
class RetrievalResult:
    sections: list[DocumentSection]
    missing_jurisdictions: list[str]
    has_sufficient_evidence: bool
    message: str


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]{3,}", text.lower()))


class CorpusRetriever:
    """Retrieves relevant legal sections from SQLite (and optionally ChromaDB)."""

    def __init__(self, db: Database, chroma_path: Optional[Path] = None):
        self.db = db
        self.chroma_path = chroma_path

    def search(
        self,
        query: str,
        jurisdictions: list[str],
        top_k: int = 8,
    ) -> RetrievalResult:
        normalized_jurs = [j.upper() for j in jurisdictions]
        # Map DE -> EU for GDPR applicability while still checking DE-specific docs if any
        effective_jurs: list[str] = []
        for j in normalized_jurs:
            if j == "DE" and "EU" not in effective_jurs:
                effective_jurs.append("EU")
            if j not in effective_jurs:
                effective_jurs.append(j)

        missing: list[str] = []
        candidate_sections: list[DocumentSection] = []

        for jur in normalized_jurs:
            lookup_jurs = ["EU", "DE"] if jur == "DE" else [jur]
            found_for_jur: list[DocumentSection] = []
            for lj in lookup_jurs:
                found_for_jur.extend(self.db.list_sections(lj))
            if not found_for_jur:
                missing.append(jur)
            else:
                for sec in found_for_jur:
                    if sec.id not in {s.id for s in candidate_sections}:
                        candidate_sections.append(sec)

        if not candidate_sections:
            return RetrievalResult(
                sections=[],
                missing_jurisdictions=missing,
                has_sufficient_evidence=False,
                message=(
                    "We don't have enough evidence: no official documents are loaded "
                    f"for {', '.join(missing)}."
                ),
            )

        q_tokens = _tokenize(query)
        scored: list[tuple[int, DocumentSection]] = []
        for sec in candidate_sections:
            sec_tokens = _tokenize(f"{sec.section_ref} {sec.title} {sec.text}")
            score = len(q_tokens & sec_tokens)
            scored.append((score, sec))

        scored.sort(key=lambda pair: pair[0], reverse=True)
        top_sections = [sec for _, sec in scored[:top_k]]

        if missing:
            return RetrievalResult(
                sections=top_sections,
                missing_jurisdictions=missing,
                has_sufficient_evidence=False,
                message=(
                    f"Partial evidence only. Missing stored documents for: {', '.join(missing)}. "
                    "We don't have enough evidence for the missing jurisdiction(s)."
                ),
            )

        return RetrievalResult(
            sections=top_sections,
            missing_jurisdictions=[],
            has_sufficient_evidence=True,
            message=f"Retrieved {len(top_sections)} sections from stored official corpus.",
        )
