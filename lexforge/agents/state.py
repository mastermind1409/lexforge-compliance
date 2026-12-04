"""Shared LangGraph state for the LexForge multi-agent pipeline."""

from __future__ import annotations

from typing import TypedDict

from lexforge.models.domain import (
    ConflictFinding,
    DeveloperTicket,
    DocumentSection,
    Duty,
    ProductProfile,
    ProofCard,
    RiskAssessment,
    SolutionDesign,
)


class LexForgeState(TypedDict, total=False):
    profile: ProductProfile
    demo_mode: bool
    simulate_bad_quote_once: bool

    # Research Agent outputs
    sections: list[DocumentSection]
    missing_jurisdictions: list[str]
    has_sufficient_evidence: bool
    evidence_message: str

    # Analysis Agent outputs
    candidate_cards: list[ProofCard]
    duties: list[Duty]

    # Verification Agent outputs (code-enforced)
    verified_cards: list[ProofCard]
    human_review_queue: list[ProofCard]
    retry_count: int
    needs_retry: bool

    # Conflict, Risk, Solutions outputs
    conflicts: list[ConflictFinding]
    risk: RiskAssessment
    designs: list[SolutionDesign]
    tickets: list[DeveloperTicket]

    # Execution trace for transparency
    trace_log: list[str]
