"""Tests for 'Can Both Be Obeyed?' conflict classification."""

from datetime import date
from pathlib import Path

from lexforge.agents.orchestrator import run_lexforge_pipeline
from lexforge.ingestion.loader import load_corpus_from_manifest
from lexforge.models.db import Database
from lexforge.models.domain import ConflictClassification, ProductProfile

CORPUS_DIR = Path(__file__).resolve().parent.parent / "data" / "corpus"
RULES_PATH = Path(__file__).resolve().parent.parent / "config" / "risk_rules.yaml"


def test_real_overlap_and_apparent_conflict_classification(tmp_path: Path) -> None:
    db = Database(tmp_path / "conflict.db")
    load_corpus_from_manifest(CORPUS_DIR, db)

    profile = ProductProfile(
        name="CarePulse AI",
        description="AI health app for India and Germany",
        jurisdictions=["IN", "DE"],
        data_categories=["health", "pii"],
        storage_topology="single_cloud",
        as_of_date=date(2026, 12, 4),
    )
    state = run_lexforge_pipeline(profile, db, RULES_PATH, demo_mode=True)
    conflicts = state["conflicts"]

    # 1. Real overlap: GDPR Art. 32(1) vs DPDP Security Safeguards
    overlaps = [c for c in conflicts if c.classification == ConflictClassification.OVERLAP]
    assert len(overlaps) >= 1
    assert all(c.can_both_be_obeyed is True for c in overlaps)

    # 2. Apparent conflict: GDPR Art. 44 vs DPDP Sec. 16(1) -> Tension (NOT Direct Conflict)
    tensions = [c for c in conflicts if c.classification == ConflictClassification.TENSION]
    assert len(tensions) >= 1
    assert tensions[0].can_both_be_obeyed is True
    assert any("never leaves the eu" in f.lower() for f in tensions[0].fact_flip_conditions)
