"""Tests for phased commencement and 'as of' date evaluation."""

from datetime import date

from lexforge.models.domain import TemporalStatus
from lexforge.verification.temporal import evaluate_temporal_status


def test_provision_not_yet_in_force_as_of_earlier_date() -> None:
    status, note = evaluate_temporal_status(
        effective_date=date(2027, 5, 15),
        declared_status=TemporalStatus.UPCOMING,
        as_of=date(2026, 12, 4),
    )
    assert status == TemporalStatus.UPCOMING
    assert "2027-05-15" in note


def test_provision_in_force_on_or_after_effective_date() -> None:
    status, _ = evaluate_temporal_status(
        effective_date=date(2025, 11, 14),
        declared_status=TemporalStatus.UPCOMING,
        as_of=date(2026, 12, 4),
    )
    assert status == TemporalStatus.IN_FORCE


def test_proposed_rule_stays_proposed() -> None:
    status, _ = evaluate_temporal_status(
        effective_date=None,
        declared_status=TemporalStatus.PROPOSED,
        as_of=date(2026, 12, 4),
    )
    assert status == TemporalStatus.PROPOSED


def test_unnotified_dpdp_provision_never_assumed_in_force() -> None:
    status, note = evaluate_temporal_status(
        effective_date=None,
        declared_status=TemporalStatus.UNKNOWN,
        as_of=date(2026, 12, 4),
    )
    assert status == TemporalStatus.UNKNOWN
    assert "do not treat as in force" in note.lower()
