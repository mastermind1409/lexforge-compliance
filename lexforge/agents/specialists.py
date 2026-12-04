"""Six specialist agent nodes coordinated by the LangGraph orchestrator."""

from __future__ import annotations

from pathlib import Path

from lexforge.agents.demo_provider import (
    analyze_demo_conflicts,
    build_demo_designs,
    build_demo_proof_cards,
)
from lexforge.agents.state import LexForgeState
from lexforge.engine.risk_scorer import evaluate_risk
from lexforge.engine.ticket_gen import generate_developer_tickets
from lexforge.ingestion.retriever import CorpusRetriever
from lexforge.models.db import Database
from lexforge.models.domain import HumanReviewStatus, ProofCard
from lexforge.verification.quote_checker import verify_proof_card


def make_research_node(db: Database):
    retriever = CorpusRetriever(db)

    def research_agent(state: LexForgeState) -> dict:
        profile = state["profile"]
        query = (
            f"{profile.description} {' '.join(profile.data_categories)} "
            f"{profile.storage_topology} {profile.consent_mechanism} transfer security retention"
        )
        res = retriever.search(query=query, jurisdictions=profile.jurisdictions, top_k=14)
        trace = list(state.get("trace_log", []))
        trace.append(f"[Research Agent] {res.message}")
        return {
            "sections": res.sections,
            "missing_jurisdictions": res.missing_jurisdictions,
            "has_sufficient_evidence": res.has_sufficient_evidence,
            "evidence_message": res.message,
            "trace_log": trace,
        }

    return research_agent


def make_analysis_node(db: Database):
    def analysis_agent(state: LexForgeState) -> dict:
        profile = state["profile"]
        sections = state.get("sections", [])
        retry_count = state.get("retry_count", 0)
        # If simulate_bad_quote_once is True, inject a bad quote on attempt 0 only,
        # so the retry loop can either recover or route to human review.
        inject_bad = bool(state.get("simulate_bad_quote_once", False)) and retry_count == 0

        cards, duties = build_demo_proof_cards(
            profile=profile,
            sections=sections,
            db=db,
            inject_bad_quote=inject_bad,
        )
        trace = list(state.get("trace_log", []))
        trace.append(
            f"[Analysis Agent] Extracted {len(cards)} candidate ProofCards (attempt {retry_count + 1})."
        )
        return {
            "candidate_cards": cards,
            "duties": duties,
            "trace_log": trace,
        }

    return analysis_agent


def make_verification_node(db: Database):
    def verification_agent(state: LexForgeState) -> dict:
        candidates = state.get("candidate_cards", [])
        retry_count = state.get("retry_count", 0)
        trace = list(state.get("trace_log", []))

        verified: list[ProofCard] = []
        failed: list[ProofCard] = []
        for card in candidates:
            checked = verify_proof_card(card, db)
            if checked.quote_verified:
                db.save_proof_card(checked)
                verified.append(checked)
            else:
                failed.append(checked)

        if failed and retry_count < 1:
            trace.append(
                f"[Verification Agent] {len(failed)} card(s) failed code quote check; sending back to Analysis Agent once."
            )
            return {
                "verified_cards": verified,
                "human_review_queue": list(state.get("human_review_queue", [])),
                "retry_count": retry_count + 1,
                "needs_retry": True,
                "trace_log": trace,
            }

        human_queue = list(state.get("human_review_queue", []))
        for bad_card in failed:
            bad_card.interpretation_review_status = HumanReviewStatus.NEEDS_LAWYER
            db.save_proof_card(bad_card)
            human_queue.append(bad_card)

        if failed:
            trace.append(
                f"[Verification Agent] {len(failed)} card(s) still failed after retry; routed to Human Review."
            )
        else:
            trace.append(
                f"[Verification Agent] All {len(verified)} ProofCards passed code-enforced quote verification."
            )

        return {
            "verified_cards": verified,
            "human_review_queue": human_queue,
            "needs_retry": False,
            "trace_log": trace,
        }

    return verification_agent


def conflict_agent(state: LexForgeState) -> dict:
    profile = state["profile"]
    cards = state.get("verified_cards", [])
    duties = state.get("duties", [])
    conflicts = analyze_demo_conflicts(profile, cards, duties)
    trace = list(state.get("trace_log", []))
    trace.append(
        f"[Conflict Agent] Evaluated 'Can both be obeyed?' across {len(conflicts)} rule pairs."
    )
    return {"conflicts": conflicts, "trace_log": trace}


def make_risk_node(rules_path: Path):
    def risk_agent(state: LexForgeState) -> dict:
        profile = state["profile"]
        conflicts = state.get("conflicts", [])
        missing = [
            f"No official stored documents for jurisdiction: {j}"
            for j in state.get("missing_jurisdictions", [])
        ]
        risk = evaluate_risk(profile, conflicts, rules_path, missing_evidence=missing)
        trace = list(state.get("trace_log", []))
        trace.append(
            f"[Risk Agent] Rated risk {risk.overall_level.value} ({len(risk.triggered_rules)} rule hits)."
        )
        return {"risk": risk, "trace_log": trace}

    return risk_agent


def solutions_agent(state: LexForgeState) -> dict:
    profile = state["profile"]
    cards = state.get("verified_cards", [])
    designs = build_demo_designs(profile)
    tickets = generate_developer_tickets(cards)
    trace = list(state.get("trace_log", []))
    trace.append(
        f"[Solutions Agent] Generated {len(designs)} architecture designs and {len(tickets)} developer tickets."
    )
    return {"designs": designs, "tickets": tickets, "trace_log": trace}
