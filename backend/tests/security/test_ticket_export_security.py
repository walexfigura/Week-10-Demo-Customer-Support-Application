"""Independent security tests for the manager-only CSV ticket export (GET /api/tickets/export).

Covers authentication (401), role gating (403), organization isolation, status filtering,
restricted-field exclusion and CSV/formula injection defences. Combines the integration-branch
suite with the SEC-01 suite.
"""

import csv
import io
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.authorization import Permission, has_permission, permissions_for
from app.database import utc_now
from app.models import InternalNote, Ticket, TicketStatus, User, UserRole, UserSession
from app.seed import ORGANIZATION_A, ORGANIZATION_B
from tests.conftest import (
    ORG_A_AGENT,
    ORG_A_MANAGER,
    ORG_B_AGENT,
    ORG_B_MANAGER,
    login,
    organization_id,
    user_by_email,
)

EXPORT_PATH = "/api/tickets/export"
HEADER = ["id", "subject", "status", "created_at"]
ORG_A = "Alder Labs"
ORG_B = "Birch Outfitters"


def parse_csv(text: str) -> list[list[str]]:
    return list(csv.reader(io.StringIO(text, newline="")))


def export_rows(response) -> list[list[str]]:  # type: ignore[no-untyped-def]
    assert response.status_code == 200, response.text
    rows = parse_csv(response.text)
    assert rows[0] == HEADER
    return rows[1:]


def org_tickets(db: Session, org_name: str, status: TicketStatus | None = None) -> list[Ticket]:
    statement = select(Ticket).where(Ticket.organization_id == organization_id(db, org_name))
    if status is not None:
        statement = statement.where(Ticket.status == status)
    return list(db.scalars(statement.order_by(Ticket.created_at.desc(), Ticket.id.desc())).unique())


def assert_not_csv(response) -> None:  # type: ignore[no-untyped-def]
    assert "text/csv" not in response.headers.get("content-type", "")
    assert "attachment" not in response.headers.get("content-disposition", "")
    assert "id,subject,status,created_at" not in response.text


# --- AC-01: permission mapping -------------------------------------------------------------


def test_export_permission_value() -> None:
    assert Permission.EXPORT_TICKETS == "tickets:export"


def test_only_support_manager_has_export_permission() -> None:
    manager = User(role=UserRole.SUPPORT_MANAGER)
    agent = User(role=UserRole.SUPPORT_AGENT)
    unknown = User(role="unknown_role")  # type: ignore[arg-type]
    assert Permission.EXPORT_TICKETS in permissions_for(manager)
    assert Permission.EXPORT_TICKETS not in permissions_for(agent)
    assert permissions_for(unknown) == frozenset()


def test_existing_permissions_unchanged_for_both_roles() -> None:
    standard = {
        Permission.VIEW_TICKETS,
        Permission.CREATE_TICKETS,
        Permission.UPDATE_TICKETS,
        Permission.VIEW_NOTES,
        Permission.CREATE_NOTES,
        Permission.VIEW_ORGANIZATION_USERS,
    }
    assert permissions_for(User(role=UserRole.SUPPORT_AGENT)) == standard
    assert permissions_for(User(role=UserRole.SUPPORT_MANAGER)) == standard | {Permission.EXPORT_TICKETS}


# --- AC-04: authentication -----------------------------------------------------------------


@pytest.mark.parametrize("query", ["", "?status=open"])
def test_export_without_token_returns_401(client: TestClient, query: str) -> None:
    response = client.get(EXPORT_PATH + query)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert_not_csv(response)


@pytest.mark.parametrize(
    "authorization",
    ["Bearer not-a-real-token", "Bearer ", "Basic dXNlcjpwYXNz", "not-a-scheme"],
)
def test_export_with_forged_token_returns_401(client: TestClient, authorization: str) -> None:
    response = client.get(EXPORT_PATH, headers={"Authorization": authorization})
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert_not_csv(response)


def test_export_with_expired_session_returns_401(  # type: ignore[no-untyped-def]
    client: TestClient, seeded_app
) -> None:
    headers = login(client, ORG_A_MANAGER)
    with seeded_app.state.session_factory() as session:
        for user_session in session.scalars(select(UserSession)).all():
            user_session.expires_at = utc_now() - timedelta(minutes=1)
        session.commit()
    response = client.get(EXPORT_PATH, headers=headers)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert_not_csv(response)


