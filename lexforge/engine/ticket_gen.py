"""Converts verified ProofCards and Duties into actionable developer tickets."""

from __future__ import annotations

from lexforge.models.domain import DeveloperTicket, ProofCard, TemporalStatus


def generate_developer_tickets(cards: list[ProofCard]) -> list[DeveloperTicket]:
    """Create engineering tickets with concrete acceptance tests from verified ProofCards."""
    tickets: list[DeveloperTicket] = []
    for idx, card in enumerate(cards, start=1):
        if not card.quote_verified:
            continue
        if card.applies_to_product is False:
            continue

        priority = "P0" if card.temporal_status == TemporalStatus.IN_FORCE else "P1"
        acceptance_tests = [
            f"Verify implementation satisfies {card.jurisdiction} {card.section_ref} ({card.temporal_status.value}).",
            f"Confirm automated/integration test covers: {card.developer_task}",
            "Confirm audit log records the corresponding control event.",
        ]
        tickets.append(
            DeveloperTicket(
                id=f"LEX-{idx:03d}",
                title=f"[{card.jurisdiction} {card.section_ref}] {card.developer_task}",
                description=(
                    f"**Claim**: {card.claim}\n\n"
                    f"**Why it applies**: {card.applicability_reason}\n\n"
                    f"**Source**: {card.official_url} ({card.document_version})"
                ),
                acceptance_tests=acceptance_tests,
                linked_proof_card_ids=[card.id],
                priority=priority,
            )
        )
    return tickets
