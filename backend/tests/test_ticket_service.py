"""Tests for the reusable ticket retrieval service, independent of the HTTP layer."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.orm import Session

from app.errors import NotFoundError
from app.models import Organization, Ticket, TicketStatus
from app.services.ticket_service import get_organization_ticket, get_organization_tickets
from tests.conftest import organization_id

BASE = datetime(2026, 1, 1, tzinfo=UTC)


def _make_ticket(org: Organization, subject: str, status: TicketStatus, days: int) -> Ticket:
    return Ticket(
        organization_id=org.id,
        subject=subject,
        description="Synthetic description",
        customer_name="Test Customer",
        customer_email="customer@test.example",
        status=status,
        created_at=BASE + timedelta(days=days),
        updated_at=BASE + timedelta(days=days),
    )


@pytest.fixture
def two_orgs(empty_db: Session) -> tuple[Organization, Organization]:
    first = Organization(name="First Org")
    second = Organization(name="Second Org")
    empty_db.add_all([first, second])
    empty_db.flush()
    empty_db.add_all(
        [
            _make_ticket(first, "first-open-old", TicketStatus.OPEN, 1),
            _make_ticket(first, "first-open-new", TicketStatus.OPEN, 5),
            _make_ticket(first, "first-pending", TicketStatus.PENDING, 2),
            _make_ticket(first, "first-resolved", TicketStatus.RESOLVED, 3),
            _make_ticket(second, "second-open", TicketStatus.OPEN, 4),
            _make_ticket(second, "second-pending", TicketStatus.PENDING, 6),
            _make_ticket(second, "second-resolved", TicketStatus.RESOLVED, 7),
        ]
    )
    empty_db.commit()
    return first, second


def _subjects(tickets: list[Ticket]) -> list[str]:
    return [ticket.subject for ticket in tickets]


def test_without_status_returns_all_organization_tickets_newest_first(
    empty_db: Session, two_orgs: tuple[Organization, Organization]
) -> None:
    first, _ = two_orgs
    tickets = get_organization_tickets(empty_db, organization_id=first.id)
    assert _subjects(tickets) == ["first-open-new", "first-resolved", "first-pending", "first-open-old"]


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (TicketStatus.OPEN, ["first-open-new", "first-open-old"]),
        (TicketStatus.PENDING, ["first-pending"]),
        (TicketStatus.RESOLVED, ["first-resolved"]),
    ],
)
def test_status_filter_returns_only_matching_tickets(
    empty_db: Session,
    two_orgs: tuple[Organization, Organization],
    status: TicketStatus,
    expected: list[str],
) -> None:
    first, _ = two_orgs
    tickets = get_organization_tickets(empty_db, organization_id=first.id, status=status)
    assert _subjects(tickets) == expected
    assert all(ticket.status == status for ticket in tickets)


@pytest.mark.parametrize("status", [None, *TicketStatus])
def test_never_returns_other_organizations_tickets(
    empty_db: Session, two_orgs: tuple[Organization, Organization], status: TicketStatus | None
) -> None:
    first, second = two_orgs
    for org in (first, second):
        tickets = get_organization_tickets(empty_db, organization_id=org.id, status=status)
        assert tickets, "each organization has at least one ticket per status"
        assert {ticket.organization_id for ticket in tickets} == {org.id}


def test_unknown_organization_returns_no_tickets(
    empty_db: Session, two_orgs: tuple[Organization, Organization]
) -> None:
    assert get_organization_tickets(empty_db, organization_id=9999) == []


def test_status_with_no_matches_returns_empty_list(empty_db: Session) -> None:
    org = Organization(name="Only Open Org")
    empty_db.add(org)
    empty_db.flush()
    empty_db.add(_make_ticket(org, "only-open", TicketStatus.OPEN, 1))
    empty_db.commit()
    assert get_organization_tickets(empty_db, organization_id=org.id, status=TicketStatus.RESOLVED) == []


def test_get_organization_ticket_hides_other_organizations_tickets(
    empty_db: Session, two_orgs: tuple[Organization, Organization]
) -> None:
    first, second = two_orgs
    second_ticket = get_organization_tickets(empty_db, organization_id=second.id)[0]

    assert get_organization_ticket(empty_db, organization_id=second.id, ticket_id=second_ticket.id)
    with pytest.raises(NotFoundError):
        get_organization_ticket(empty_db, organization_id=first.id, ticket_id=second_ticket.id)


def test_seeded_data_has_every_status_for_each_organization(db: Session) -> None:
    for name in ("Alder Labs", "Birch Outfitters"):
        org_id = organization_id(db, name)
        all_tickets = get_organization_tickets(db, organization_id=org_id)
        assert len(all_tickets) >= 10
        counts = {
            status: len(get_organization_tickets(db, organization_id=org_id, status=status))
            for status in TicketStatus
        }
        assert all(count > 0 for count in counts.values())
        assert sum(counts.values()) == len(all_tickets)