def test_export_after_logout_returns_401(client: TestClient, org_a_manager: dict[str, str]) -> None:
    assert client.post("/api/auth/logout", headers=org_a_manager).status_code in {200, 204}
    response = client.get(EXPORT_PATH, headers=org_a_manager)
    assert response.status_code == 401
    assert_not_csv(response)


@pytest.mark.parametrize("param", ["token", "access_token", "authorization"])
def test_export_does_not_accept_token_in_query_string(client: TestClient, param: str) -> None:
    raw_token = login(client, ORG_A_MANAGER)["Authorization"].removeprefix("Bearer ")
    response = client.get(EXPORT_PATH, params={param: raw_token})
    assert response.status_code == 401
    assert_not_csv(response)


# --- AC-03: role gating --------------------------------------------------------------------


@pytest.mark.parametrize("email", [ORG_A_AGENT, ORG_B_AGENT])
@pytest.mark.parametrize("query", ["", "?status=open", "?status=resolved"])
def test_support_agent_gets_403_and_no_csv(client: TestClient, email: str, query: str) -> None:
    headers = login(client, email)
    response = client.get(EXPORT_PATH + query, headers=headers)
    assert response.status_code == 403
    assert "detail" in response.json()
    assert_not_csv(response)


def test_agent_403_leaks_no_ticket_data(client: TestClient, db: Session, org_a_agent: dict[str, str]) -> None:
    response = client.get(EXPORT_PATH, headers=org_a_agent)
    assert response.status_code == 403
    for ticket in org_tickets(db, ORG_A):
        assert ticket.subject not in response.text


def test_agent_existing_ticket_access_unchanged(client: TestClient, org_a_agent: dict[str, str]) -> None:
    assert client.get("/api/tickets", headers=org_a_agent).status_code == 200


# --- AC-02: response format ----------------------------------------------------------------


@pytest.mark.parametrize("status", [None, "open", "pending", "resolved"])
def test_manager_export_headers(
    client: TestClient, org_a_manager: dict[str, str], status: str | None
) -> None:
    params = {"status": status} if status else {}
    response = client.get(EXPORT_PATH, headers=org_a_manager, params=params)
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/csv")
    disposition = response.headers["content-disposition"]
    assert disposition.startswith("attachment")
    today = datetime.now(UTC).strftime("%Y%m%d")
    yesterday = (datetime.now(UTC) - timedelta(days=1)).strftime("%Y%m%d")
    label = status or "all"
    assert disposition in {
        f'attachment; filename="tickets-{label}-{today}.csv"',
        f'attachment; filename="tickets-{label}-{yesterday}.csv"',
    }
    assert "no-store" in response.headers.get("cache-control", "")


# --- AC-05 / AC-07: organization isolation --------------------------------------------------


@pytest.mark.parametrize(
    ("manager_email", "own_org", "other_org"),
    [(ORG_A_MANAGER, ORG_A, ORG_B), (ORG_B_MANAGER, ORG_B, ORG_A)],
)
def test_export_contains_only_own_organization_tickets(
    client: TestClient, db: Session, manager_email: str, own_org: str, other_org: str
) -> None:
    headers = login(client, manager_email)
    rows = export_rows(client.get(EXPORT_PATH, headers=headers))
    own = org_tickets(db, own_org)
    other = org_tickets(db, other_org)
    assert own and other  # both organizations have data present
    exported_ids = [int(row[0]) for row in rows]
    assert exported_ids == [t.id for t in own]
    assert not set(exported_ids) & {t.id for t in other}
    exported_subjects = {row[1] for row in rows}
    for ticket in other:
        assert ticket.subject not in exported_subjects


@pytest.mark.parametrize(
    "extra",
    [
        "organization_id",
        "org_id",
        "organization",
        "organizationId",
    ],
)
def test_organization_query_params_are_ignored(
    client: TestClient, db: Session, org_a_manager: dict[str, str], extra: str
) -> None:
    other_org = organization_id(db, ORG_B)
    response = client.get(EXPORT_PATH, headers=org_a_manager, params={extra: str(other_org)})
    if response.status_code == 422:
        return  # rejecting unknown params is also safe
    rows = export_rows(response)
    assert {int(row[0]) for row in rows} == {t.id for t in org_tickets(db, ORG_A)}


