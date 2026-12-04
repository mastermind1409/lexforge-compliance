"""Core Pydantic domain models for LexForge."""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator


class Role(str, Enum):
    ADMIN = "admin"
    LEGAL_REVIEWER = "legal_reviewer"
    DEVELOPER = "developer"
    VIEWER = "viewer"


class TemporalStatus(str, Enum):
    IN_FORCE = "in_force"
    UPCOMING = "upcoming"
    PROPOSED = "proposed"
    UNKNOWN = "unknown"


class ConfidenceLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class HumanReviewStatus(str, Enum):
    UNREVIEWED = "unreviewed"
    APPROVED = "approved"
    NEEDS_LAWYER = "needs_lawyer"
    REJECTED = "rejected"


class ConflictClassification(str, Enum):
    NO_CONFLICT = "No Conflict"
    OVERLAP = "Overlap"
    TENSION = "Tension"
    POSSIBLE_DIRECT_CONFLICT = "Possible Direct Conflict"
    INSUFFICIENT_EVIDENCE = "Insufficient Evidence"


class RiskLevel(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class DesignTier(str, Enum):
    MINIMUM_CHANGE = "minimum_change"
    STRONGER_SECURITY = "stronger_security"
    REGIONAL = "regional"


class LegalDocument(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    jurisdiction: str
    title: str
    version: str
    official_url: str
    sha256: str
    raw_text: str
    ingested_at: datetime = Field(default_factory=datetime.utcnow)


class DocumentSection(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    document_id: str
    jurisdiction: str
    section_ref: str
    title: str = ""
    text: str
    effective_date: Optional[date] = None
    status: TemporalStatus = TemporalStatus.UNKNOWN
    commencement_source_url: str = ""
    commencement_note: str = ""


class ProductProfile(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    description: str
    jurisdictions: list[str]
    data_categories: list[str]
    uses_ai: bool = True
    storage_topology: str = "single_cloud"  # single_cloud | regional_split | eu_only
    access_model: str = "central_team"  # central_team | regional_rbac | zero_trust
    encryption: str = "standard_tls_at_rest"  # standard_tls_at_rest | customer_managed_keys | e2ee
    retention_days: int = 365
    vendors: list[str] = Field(default_factory=list)
    consent_mechanism: str = "bundled_terms"  # bundled_terms | granular_explicit | double_opt_in
    as_of_date: date = Field(default_factory=date.today)


class ProofCard(BaseModel):
    """Every finding is backed by a ProofCard. No source, no card."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    claim: str
    jurisdiction: str
    section_ref: str
    exact_quote: str
    official_url: str
    document_id: str
    document_version: str
    applies_to_product: Optional[bool] = None
    applicability_reason: str
    effective_date: Optional[date] = None
    temporal_status: TemporalStatus = TemporalStatus.UNKNOWN
    confidence: ConfidenceLevel = ConfidenceLevel.MEDIUM
    confidence_reason: str
    developer_task: str

    # Code-enforced quote verification (never trusted to AI self-check)
    quote_verified: bool = False
    verification_attempts: int = 0
    verification_notes: str = ""

    # Separate human legal interpretation review
    interpretation_review_status: HumanReviewStatus = HumanReviewStatus.UNREVIEWED
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None

    @field_validator("claim", "exact_quote", "official_url", "document_version")
    @classmethod
    def must_not_be_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("ProofCard requires non-empty claim, exact_quote, official_url, and document_version.")
        return v


class Duty(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    jurisdiction: str
    title: str
    obligation_summary: str
    proof_card_id: str


class ConflictFinding(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    duty_a_id: str
    duty_b_id: str
    duty_a_label: str
    duty_b_label: str
    classification: ConflictClassification
    can_both_be_obeyed: Optional[bool] = None
    satisfying_design: str
    fact_flip_conditions: list[str] = Field(default_factory=list)
    plain_english_summary: str
    proof_card_ids: list[str] = Field(default_factory=list)


class RiskRuleHit(BaseModel):
    rule_id: str
    title: str
    level: RiskLevel
    reason: str


class RiskAssessment(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    overall_level: RiskLevel
    triggered_rules: list[RiskRuleHit] = Field(default_factory=list)
    missing_evidence_items: list[str] = Field(default_factory=list)
    disclaimer: str = (
        "Risk rating reflects documented rules and available evidence only. "
        "LexForge does not certify legal compliance."
    )


class SolutionDesign(BaseModel):
    tier: DesignTier
    title: str
    summary: str
    architecture_changes: list[str]
    tradeoffs: list[str]
    satisfied_duties: list[str]
    open_questions: list[str]


class DeveloperTicket(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    title: str
    description: str
    acceptance_tests: list[str]
    linked_proof_card_ids: list[str] = Field(default_factory=list)
    priority: str = "P1"


class SimulationResult(BaseModel):
    baseline_risk: RiskLevel
    new_risk: RiskLevel
    improved: list[str] = Field(default_factory=list)
    worsened: list[str] = Field(default_factory=list)
    still_open: list[str] = Field(default_factory=list)
