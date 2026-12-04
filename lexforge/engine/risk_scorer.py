"""Transparent rule-based risk scorer backed by config/risk_rules.yaml."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from lexforge.models.domain import (
    ConflictClassification,
    ConflictFinding,
    ProductProfile,
    RiskAssessment,
    RiskLevel,
    RiskRuleHit,
)

_LEVEL_ORDER = {RiskLevel.LOW: 0, RiskLevel.MEDIUM: 1, RiskLevel.HIGH: 2}


def load_risk_rules(rules_path: Path) -> list[dict[str, Any]]:
    data = yaml.safe_load(rules_path.read_text(encoding="utf-8"))
    return data.get("rules", [])


def _matches_condition(cond: dict[str, Any], profile: ProductProfile) -> bool:
    if "data_category" in cond and cond["data_category"] not in profile.data_categories:
        return False
    if "storage_topology" in cond and profile.storage_topology != cond["storage_topology"]:
        return False
    if "storage_topology_not" in cond and profile.storage_topology == cond["storage_topology_not"]:
        return False
    if "multi_jurisdiction" in cond:
        is_multi = len(set(profile.jurisdictions)) > 1
        if is_multi != bool(cond["multi_jurisdiction"]):
            return False
    if "consent_mechanism" in cond and profile.consent_mechanism != cond["consent_mechanism"]:
        return False
    if "access_model" in cond and profile.access_model != cond["access_model"]:
        return False
    if "encryption" in cond and profile.encryption != cond["encryption"]:
        return False
    if "retention_days_gt" in cond and not (profile.retention_days > int(cond["retention_days_gt"])):
        return False
    if "has_vendors" in cond and bool(profile.vendors) != bool(cond["has_vendors"]):
        return False
    return True


def evaluate_risk(
    profile: ProductProfile,
    conflicts: list[ConflictFinding],
    rules_path: Path,
    missing_evidence: list[str] | None = None,
) -> RiskAssessment:
    """Evaluate Low/Medium/High risk using explicit YAML rules + conflict findings."""
    rules = load_risk_rules(rules_path)
    hits: list[RiskRuleHit] = []
    highest = RiskLevel.LOW

    for rule in rules:
        if _matches_condition(rule.get("condition", {}), profile):
            lvl = RiskLevel(rule["level"])
            hits.append(
                RiskRuleHit(
                    rule_id=rule["id"],
                    title=rule["title"],
                    level=lvl,
                    reason=rule["reason"].strip(),
                )
            )
            if _LEVEL_ORDER[lvl] > _LEVEL_ORDER[highest]:
                highest = lvl

    for c in conflicts:
        if c.classification == ConflictClassification.POSSIBLE_DIRECT_CONFLICT:
            highest = RiskLevel.HIGH
            hits.append(
                RiskRuleHit(
                    rule_id="R-CONFLICT-DIRECT",
                    title=f"Possible Direct Conflict: {c.duty_a_label} vs {c.duty_b_label}",
                    level=RiskLevel.HIGH,
                    reason="No design satisfying both duties was found; lawyer confirmation required.",
                )
            )
        elif c.classification == ConflictClassification.TENSION and _LEVEL_ORDER[highest] < 1:
            highest = RiskLevel.MEDIUM

    return RiskAssessment(
        overall_level=highest,
        triggered_rules=hits,
        missing_evidence_items=missing_evidence or [],
    )