def test_spoofed_organization_header_is_ignored(
    client: TestClient, db: Session, org_a_manager: dict[str, str]
) -> None:
    other_org = str(organization_id(db, ORG_B))
    headers = {**org_a_manager, "X-Organization-Id": other_org, "X-Org-Id": other_org}
    rows = export_rows(client.get(EXPORT_PATH, headers=headers))
    assert {int(row[0]) for row in rows} == {t.id for t in org_tickets(db, ORG_A)}


def test_new_org_b_ticket_not_in_org_a_export(
    client: TestClient, db: Session, org_a_manager: dict[str, str]
) -> None:
    marker = "ORGB-SECRET-MARKER-7f3a"
    db.add(
        Ticket(
            organization_id=organization_id(db, ORG_B),
            subject=marker,
            description="b",
            customer_name="b",
            customer_email="b@example.com",
            status=TicketStatus.OPEN,
            created_at=utc_now() + timedelta(days=365),
        )
    )
    db.commit()
    response = client.get(EXPORT_PATH, headers=org_a_manager)
    assert response.status_code == 200
    assert marker not in response.text


# --- AC-06: status filter ------------------------------------------------------------------


@pytest.mark.parametrize("status", list(TicketStatus))
@pytest.mark.parametrize(("manager_email", "org"), [(ORG_A_MANAGER, ORG_A), (ORG_B_MANAGER, ORG_B)])
def test_status_filter_is_org_scoped(
    client: TestClient, db: Session, status: TicketStatus, manager_email: str, org: str
) -> None:
    headers = login(client, manager_email)
    rows = export_rows(client.get(EXPORT_PATH, headers=headers, params={"status": status.value}))
    expected = org_tickets(db, org, status)
    assert [int(row[0]) for row in rows] == [t.id for t in expected]
    assert all(row[2] == status.value for row in rows)


@pytest.mark.parametrize(
    "status",
    ["closed", "OPEN", "", "open' OR '1'='1", "open;DROP TABLE tickets", "=1+1", "open,pending"],
)
def test_invalid_status_returns_422(client: TestClient, org_a_manager: dict[str, str], status: str) -> None:
    response = client.get(EXPORT_PATH, headers=org_a_manager, params={"status": status})
    assert response.status_code == 422
    assert_not_csv(response)


def test_seed_status_counts_via_export(client: TestClient, org_a_manager: dict[str, str]) -> None:
    counts = {
        status: len(export_rows(client.get(EXPORT_PATH, headers=org_a_manager, params={"status": status})))
        for status in ("open", "pending", "resolved")
    }
    assert counts == {"open": 5, "pending": 3, "resolved": 4}
    assert len(export_rows(client.get(EXPORT_PATH, headers=org_a_manager))) == 12


# --- AC-08: structure ----------------------------------------------------------------------


def test_csv_structure_and_values_match_json_api(client: TestClient, org_a_manager: dict[str, str]) -> None:
    response = client.get(EXPORT_PATH, headers=org_a_manager)
    assert response.status_code == 200
    assert response.text.startswith("id,subject,status,created_at\r\n")
    rows = export_rows(response)
    assert all(len(row) == 4 for row in rows)
    listing = client.get("/api/tickets", headers=org_a_manager).json()
    items = listing["items"] if isinstance(listing, dict) else listing
    by_id = {item["id"]: item for item in items}
    for row in rows:
        item = by_id[int(row[0])]
        assert row[2] == item["status"]
        assert row[3] == item["created_at"]
        assert row[3].endswith("Z")


def test_empty_export_contains_only_header(
    client: TestClient, db: Session, org_a_manager: dict[str, str]
) -> None:
    for ticket in org_tickets(db, ORG_A):
        db.delete(ticket)
    db.commit()
    response = client.get(EXPORT_PATH, headers=org_a_manager)
    assert response.status_code == 200
    assert parse_csv(response.text) == [HEADER]
    # Org B data must not "fill in" an empty Org A export.
    assert org_tickets(db, ORG_B)


# --- AC-09: restricted fields ---------------------------------------------------------------


