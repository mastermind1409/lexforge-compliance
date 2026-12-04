"""Deterministic Demo Mode provider (works without any LLM API key).

All quotes are drawn directly from the stored official corpus sections and
still pass through the code-enforced quote_checker and temporal evaluator.
"""

from __future__ import annotations

from lexforge.models.domain import (
    ConfidenceLevel,
    ConflictClassification,
    ConflictFinding,
    DesignTier,
    DocumentSection,
    Duty,
    ProductProfile,
    ProofCard,
    SolutionDesign,
)
from lexforge.models.db import Database
from lexforge.verification.temporal import evaluate_section_as_of


def _first_sentences(text: str, max_chars: int = 260) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= max_chars:
        return cleaned
    cut = cleaned[:max_chars].rsplit(" ", 1)[0]
    return cut


_SECTION_METADATA: dict[str, tuple[str, str, ConfidenceLevel, str]] = {
    "Article 9(1)-(2)": (
        "Health data processing is prohibited unless explicit consent or another Article 9(2) exception applies.",
        "Gate AI health triage behind an unbundled explicit consent flow.",
        ConfidenceLevel.HIGH,
        "Product explicitly processes patient health data in EU/DE.",
    ),
    "Article 32(1)": (
        "Implement state-of-the-art encryption, pseudonymisation, and ongoing security resilience.",
        "Enable encryption at rest/in transit and pseudonymise patient identifiers.",
        ConfidenceLevel.HIGH,
        "Applies to all EU personal data controllers and processors.",
    ),
    "Article 44": (
        "Cross-border transfers outside the EEA must comply with GDPR Chapter V conditions.",
        "Document transfer flows and enforce Chapter V transfer safeguards.",
        ConfidenceLevel.HIGH,
        "Triggered when EU/DE records are stored or accessed outside the EEA.",
    ),
    "Article 46(1)-(2)": (
        "Without an adequacy decision, transfers outside the EEA require appropriate safeguards such as SCCs.",
        "Execute EU Standard Contractual Clauses (SCCs) or keep EU data in-region.",
        ConfidenceLevel.HIGH,
        "India currently has no EU adequacy decision; safeguards are required if transferring.",
    ),
    "Article 5(1)(b)-(f)": (
        "Enforce purpose limitation, data minimisation, storage limitation, and integrity/confidentiality.",
        "Configure automated retention deletion and strip unnecessary fields before AI inference.",
        ConfidenceLevel.HIGH,
        "Core GDPR processing principles apply to all personal data.",
    ),
    "Section 4(1)": (
        "Personal data may only be processed for a lawful purpose with Data Principal consent or legitimate use.",
        "Require valid consent or documented legitimate-use basis for India users.",
        ConfidenceLevel.MEDIUM,
        "Applies to India users once DPDP Phase 2 commences.",
    ),
    "Section 6(1)": (
        "Consent must be free, specific, informed, unconditional, and unambiguous with clear affirmative action.",
        "Replace bundled terms with granular, itemised opt-in checkboxes.",
        ConfidenceLevel.HIGH,
        "Applies to consent-based processing in India upon commencement.",
    ),
    "Section 8(5)-(7)": (
        "Maintain reasonable security safeguards and erase data upon consent withdrawal or purpose completion.",
        "Implement consent-withdrawal erasure API and scheduled retention purge.",
        ConfidenceLevel.HIGH,
        "Applies to Data Fiduciaries handling Indian residents' data upon commencement.",
    ),
    "Section 16(1)": (
        "Central Government may restrict transfers of personal data to notified countries or territories.",
        "Tag records by residency and support configurable country-blocklist routing.",
        ConfidenceLevel.MEDIUM,
        "Exact restricted-country list depends on future Central Government notification.",
    ),
    "Rule 3": (
        "Provide a standalone, itemised notice describing personal data and specified purposes.",
        "Render a standalone plain-language data notice before collecting health data.",
        ConfidenceLevel.HIGH,
        "Applies to Data Fiduciaries upon DPDP Rules commencement.",
    ),
    "Rule 6": (
        "Use encryption, obfuscation, masking, or virtual tokens plus access controls and logs.",
        "Add field-level masking/tokenisation and immutable access-detection logs.",
        ConfidenceLevel.HIGH,
        "Directly relevant to cloud health database architecture.",
    ),
    "Rule 8": (
        "Erase personal data after the prescribed inactivity period while retaining minimum access logs.",
        "Separate short-lived clinical payload retention from minimum audit-log retention.",
        ConfidenceLevel.MEDIUM,
        "Specific retention durations depend on entity class in Rules schedule.",
    ),
    "Rule 15": (
        "Cross-border transfers remain subject to Central Government orders regarding foreign State/agency access.",
        "Track government-access orders and vendor jurisdictions in transfer register.",
        ConfidenceLevel.LOW,
        "Marked proposed/subject to future government order; monitor official notifications.",
    ),
}


