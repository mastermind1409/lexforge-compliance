"""End-to-end test for the AI Health App in India & Germany + verification retry loop."""

from datetime import date
from pathlib import Path

from lexforge.agents.orchestrator import run_lexforge_pipeline
from lexforge.engine.report_gen import build_markdown_report
from lexforge.ingestion.loader import load_corpus_from_manifest
from lexforge.models.db import Database
from lexforge.models.domain import HumanReviewStatus, ProductProfile, TemporalStatus

CORPUS_DIR = Path(__file__).resolve().parent.parent / "data" / "corpus"
RULES_PATH = Path(__file__).resolve().parent.parent / "config" / "risk_rules.yaml"


def test_e2e_health_app_journey(tmp_path: Path) -> None:
    db = Database(tmp_path / "e2e.db")
    load_corpus_from_manifest(CORPUS_DIR, db)

    profile = ProductProfile(
        name="CarePulse AI",
        description="AI health triage app launching in India and Germany.",
        jurisdictions=["IN", "DE"],
        data_categories=["health", "pii"],
        uses_ai=True,
        storage_topology="single_cloud",
        access_model="central_team",
        encryption="standard_tls_at_rest",
        retention_days=730,
        vendors=["CloudLLM"],
        consent_mechanism="bundled_terms",
        as_of_date=date(2026, 12, 4),
    )

    state = run_lexforge_pipeline(profile, db, RULES_PATH, demo_mode=True)

    cards = state["verified_cards"]
    assert len(cards) >= 8
    assert all(c.quote_verified is True for c in cards)
    assert all(c.interpretation_review_status == HumanReviewStatus.UNREVIEWED for c in cards)

    # Verify phased DPDP commencement as of 2026-12-04: GDPR in_force, DPDP Sec 4/6/8/16 upcoming
    eu_cards = [c for c in cards if c.jurisdiction == "EU"]
    in_cards = [c for c in cards if c.jurisdiction == "IN"]
    assert all(c.temporal_status == TemporalStatus.IN_FORCE for c in eu_cards)
    assert any(c.temporal_status == TemporalStatus.UPCOMING for c in in_cards)

    assert len(state["designs"]) == 3
    assert len(state["tickets"]) >= 5

    md = build_markdown_report(
        profile=profile,
        cards=cards,
        conflicts=state["conflicts"],
        risk=state["risk"],
        designs=state["designs"],
        tickets=state["tickets"],
        demo_mode=True,
    )
    assert "DEMO MODE" in md
    assert "does **not** certify legal compliance" in md


def test_verification_retry_loop_runs_once(tmp_path: Path) -> None:
    db = Database(tmp_path / "retry.db")
    load_corpus_from_manifest(CORPUS_DIR, db)

    profile = ProductProfile(
        name="CarePulse AI",
        description="AI health triage app.",
        jurisdictions=["IN", "DE"],
        data_categories=["health"],
        as_of_date=date(2026, 12, 4),
    )

    state = run_lexforge_pipeline(
        profile, db, RULES_PATH, demo_mode=True, simulate_bad_quote_once=True
    )
    assert state["retry_count"] == 1
    assert any("sending back to Analysis Agent once" in line for line in state["trace_log"])
    assert len(state["verified_cards"]) >= 8
