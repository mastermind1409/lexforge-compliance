"""What-if Simulator: compare baseline vs modified product configuration."""

from __future__ import annotations

from pathlib import Path

from lexforge.engine.risk_scorer import evaluate_risk
from lexforge.models.domain import ConflictFinding, ProductProfile, SimulationResult


def simulate_changes(
    baseline: ProductProfile,
    modified: ProductProfile,
    conflicts: list[ConflictFinding],
    rules_path: Path,
    missing_evidence: list[str] | None = None,
) -> SimulationResult:
    """Compare risk rules before and after architecture/policy changes."""
    base_risk = evaluate_risk(baseline, conflicts, rules_path, missing_evidence)
    new_risk = evaluate_risk(modified, conflicts, rules_path, missing_evidence)

    base_ids = {h.rule_id: h for h in base_risk.triggered_rules}
    new_ids = {h.rule_id: h for h in new_risk.triggered_rules}

    improved: list[str] = [
        f"Resolved [{rid}]: {base_ids[rid].title}"
        for rid in base_ids
        if rid not in new_ids
    ]
    worsened: list[str] = [
        f"New risk [{rid}]: {new_ids[rid].title}"
        for rid in new_ids
        if rid not in base_ids
    ]
    still_open: list[str] = [
        f"Still open [{rid}]: {new_ids[rid].title}"
        for rid in new_ids
        if rid in base_ids
    ]

    if modified.storage_topology == "eu_only" and baseline.storage_topology != "eu_only":
        improved.append(
            "Fact-flip: EU patient data no longer leaves the EU, eliminating GDPR Ch. V cross-border transfer exposure."
        )
    elif modified.storage_topology == "regional_split" and baseline.storage_topology == "single_cloud":
        improved.append(
            "Regional split isolates India and EU/DE patient records, satisfying both DPDP Section 16 and GDPR Ch. V."
        )

    if missing_evidence:
        still_open.extend([f"Missing evidence: {item}" for item in missing_evidence])

    return SimulationResult(
        baseline_risk=base_risk.overall_level,
        new_risk=new_risk.overall_level,
        improved=improved,
        worsened=worsened,
        still_open=still_open,
    )
