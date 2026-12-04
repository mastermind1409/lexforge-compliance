"""Temporal commencement evaluator for phased laws (e.g., India DPDP Act & Rules)."""

from __future__ import annotations

from datetime import date
from typing import Optional

from lexforge.models.domain import DocumentSection, TemporalStatus


def evaluate_temporal_status(
    effective_date: Optional[date],
    declared_status: TemporalStatus,
    as_of: date,
) -> tuple[TemporalStatus, str]:
    """Evaluate what applies as of `as_of` date.

    - Proposed provisions remain PROPOSED regardless of date until enacted/notified.
    - If effective_date is known:
        * effective_date <= as_of -> IN_FORCE
        * effective_date > as_of  -> UPCOMING
    - If effective_date is None and declared_status is UPCOMING/UNKNOWN:
        * Never assume a provision is in force without an official commencement date.
    """
    if declared_status == TemporalStatus.PROPOSED:
        return (
            TemporalStatus.PROPOSED,
            "Proposed text only; not yet enacted or commenced.",
        )

    if effective_date is not None:
        if effective_date <= as_of:
            return (
                TemporalStatus.IN_FORCE,
                f"In force as of {as_of.isoformat()} (effective {effective_date.isoformat()}).",
            )
        return (
            TemporalStatus.UPCOMING,
            f"Not yet in force as of {as_of.isoformat()} (commences {effective_date.isoformat()}).",
        )

    if declared_status == TemporalStatus.UPCOMING:
        return (
            TemporalStatus.UPCOMING,
            "Enacted, but official commencement notification date is not yet published.",
        )

    return (
        TemporalStatus.UNKNOWN,
        "Commencement date unverified; do not treat as in force without official notification.",
    )


def evaluate_section_as_of(
    section: DocumentSection, as_of: date
) -> tuple[TemporalStatus, str]:
    return evaluate_temporal_status(section.effective_date, section.status, as_of)