def test_export_excludes_restricted_fields(
    client: TestClient, db: Session, seeded_app, org_a_manager: dict[str, str]  # type: ignore[no-untyped-def]
) -> None:
    response = client.get(EXPORT_PATH, headers=org_a_manager)
    assert response.status_code == 200
    text = response.text
    tickets = org_tickets(db, ORG_A)
    subjects = " ".join(t.subject for t in tickets)

    def assert_absent(value: str | None) -> None:
        if value and value not in subjects:
            assert value not in text, f"restricted value leaked into export: {value!r}"

    for ticket in tickets:
        assert_absent(ticket.description)
        assert_absent(ticket.customer_email)
        assert_absent(ticket.customer_name)
        for note in db.scalars(select(InternalNote).where(InternalNote.ticket_id == ticket.id)):
            assert_absent(note.content)
    org_id = organization_id(db, ORG_A)
    for user in db.scalars(select(User).where(User.organization_id == org_id)):
        assert_absent(user.email)
        assert_absent(user.display_name)
        assert_absent(user.password_hash)
    for user_session in db.scalars(select(UserSession)):
        assert_absent(user_session.token_hash)
    assert org_a_manager["Authorization"].removeprefix("Bearer ") not in text
    assert "scrypt" not in text.lower()
    assert "test-secret" not in text
    for forbidden in ("description", "customer", "email", "assign", "note", "password", "token"):
        assert forbidden not in parse_csv(text)[0]


def test_export_excludes_injected_sensitive_values(
    client: TestClient, db: Session, org_a_manager: dict[str, str]
) -> None:
    ticket = Ticket(
        organization_id=organization_id(db, ORG_A),
        subject="Plain subject",
        description="DESC-SECRET-91c2",
        customer_name="CUSTNAME-SECRET-55aa",
        customer_email="cust-secret-4410@example.com",
        status=TicketStatus.OPEN,
        created_at=utc_now(),
    )
    db.add(ticket)
    db.flush()
    author = db.scalars(select(User).where(User.organization_id == ticket.organization_id)).first()
    assert author is not None
    db.add(InternalNote(ticket_id=ticket.id, author_id=author.id, content="NOTE-SECRET-ee01"))
    db.commit()
    text = client.get(EXPORT_PATH, headers=org_a_manager).text
    assert "Plain subject" in text
    secrets = ("DESC-SECRET-91c2", "CUSTNAME-SECRET-55aa", "cust-secret-4410@example.com", "NOTE-SECRET-ee01")
    for secret in secrets:
        assert secret not in text


# --- AC-10: CSV quoting and formula injection ------------------------------------------------


@pytest.mark.parametrize(
    "subject",
    [
        "=HYPERLINK(\"http://evil.example\",\"click\")",
        "+1+1",
        "-2+3",
        "@SUM(A1:A2)",
        "\tTabbed",
        "\rCarriage",
        "=cmd|' /C calc'!A0",
    ],
)
def test_formula_cells_are_neutralised(
    client: TestClient, db: Session, org_a_manager: dict[str, str], subject: str
) -> None:
    db.add(
        Ticket(
            organization_id=organization_id(db, ORG_A),
            subject=subject,
            description="d",
            customer_name="c",
            customer_email="c@example.com",
            status=TicketStatus.PENDING,
            created_at=utc_now() + timedelta(days=3650),
        )
    )
    db.commit()
    rows = export_rows(client.get(EXPORT_PATH, headers=org_a_manager))
    assert rows[0][1] == "'" + subject
    for row in rows:
        for cell in row:
            assert not cell.startswith(("=", "+", "-", "@", "\t", "\r")), row


@pytest.mark.parametrize(
    "subject",
    ['Comma, and "quotes"', "Line one\nLine two", 'Mixed, "q"\r\nnext', "Normal subject"],
)
def test_special_characters_round_trip(
    client: TestClient, db: Session, org_a_manager: dict[str, str], subject: str
) -> None:
    db.add(
        Ticket(
            organization_id=organization_id(db, ORG_A),
            subject=subject,
            description="d",
            customer_name="c",
            customer_email="c@example.com",
            status=TicketStatus.OPEN,
            created_at=utc_now() + timedelta(days=3650),
        )
    )
    db.commit()
    rows = export_rows(client.get(EXPORT_PATH, headers=org_a_manager))
    assert len(rows[0]) == 4
    assert rows[0][1] == subject
    assert len(rows) == 13


def test_injected_subject_cannot_forge_extra_rows(
    client: TestClient, db: Session, org_a_manager: dict[str, str]
) -> None:
    org_b_id = organization_id(db, ORG_B)
    forged = f'x"\r\n{org_b_id + 999},forged,open,2026-01-01T00:00:00Z'
    db.add(
        Ticket(
            organization_id=organization_id(db, ORG_A),
            subject=forged,
            description="d",
            customer_name="c",
            customer_email="c@example.com",
            status=TicketStatus.OPEN,
            created_at=utc_now() + timedelta(days=3650),
        )
    )
    db.commit()
    rows = export_rows(client.get(EXPORT_PATH, headers=org_a_manager))
    assert len(rows) == 13
    assert rows[0][1] == forged
    assert all(len(row) == 4 for row in rows)