def build_demo_proof_cards(
    profile: ProductProfile,
    sections: list[DocumentSection],
    db: Database,
    inject_bad_quote: bool = False,
) -> tuple[list[ProofCard], list[Duty]]:
    cards: list[ProofCard] = []
    duties: list[Duty] = []

    for idx, sec in enumerate(sections):
        doc = db.get_document(sec.document_id)
        if not doc or not sec.text.strip():
            continue

        t_status, t_note = evaluate_section_as_of(sec, profile.as_of_date)
        meta = _SECTION_METADATA.get(sec.section_ref)
        if meta:
            claim, dev_task, conf, conf_reason = meta
        else:
            claim = f"Duty under {sec.jurisdiction} {sec.section_ref}: {sec.title}"
            dev_task = f"Review and implement controls for {sec.section_ref}."
            conf = ConfidenceLevel.MEDIUM
            conf_reason = "Derived from stored section text."

        quote = _first_sentences(sec.text)
        if inject_bad_quote and idx == 0:
            quote = "HYPOTHETICAL FABRICATED QUOTE: All health apps must use local servers only."

        card = ProofCard(
            claim=claim,
            jurisdiction=sec.jurisdiction,
            section_ref=sec.section_ref,
            exact_quote=quote,
            official_url=doc.official_url,
            document_id=doc.id,
            document_version=doc.version,
            applies_to_product=True,
            applicability_reason=f"{t_note} Applies to {profile.name} ({', '.join(profile.data_categories)}).",
            effective_date=sec.effective_date,
            temporal_status=t_status,
            confidence=conf,
            confidence_reason=conf_reason,
            developer_task=dev_task,
        )
        cards.append(card)
        duties.append(
            Duty(
                jurisdiction=sec.jurisdiction,
                title=f"{sec.jurisdiction} {sec.section_ref}",
                obligation_summary=claim,
                proof_card_id=card.id,
            )
        )

    return cards, duties


def analyze_demo_conflicts(
    profile: ProductProfile,
    cards: list[ProofCard],
    duties: list[Duty],
) -> list[ConflictFinding]:
    """Answer 'Can both be obeyed?' for key EU vs. India pairs."""
    by_ref = {c.section_ref: c for c in cards}
    findings: list[ConflictFinding] = []

    # 1. Cross-border storage: GDPR Art. 44/46 vs DPDP Sec. 16(1) (Apparent conflict -> Tension)
    if "Article 44" in by_ref and "Section 16(1)" in by_ref:
        c_eu = by_ref["Article 44"]
        c_in = by_ref["Section 16(1)"]
        is_eu_only = profile.storage_topology == "eu_only"
        is_split = profile.storage_topology == "regional_split"
        findings.append(
            ConflictFinding(
                duty_a_id=c_eu.id,
                duty_b_id=c_in.id,
                duty_a_label="GDPR Article 44 (EU Cross-Border Transfer)",
                duty_b_label="DPDP Section 16(1) (India Transfer Restrictions)",
                classification=(
                    ConflictClassification.NO_CONFLICT
                    if is_split
                    else ConflictClassification.TENSION
                ),
                can_both_be_obeyed=True,
                satisfying_design=(
                    "Regional Split (EU records in EU, India records in India) satisfies both immediately. "
                    "Alternatively, a single EU cloud database satisfies GDPR Ch. V and is permitted under "
                    "DPDP Sec. 16(1) unless India notifies the EU as a restricted territory."
                ),
                fact_flip_conditions=[
                    "If EU patient data never leaves the EU, GDPR Chapter V cross-border transfer duties disappear.",
                    "If India's Central Government notifies a restriction on the hosting country under Sec. 16(1), single-cloud storage in that country becomes a Direct Conflict.",
                ],
                plain_english_summary=(
                    "Different rules, NOT a direct conflict: both can be obeyed by splitting storage by region "
                    "or hosting in a non-restricted region with GDPR transfer safeguards."
                    if not is_eu_only
                    else "EU-only storage avoids GDPR Ch. V transfers, but India patient data still depends on Sec. 16(1) notifications."
                ),
                proof_card_ids=[c_eu.id, c_in.id],
            )
        )

    # 2. Security safeguards: GDPR Art. 32(1) vs DPDP Sec. 8(5) / Rule 6 (Real Overlap)
    if "Article 32(1)" in by_ref and ("Rule 6" in by_ref or "Section 8(5)-(7)" in by_ref):
        c_eu = by_ref["Article 32(1)"]
        c_in = by_ref.get("Rule 6") or by_ref["Section 8(5)-(7)"]
        findings.append(
            ConflictFinding(
                duty_a_id=c_eu.id,
                duty_b_id=c_in.id,
                duty_a_label="GDPR Article 32(1) (Security of Processing)",
                duty_b_label=f"DPDP {c_in.section_ref} (Reasonable Security Safeguards)",
                classification=ConflictClassification.OVERLAP,
                can_both_be_obeyed=True,
                satisfying_design=(
                    "Implement encryption at rest/in transit, pseudonymisation/virtual tokens, "
                    "regional RBAC, and immutable access-detection logs once for all regions."
                ),
                fact_flip_conditions=[
                    "Stronger technical controls (CMK + masking + access logs) satisfy both jurisdictions simultaneously."
                ],
                plain_english_summary=(
                    "Real overlap: both laws require strong encryption, access control, and breach prevention. "
                    "Building to the stricter combined bar satisfies both."
                ),
                proof_card_ids=[c_eu.id, c_in.id],
            )
        )

    # 3. Consent & Notice: GDPR Art. 9(1)-(2) vs DPDP Sec. 6(1) (Overlap)
    if "Article 9(1)-(2)" in by_ref and "Section 6(1)" in by_ref:
        c_eu = by_ref["Article 9(1)-(2)"]
        c_in = by_ref["Section 6(1)"]
        findings.append(
            ConflictFinding(
                duty_a_id=c_eu.id,
                duty_b_id=c_in.id,
                duty_a_label="GDPR Article 9(2)(a) (Explicit Health Consent)",
                duty_b_label="DPDP Section 6(1) (Free, Specific, Unconditional Consent)",
                classification=ConflictClassification.OVERLAP,
                can_both_be_obeyed=True,
                satisfying_design=(
                    "Present an unbundled, itemised consent screen with separate affirmative toggles "
                    "for health triage and AI model improvement."
                ),
                fact_flip_conditions=[
                    "If bundled terms are used, both GDPR Art. 9(2)(a) and DPDP Sec. 6(1) fail."
                ],
                plain_english_summary=(
                    "Overlap: both reject bundled consent for health data. One granular, unbundled consent UI satisfies both."
                ),
                proof_card_ids=[c_eu.id, c_in.id],
            )
        )

    return findings


