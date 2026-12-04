"""Downloadable Markdown and JSON report generator."""

from __future__ import annotations

import json
from datetime import datetime

from lexforge.models.domain import (
    ConflictFinding,
    DeveloperTicket,
    ProductProfile,
    ProofCard,
    RiskAssessment,
    SolutionDesign,
)


def build_markdown_report(
    profile: ProductProfile,
    cards: list[ProofCard],
    conflicts: list[ConflictFinding],
    risk: RiskAssessment,
    designs: list[SolutionDesign],
    tickets: list[DeveloperTicket],
    demo_mode: bool,
) -> str:
    mode_banner = (
        "> **DEMO MODE**: Generated using deterministic/curated analysis over stored official texts (no live LLM API key).\n\n"
        if demo_mode
        else ""
    )
    lines = [
        f"# LexForge Compliance & Architecture Report — {profile.name}",
        f"*Generated*: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')} | *As of date*: {profile.as_of_date.isoformat()}",
        "",
        mode_banner
        + "> **Important**: LexForge surfaces legal duties, quote-verified sources, open questions, and engineering designs. "
        "It does **not** certify legal compliance. Human legal review is tracked separately from quote verification.",
        "",
        "## 1. Product Profile",
        f"- **Jurisdictions**: {', '.join(profile.jurisdictions)}",
        f"- **Data Categories**: {', '.join(profile.data_categories)}",
        f"- **Storage Topology**: `{profile.storage_topology}` | **Access**: `{profile.access_model}` | **Encryption**: `{profile.encryption}`",
        f"- **Retention**: {profile.retention_days} days | **Consent**: `{profile.consent_mechanism}`",
        "",
        f"## 2. Risk Assessment: **{risk.overall_level.value}**",
    ]

    for hit in risk.triggered_rules:
        lines.append(f"- **[{hit.rule_id}] ({hit.level.value})** {hit.title}: {hit.reason}")
    if risk.missing_evidence_items:
        lines.append("\n### Missing Evidence / Open Questions")
        for item in risk.missing_evidence_items:
            lines.append(f"- {item}")

    lines.append("\n## 3. Conflict Matrix (\"Can Both Be Obeyed?\")")
    for c in conflicts:
        lines.extend(
            [
                f"### {c.duty_a_label} vs. {c.duty_b_label} — **{c.classification.value}**",
                f"- **Can both be obeyed?**: {c.can_both_be_obeyed}",
                f"- **Summary**: {c.plain_english_summary}",
                f"- **Satisfying design**: {c.satisfying_design}",
                f"- **Facts that change the answer**: {'; '.join(c.fact_flip_conditions) or 'None listed'}",
                "",
            ]
        )

    lines.append("## 4. Proof Cards")
    for card in cards:
        lines.extend(
            [
                f"### [{card.jurisdiction} {card.section_ref}] {card.claim}",
                f"- **Quote Verified (code)**: `{card.quote_verified}` | **Human Review**: `{card.interpretation_review_status.value}`",
                f"- **Temporal Status**: `{card.temporal_status.value}` (Effective: {card.effective_date or 'Unnotified'})",
                f"- **Quote**: \"{card.exact_quote}\"",
                f"- **Source**: {card.official_url} ({card.document_version})",
                f"- **Confidence**: `{card.confidence.value}` — {card.confidence_reason}",
                f"- **Developer Task**: {card.developer_task}",
                "",
            ]
        )

    lines.append("## 5. Solution Designs")
    for d in designs:
        lines.extend(
            [
                f"### {d.title} (`{d.tier.value}`)",
                d.summary,
                "- **Changes**: " + "; ".join(d.architecture_changes),
                "- **Tradeoffs**: " + "; ".join(d.tradeoffs),
                "",
            ]
        )

    lines.append("## 6. Developer Tickets")
    for t in tickets:
        lines.append(f"- **{t.id} ({t.priority})**: {t.title}")
        for at in t.acceptance_tests:
            lines.append(f"  - [ ] {at}")

    return "\n".join(lines)


def build_json_report(
    profile: ProductProfile,
    cards: list[ProofCard],
    conflicts: list[ConflictFinding],
    risk: RiskAssessment,
    designs: list[SolutionDesign],
    tickets: list[DeveloperTicket],
    demo_mode: bool,
) -> str:
    payload = {
        "demo_mode": demo_mode,
        "disclaimer": risk.disclaimer,
        "product": profile.model_dump(mode="json"),
        "risk": risk.model_dump(mode="json"),
        "conflicts": [c.model_dump(mode="json") for c in conflicts],
        "proof_cards": [c.model_dump(mode="json") for c in cards],
        "designs": [d.model_dump(mode="json") for d in designs],
        "tickets": [t.model_dump(mode="json") for t in tickets],
    }
    return json.dumps(payload, indent=2)