# --- Routing / existing endpoints (AC-14) ---------------------------------------------------


def test_ticket_detail_cross_org_still_404(
    client: TestClient, db: Session, org_a_manager: dict[str, str]
) -> None:
    other = org_tickets(db, ORG_B)[0]
    assert client.get(f"/api/tickets/{other.id}", headers=org_a_manager).status_code == 404


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
def test_export_is_read_only(
    client: TestClient, db: Session, org_a_manager: dict[str, str], method: str
) -> None:
    before = len(org_tickets(db, ORG_A))
    response = client.request(method, EXPORT_PATH, headers=org_a_manager, json={})
    assert response.status_code in {404, 405, 422}
    db.expire_all()
    assert len(org_tickets(db, ORG_A)) == before


# --- SEC-01 suite ----------------------------------------------------------------------------


EXPORT_URL = "/api/tickets/export"
ORG_A_MARKER = "ZZ-SEC-ORG-A-ONLY-7f3a"
ORG_B_MARKER = "ZZ-SEC-ORG-B-ONLY-91cd"


def _rows(response) -> list[list[str]]:  # type: ignore[no-untyped-def]
    return list(csv.reader(io.StringIO(response.text)))


def _add_ticket(db: Session, org_id: int, subject: str, **overrides: object) -> Ticket:
    ticket = Ticket(
        organization_id=org_id,
        subject=subject,
        description=overrides.pop("description", "sec description"),  # type: ignore[arg-type]
        customer_name=overrides.pop("customer_name", "Sec Customer"),  # type: ignore[arg-type]
        customer_email=overrides.pop("customer_email", "sec.customer@example.test"),  # type: ignore[arg-type]
        status=overrides.pop("status", TicketStatus.OPEN),  # type: ignore[arg-type]
        **overrides,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


def _assert_no_csv(response) -> None:  # type: ignore[no-untyped-def]
    assert not response.headers.get("content-type", "").startswith("text/csv")
    assert "content-disposition" not in response.headers
    assert "id,subject,status,created_at" not in response.text


# --- Authentication (AC-04) -------------------------------------------------------------------


def test_missing_token_is_401_with_bearer_challenge(client: TestClient) -> None:
    response = client.get(EXPORT_URL)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    _assert_no_csv(response)


@pytest.mark.parametrize(
    "authorization",
    ["Bearer forged-token-value", "Bearer ", "Basic dXNlcjpwYXNz", "forged-token-value"],
)
def test_forged_or_malformed_token_is_401(client: TestClient, authorization: str) -> None:
    response = client.get(EXPORT_URL, headers={"Authorization": authorization})
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    _assert_no_csv(response)


def test_token_in_query_string_is_not_accepted(client: TestClient) -> None:
    token = login(client, ORG_A_MANAGER)["Authorization"].removeprefix("Bearer ")
    for name in ("token", "access_token", "authorization"):
        response = client.get(EXPORT_URL, params={name: token})
        assert response.status_code == 401
        _assert_no_csv(response)


def test_expired_session_is_401(client: TestClient, seeded_app) -> None:  # type: ignore[no-untyped-def]
    headers = login(client, ORG_A_MANAGER)
    assert client.get(EXPORT_URL, headers=headers).status_code == 200
    with seeded_app.state.session_factory() as session_db:
        for session in session_db.scalars(select(UserSession)).all():
            session.expires_at = utc_now() - timedelta(seconds=1)
        session_db.commit()
    response = client.get(EXPORT_URL, headers=headers)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    _assert_no_csv(response)


def test_logged_out_session_is_401(client: TestClient, org_a_manager: dict[str, str]) -> None:
    assert client.post("/api/auth/logout", headers=org_a_manager).status_code == 204
    response = client.get(EXPORT_URL, headers=org_a_manager)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


# --- Authorization (AC-01, AC-03) -------------------------------------------------------------


def test_agent_gets_403_without_csv(client: TestClient, org_a_agent: dict[str, str]) -> None:
    for params in ({}, {"status": "open"}):
        response = client.get(EXPORT_URL, headers=org_a_agent, params=params)
        assert response.status_code == 403
        assert "detail" in response.json()
        _assert_no_csv(response)


def test_agent_cannot_escalate_via_query_params(client: TestClient, org_a_agent: dict[str, str]) -> None:
    response = client.get(
        EXPORT_URL, headers=org_a_agent, params={"role": "support_manager", "permission": "tickets:export"}
    )
    assert response.status_code == 403
    _assert_no_csv(response)


def test_export_permission_is_manager_only(db: Session) -> None:
    assert Permission.EXPORT_TICKETS.value == "tickets:export"
    manager = user_by_email(db, ORG_A_MANAGER)
    agent = user_by_email(db, ORG_A_AGENT)
    assert manager.role == UserRole.SUPPORT_MANAGER
    assert agent.role == UserRole.SUPPORT_AGENT
    assert has_permission(manager, Permission.EXPORT_TICKETS)
    assert not has_permission(agent, Permission.EXPORT_TICKETS)


def test_unknown_role_has_no_export_permission() -> None:
    unknown = User(role="auditor")  # type: ignore[arg-type]
    assert permissions_for(unknown) == frozenset()
    assert not has_permission(unknown, Permission.EXPORT_TICKETS)


# --- Data isolation (AC-05) -------------------------------------------------------------------


def _ids(response) -> set[int]:  # type: ignore[no-untyped-def]
    return {int(row[0]) for row in _rows(response)[1:]}


def _org_ticket_ids(db: Session, org_id: int) -> set[int]:
    return set(db.scalars(select(Ticket.id).where(Ticket.organization_id == org_id)).all())


def test_export_is_isolated_in_both_directions(
    client: TestClient, db: Session, org_a_manager: dict[str, str], org_b_manager: dict[str, str]
) -> None:
    org_a = organization_id(db, ORGANIZATION_A.name)
    org_b = organization_id(db, ORGANIZATION_B.name)
    _add_ticket(db, org_a, ORG_A_MARKER)
    _add_ticket(db, org_b, ORG_B_MARKER)
    a_ids = _org_ticket_ids(db, org_a)
    b_ids = _org_ticket_ids(db, org_b)
    assert a_ids and b_ids and not (a_ids & b_ids)

    a_response = client.get(EXPORT_URL, headers=org_a_manager)
    b_response = client.get(EXPORT_URL, headers=org_b_manager)
    assert a_response.status_code == 200
    assert b_response.status_code == 200

    assert _ids(a_response) == a_ids
    assert ORG_A_MARKER in a_response.text
    assert ORG_B_MARKER not in a_response.text

    assert _ids(b_response) == b_ids
    assert ORG_B_MARKER in b_response.text
    assert ORG_A_MARKER not in b_response.text

    # No Org B subject leaks into Org A's export and vice versa.
    for subject in db.scalars(select(Ticket.subject).where(Ticket.organization_id == org_b)):
        assert subject not in a_response.text
    for subject in db.scalars(select(Ticket.subject).where(Ticket.organization_id == org_a)):
        assert subject not in b_response.text


@pytest.mark.parametrize("status_value", [None, "open", "pending", "resolved"])
def test_status_filter_stays_within_organization(
    client: TestClient, db: Session, org_a_manager: dict[str, str], status_value: str | None
) -> None:
    org_a = organization_id(db, ORGANIZATION_A.name)
    org_b = organization_id(db, ORGANIZATION_B.name)
    for status in TicketStatus:
        _add_ticket(db, org_b, f"{ORG_B_MARKER}-{status.value}", status=status)
    params = {"status": status_value} if status_value else {}
    response = client.get(EXPORT_URL, headers=org_a_manager, params=params)
    assert response.status_code == 200
    assert ORG_B_MARKER not in response.text
    query = select(Ticket.id).where(Ticket.organization_id == org_a)
    if status_value:
        query = query.where(Ticket.status == TicketStatus(status_value))
    assert _ids(response) == set(db.scalars(query).all())


@pytest.mark.parametrize(
    "params",
    [
        {"organization_id": "ORG_B"},
        {"org_id": "ORG_B"},
        {"organizationId": "ORG_B"},
        {"organization": "ORG_B"},
        {"organization_id": "ORG_B", "status": "open"},
        {"organization_id": ["ORG_A", "ORG_B"]},
    ],
)
def test_scope_params_do_not_change_scope(
    client: TestClient, db: Session, org_a_manager: dict[str, str], params: dict[str, object]
) -> None:
    org_a = organization_id(db, ORGANIZATION_A.name)
    org_b = organization_id(db, ORGANIZATION_B.name)
    _add_ticket(db, org_b, ORG_B_MARKER)
    resolved: dict[str, object] = {}
    for key, value in params.items():
        mapping = {"ORG_A": str(org_a), "ORG_B": str(org_b)}
        resolved[key] = [mapping[v] for v in value] if isinstance(value, list) else mapping.get(value, value)  # type: ignore[arg-type]
    baseline = client.get(
        EXPORT_URL, headers=org_a_manager, params={"status": "open"} if "status" in params else {}
    )
    response = client.get(EXPORT_URL, headers=org_a_manager, params=resolved)  # type: ignore[arg-type]
    assert response.status_code == 200
    assert response.text == baseline.text
    assert ORG_B_MARKER not in response.text
    assert _ids(response) <= _org_ticket_ids(db, org_a)


def test_org_b_ticket_id_lookup_still_404_for_org_a(
    client: TestClient, db: Session, org_a_manager: dict[str, str]
) -> None:
    org_b = organization_id(db, ORGANIZATION_B.name)
    ticket = _add_ticket(db, org_b, ORG_B_MARKER)
    assert client.get(f"/api/tickets/{ticket.id}", headers=org_a_manager).status_code == 404


# --- Sensitive data (AC-09) -------------------------------------------------------------------


def test_restricted_fields_absent_from_export(
    client: TestClient, db: Session, org_a_manager: dict[str, str]
) -> None:
    org_a = organization_id(db, ORGANIZATION_A.name)
    manager = user_by_email(db, ORG_A_MANAGER)
    agent = user_by_email(db, ORG_A_AGENT)
    ticket = _add_ticket(
        db,
        org_a,
        "Sensitive canary ticket",
        description="SECRET-DESCRIPTION-CANARY-1",
        customer_name="Canary Customername",
        customer_email="canary.customer@secret.test",
        assigned_user_id=agent.id,
    )
    db.add(InternalNote(ticket_id=ticket.id, author_id=manager.id, content="SECRET-NOTE-CANARY-2"))
    db.commit()

    response = client.get(EXPORT_URL, headers=org_a_manager)
    assert response.status_code == 200
    body = response.text
    rows = _rows(response)
    assert rows[0] == ["id", "subject", "status", "created_at"]
    assert all(len(row) == 4 for row in rows)

    restricted: set[str] = {
        "SECRET-DESCRIPTION-CANARY-1",
        "Canary Customername",
        "canary.customer@secret.test",
        "SECRET-NOTE-CANARY-2",
        "description",
        "customer_name",
        "customer_email",
        "password_hash",
        "token_hash",
        "assigned_user",
    }
    org_a_tickets = db.scalars(select(Ticket).where(Ticket.organization_id == org_a)).all()
    for t in org_a_tickets:
        restricted.update({t.description, t.customer_name, t.customer_email})
    notes = db.scalars(select(InternalNote.content).join(Ticket).where(Ticket.organization_id == org_a)).all()
    restricted.update(notes)
    for user in db.scalars(select(User)).all():
        restricted.update({user.email, user.display_name, user.password_hash})
    for token_hash in db.scalars(select(UserSession.token_hash)).all():
        restricted.add(token_hash)
    restricted.add(org_a_manager["Authorization"].removeprefix("Bearer "))

    # Guard against false positives from values that legitimately appear in exported subjects.
    subjects = {t.subject for t in org_a_tickets}
    for value in sorted(restricted):
        if any(value in subject for subject in subjects):
            continue
        assert value not in body, f"restricted value leaked into export: {value!r}"


# --- Formula injection and quoting (AC-10) ----------------------------------------------------


FORMULA_PAYLOADS = [
    '=HYPERLINK("http://evil.test","x")',
    "+1+cmd|' /C calc'!A0",
    "-2+3",
    "@SUM(A1:A2)",
    "\t=1+1",
    "\r=1+1",
    "=cmd|' /C notepad'!'A1'",
]


@pytest.mark.parametrize("payload", FORMULA_PAYLOADS)
def test_formula_payloads_are_neutralised(
    client: TestClient, db: Session, org_a_manager: dict[str, str], payload: str
) -> None:
    org_a = organization_id(db, ORGANIZATION_A.name)
    ticket = _add_ticket(db, org_a, payload)
    response = client.get(EXPORT_URL, headers=org_a_manager)
    assert response.status_code == 200
    rows = {row[0]: row for row in _rows(response)[1:]}
    row = rows[str(ticket.id)]
    assert row[1] == "'" + payload
    for row in _rows(response):
        for cell in row:
            assert not cell.startswith(("=", "+", "-", "@", "\t", "\r")), cell


def test_formula_payload_created_through_api_is_neutralised(
    client: TestClient, org_a_manager: dict[str, str]
) -> None:
    created = client.post(
        "/api/tickets",
        headers=org_a_manager,
        json={
            "subject": "=1+2",
            "description": "d",
            "customer_name": "C",
            "customer_email": "c@example.test",
        },
    )
    assert created.status_code == 201, created.text
    response = client.get(EXPORT_URL, headers=org_a_manager)
    rows = {row[0]: row for row in _rows(response)[1:]}
    assert rows[str(created.json()["id"])][1] == "'=1+2"


@pytest.mark.parametrize(
    "subject",
    [
        'Comma, "quotes" and\nnewline',
        'Trailing quote"',
        "a,b,c,d,e",
        'Injected row\r\n999,"fake",open,2020-01-01T00:00:00Z',
        "Ünïcödé — ✓",
    ],
)
def test_csv_quoting_round_trips(
    client: TestClient, db: Session, org_a_manager: dict[str, str], subject: str
) -> None:
    org_a = organization_id(db, ORGANIZATION_A.name)
    ticket = _add_ticket(db, org_a, subject)
    response = client.get(EXPORT_URL, headers=org_a_manager)
    rows = _rows(response)
    assert all(len(row) == 4 for row in rows)
    by_id = {row[0]: row for row in rows[1:]}
    assert by_id[str(ticket.id)][1] == subject
    assert "999" not in by_id
    assert len(rows) - 1 == len(_org_ticket_ids(db, org_a))


# --- Input validation and response headers ----------------------------------------------------


@pytest.mark.parametrize("bad_status", ["closed", "OPEN", "", "open' OR '1'='1", "1"])
def test_invalid_status_is_422(client: TestClient, org_a_manager: dict[str, str], bad_status: str) -> None:
    response = client.get(EXPORT_URL, headers=org_a_manager, params={"status": bad_status})
    assert response.status_code == 422
    _assert_no_csv(response)


def test_success_response_headers(client: TestClient, org_a_manager: dict[str, str]) -> None:
    response = client.get(EXPORT_URL, headers=org_a_manager, params={"status": "pending"})
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert response.headers["cache-control"] == "no-store"
    disposition = response.headers["content-disposition"]
    assert disposition.startswith('attachment; filename="tickets-pending-')
    assert disposition.endswith('.csv"')


# --- Existing endpoint permissions unchanged (AC-14) ------------------------------------------


@pytest.mark.parametrize("email", [ORG_A_MANAGER, ORG_A_AGENT])
def test_existing_endpoints_keep_permissions(client: TestClient, db: Session, email: str) -> None:
    headers = login(client, email)
    org_a = organization_id(db, ORGANIZATION_A.name)
    ticket_id = min(_org_ticket_ids(db, org_a))

    assert client.get("/api/tickets", headers=headers).status_code == 200
    assert client.get(f"/api/tickets/{ticket_id}", headers=headers).status_code == 200
    created = client.post(
        "/api/tickets",
        headers=headers,
        json={"subject": "s", "description": "d", "customer_name": "C", "customer_email": "c@example.test"},
    )
    assert created.status_code == 201
    assert (
        client.patch(f"/api/tickets/{ticket_id}", headers=headers, json={"status": "pending"}).status_code
        == 200
    )
    assert client.get(f"/api/tickets/{ticket_id}/notes", headers=headers).status_code == 200
    assert (
        client.post(f"/api/tickets/{ticket_id}/notes", headers=headers, json={"content": "n"}).status_code
        == 201
    )
    assert client.get("/api/users", headers=headers).status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 200


def test_existing_endpoints_still_require_auth(client: TestClient) -> None:
    for path in ("/api/tickets", "/api/tickets/1", "/api/tickets/1/notes", "/api/users", "/api/auth/me"):
        response = client.get(path)
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"


def test_detail_route_isolation_unchanged(client: TestClient, db: Session) -> None:
    # The export route sits before "/{ticket_id}"; the detail route must keep its 404 isolation.
    headers = login(client, ORG_B_MANAGER)
    org_a_ticket = min(_org_ticket_ids(db, organization_id(db, ORGANIZATION_A.name)))
    assert client.get(f"/api/tickets/{org_a_ticket}", headers=headers).status_code == 404