def build_demo_designs(profile: ProductProfile) -> list[SolutionDesign]:
    return [
        SolutionDesign(
            tier=DesignTier.MINIMUM_CHANGE,
            title="Option 1: Minimum Change (Single EU Cloud + Safeguards)",
            summary="Keep one cloud database in the EU, add GDPR transfer safeguards, and upgrade consent.",
            architecture_changes=[
                "Host single database in an EU region (e.g., Frankfurt) so EU data stays in the EEA.",
                "Replace bundled terms with granular explicit consent + standalone DPDP Rule 3 notice.",
                "Add 365-day retention purge job while keeping minimum access logs.",
            ],
            tradeoffs=[
                "Lowest engineering effort, but India patient data crosses borders and must be monitored against future DPDP Sec. 16(1) notifications.",
                "Central team access still carries Medium blast-radius risk unless RBAC is tightened.",
            ],
            satisfied_duties=["GDPR Art. 9(2)(a)", "GDPR Art. 44", "DPDP Sec. 6(1)", "DPDP Rule 3"],
            open_questions=["Monitor Central Government notifications under DPDP Sec. 16(1) / Rule 15."],
        ),
        SolutionDesign(
            tier=DesignTier.STRONGER_SECURITY,
            title="Option 2: Stronger Security (CMK + Tokenisation + Regional RBAC)",
            summary="Harden data protection so compromised storage or broad staff access cannot expose health records.",
            architecture_changes=[
                "Encrypt health payloads with Customer-Managed Keys (CMK) and virtual tokens (DPDP Rule 6 / GDPR Art. 32).",
                "Enforce regional RBAC so support engineers only access anonymised or region-scoped telemetry.",
                "Strip direct identifiers before sending prompts to external AI vendors.",
            ],
            tradeoffs=[
                "Moderate engineering effort (key management + tokenisation service).",
                "Eliminates R-MED-01 and R-MED-03 risk rules.",
            ],
            satisfied_duties=["GDPR Art. 32(1)", "GDPR Art. 5(1)(c)-(f)", "DPDP Sec. 8(5)", "DPDP Rule 6"],
            open_questions=["Verify external AI vendor DPA and zero-retention guarantees."],
        ),
        SolutionDesign(
            tier=DesignTier.REGIONAL,
            title="Option 3: Regional Architecture (EU + India Data Residency Split)",
            summary="Store and process EU patient records in the EU and India patient records in India.",
            architecture_changes=[
                "Deploy regional database shards (eu-central-1 for DE/EU, ap-south-1 for IN) routed by user country.",
                "Run regional AI inference endpoints or de-identify payloads prior to central analytics.",
                "Enforce regional RBAC, CMK encryption, and granular consent in both regions.",
            ],
            tradeoffs=[
                "Highest infrastructure complexity, but cleanly eliminates cross-border transfer tension.",
                "Resilient to future DPDP Sec. 16(1) country restrictions.",
            ],
            satisfied_duties=[
                "GDPR Art. 9, 32, 44, 46",
                "DPDP Sec. 4, 6, 8, 16",
                "DPDP Rules 3, 6, 8",
            ],
            open_questions=["Confirm backup & disaster-recovery replicas also stay within each region."],
        ),
    ]
