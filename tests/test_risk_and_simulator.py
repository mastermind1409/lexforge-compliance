"""Tests for transparent risk scoring, what-if simulator, and ticket generation."""

from datetime import date
from pathlib import Path

from lexforge.engine.risk_scorer import evaluate_risk
from lexforge.engine.simulator import simulate_changes
from lexforge.engine.ticket_gen import generate_developer_tickets
from lexforge.models.domain import (
    ConflictClassification,
    ConflictFinding,
    ProductProfile,
    ProofCard,
    RiskLevel,
    TemporalStatus,
)

RULES_PATH = Path(__file__).resolve().parent.parent / "config" / "risk_rules.yaml"


def _demo_profile(**overrides) -> ProductProfile:
    base = dict(
        name="CarePulse AI",
        description="AI health triage app for patients in India and Germany.",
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
    base.update(overrides)
    return ProductProfile(**base)


def test_risk_scorer_flags_high_for_single_cloud_health_app() -> None:
    profile = _demo_profile()
    risk = evaluate_risk(profile, [], RULES_PATH)
    assert risk.overall_level == RiskLevel.HIGH
    rule_ids = {h.rule_id for h in risk.triggered_rules}
    assert "R-HIGH-01" in rule_ids
    assert "R-HIGH-02" in rule_ids
    assert "certified" not in risk.disclaimer.lower()


def test_what_if_simulator_shows_improvements_and_open_items() -> None:
    baseline = _demo_profile()
    improved_profile = _demo_profile(
        storage_topology="regional_split",
        consent_mechanism="granular_explicit",
        access_model="regional_rbac",
        encryption="customer_managed_keys",
        retention_days=180,
    )
    sim = simulate_changes(baseline, improved_profile, [], RULES_PATH)
    assert sim.baseline_risk == RiskLevel.HIGH
    assert sim.new_risk == RiskLevel.MEDIUM  # R-MED-04 still open due to CloudLLM vendor
    assert any("R-HIGH-01" in item for item in sim.improved)
    assert any("R-MED-04" in item for item in sim.still_open)


def test_ticket_generator_skips_unverified_cards() -> None:
    verified_card = ProofCard(
        claim="Explicit consent required for health data.",
        jurisdiction="EU",
        section_ref="Article 9(1)-(2)",
        exact_quote="data concerning health or data concerning a natural person's sex life",
        official_url="https://eur-lex.europa.eu/eli/reg/2016/679/oj",
        document_id="gdpr-2016-679",
        document_version="Regulation (EU) 2016/679",
        applies_to_product=True,
        applicability_reason="Processes health data.",
        temporal_status=TemporalStatus.IN_FORCE,
        confidence_reason="Exact match.",
        developer_task="Add granular explicit health-data consent gate.",
        quote_verified=True,
    )
    unverified_card = verified_card.model_copy(
        update={"id": "bad-1", "quote_verified": False}
    )

    tickets = generate_developer_tickets([verified_card, unverified_card])
    assert len(tickets) == 1
    assert tickets[0].priority == "P0"
    assert len(tickets[0].acceptance_tests) >= 2
