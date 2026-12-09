"""Deterministic synthetic demonstration data.

All organizations, people, email addresses and ticket contents are fictional.
Email addresses use the reserved ``.example`` top-level domain. Running the seed
against an empty database always produces the same records and IDs.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.passwords import hash_password
from app.models import InternalNote, Organization, Ticket, TicketStatus, User, UserRole

DEMO_PASSWORD = "SupportDemo!2026"
SEED_BASE_TIME = datetime(2026, 9, 1, 9, 0, tzinfo=UTC)

OPEN, PENDING, RESOLVED = TicketStatus.OPEN, TicketStatus.PENDING, TicketStatus.RESOLVED


@dataclass(frozen=True)
class SeedUser:
    key: str
    email: str
    display_name: str
    role: UserRole


@dataclass(frozen=True)
class SeedNote:
    author: str
    content: str
    hours_after_creation: int


@dataclass(frozen=True)
class SeedTicket:
    subject: str
    description: str
    customer_name: str
    customer_email: str
    status: TicketStatus
    assignee: str | None
    created_days_offset: int
    notes: tuple[SeedNote, ...] = ()


@dataclass(frozen=True)
class SeedOrganization:
    name: str
    users: tuple[SeedUser, ...]
    tickets: tuple[SeedTicket, ...]


ORGANIZATION_A = SeedOrganization(
    name="Alder Labs",
    users=(
        SeedUser("manager", "maya.manager@alder.example", "Maya Chen", UserRole.SUPPORT_MANAGER),
        SeedUser("agent", "alex.agent@alder.example", "Alex Rivera", UserRole.SUPPORT_AGENT),
    ),
    tickets=(
        SeedTicket(
            "Unable to update account",
            "When I try to save changes on my account settings page I get a spinner that never "
            "finishes. I've tried two browsers.",
            "Jordan Pike",
            "jordan.pike@customer-a.example",
            OPEN,
            "agent",
            0,
            (
                SeedNote("agent", "Reproduced on staging with a large profile photo. Investigating.", 3),
                SeedNote("manager", "Please prioritise - customer is on an annual plan.", 5),
            ),
        ),
        SeedTicket(
            "Question about invoice",
            "Our latest invoice shows two seats more than we have active. Can you confirm the "
            "seat count for October?",
            "Priya Natarajan",
            "priya.n@customer-a.example",
            PENDING,
            "manager",
            2,
            (SeedNote("manager", "Asked finance to confirm seat count. Waiting on reply.", 6),),
        ),
        SeedTicket(
            "Password reset issue",
            "The password reset email link says it has expired immediately after I request it.",
            "Sam Okafor",
            "sam.okafor@customer-a.example",
            RESOLVED,
            "agent",
            4,
            (SeedNote("agent", "Customer's clock was set a day ahead. Resolved after correction.", 20),),
        ),
        SeedTicket(
            "Update billing information",
            "We changed our company card. Please tell me where to update the billing details.",
            "Lena Fischer",
            "lena.fischer@customer-a.example",
            RESOLVED,
            None,
            6,
        ),
        SeedTicket(
            "Subscription cancellation question",
            "If we cancel mid-cycle, do we keep access until the end of the billing period?",
            "Diego Marquez",
            "diego.m@customer-a.example",
            OPEN,
            None,
            9,
        ),
        SeedTicket(
            "Two-factor codes not arriving",
            "Authentication codes by SMS are not arriving for one of our team members.",
            "Hana Suzuki",
            "hana.suzuki@customer-a.example",
            PENDING,
            "agent",
            12,
            (SeedNote("agent", "Switched user to authenticator app as a workaround.", 4),),
        ),
        SeedTicket(
            "Usage report loads slowly",
            "The monthly usage report takes several minutes to load in the dashboard.",
            "Owen Brooks",
            "owen.brooks@customer-a.example",
            OPEN,
            "manager",
            15,
        ),
        SeedTicket(
            "Add a new team member",
            "How do I add a colleague to our workspace without giving them admin rights?",
            "Grace Liu",
            "grace.liu@customer-a.example",
            RESOLVED,
            "agent",
            18,
        ),
        SeedTicket(
            "Duplicate charge on card",
            "I see two identical charges for this month's subscription on my statement.",
            "Mateo Rossi",
            "mateo.rossi@customer-a.example",
            PENDING,
            "manager",
            21,
            (SeedNote("manager", "Confirmed one charge is a pending authorisation hold.", 2),),
        ),
        SeedTicket(
            "Change account owner",
            "Our account owner is leaving the company. Please transfer ownership to me.",
            "Aisha Bello",
            "aisha.bello@customer-a.example",
            OPEN,
            None,
            24,
        ),
        SeedTicket(
            "Integration webhook failing",
            "Webhook deliveries to our endpoint return a timeout error since yesterday.",
            "Felix Wagner",
            "felix.wagner@customer-a.example",
            RESOLVED,
            "agent",
            27,
        ),
        SeedTicket(
            "Data retention policy question",
            "How long are deleted projects kept before they are permanently removed?",
            "Nora Lindqvist",
            "nora.l@customer-a.example",
            OPEN,
            "agent",
            30,
        ),
    ),
)

ORGANIZATION_B = SeedOrganization(
    name="Birch Outfitters",
    users=(
        SeedUser("manager", "morgan.manager@birch.example", "Morgan Ellis", UserRole.SUPPORT_MANAGER),
        SeedUser("agent", "avery.agent@birch.example", "Avery Patel", UserRole.SUPPORT_AGENT),
    ),
    tickets=(
        SeedTicket(
            "Subscription question",
            "Is the gear-of-the-month subscription billed monthly or quarterly?",
            "Casey Morgan",
            "casey.morgan@customer-b.example",
            OPEN,
            "agent",
            1,
        ),
        SeedTicket(
            "Billing support request",
            "I was billed for express shipping but my order arrived with standard delivery.",
            "Riley Thompson",
            "riley.t@customer-b.example",
            PENDING,
            "manager",
            3,
            (SeedNote("manager", "Shipping carrier confirmed standard service. Refund requested.", 8),),
        ),
        SeedTicket(
            "Account access problem",
            "I can't sign in after changing my email address. It says the account doesn't exist.",
            "Jamie Novak",
            "jamie.novak@customer-b.example",
            OPEN,
            "agent",
            5,
            (SeedNote("agent", "Email change was not confirmed. Re-sent confirmation link.", 2),),
        ),
        SeedTicket(
            "Unable to update profile",
            "The profile page won't let me save my new shipping address.",
            "Taylor Kim",
            "taylor.kim@customer-b.example",
            RESOLVED,
            "agent",
            7,
        ),
        SeedTicket(
            "Payment confirmation question",
            "My bank shows the payment but I never received an order confirmation email.",
            "Quinn Adams",
            "quinn.adams@customer-b.example",
            PENDING,
            None,
            8,
        ),
        SeedTicket(
            "Return label not received",
            "I requested a return label for a tent five days ago and haven't received it.",
            "Morgan Lee",
            "morgan.lee@customer-b.example",
            OPEN,
            "manager",
            11,
        ),
        SeedTicket(
            "Wrong size delivered",
            "I ordered hiking boots in size 9 and received size 10.",
            "Elliot Grant",
            "elliot.grant@customer-b.example",
            RESOLVED,
            "agent",
            13,
            (SeedNote("agent", "Exchange shipped with prepaid return label.", 30),),
        ),
        SeedTicket(
            "Gift card balance missing",
            "My gift card balance shows zero but I haven't used it yet.",
            "Sasha Ivanova",
            "sasha.i@customer-b.example",
            PENDING,
            "agent",
            16,
        ),
        SeedTicket(
            "Loyalty points not applied",
            "Points from my last two orders are not showing in my rewards account.",
            "Robin Carter",
            "robin.carter@customer-b.example",
            OPEN,
            None,
            19,
        ),
        SeedTicket(
            "Cancel pre-order",
            "Please cancel my pre-order for the winter jacket before it ships.",
            "Devon Hughes",
            "devon.hughes@customer-b.example",
            RESOLVED,
            "manager",
            22,
        ),
        SeedTicket(
            "Damaged item on arrival",
            "The water bottle I received has a crack in the lid.",
            "Parker Nguyen",
            "parker.nguyen@customer-b.example",
            OPEN,
            "agent",
            25,
        ),
    ),
)

SEED_ORGANIZATIONS = (ORGANIZATION_A, ORGANIZATION_B)


def database_has_data(db: Session) -> bool:
    return (db.scalar(select(func.count()).select_from(Organization)) or 0) > 0


def seed_database(db: Session) -> None:
    """Insert demonstration data. The database must be empty."""
    if database_has_data(db):
        raise RuntimeError("Database already contains data. Use reset-db to recreate it.")

    password_hash = hash_password(DEMO_PASSWORD)
    for org_index, seed_org in enumerate(SEED_ORGANIZATIONS):
        organization = Organization(name=seed_org.name, created_at=SEED_BASE_TIME - timedelta(days=60))
        db.add(organization)
        db.flush()

        users: dict[str, User] = {}
        for seed_user in seed_org.users:
            user = User(
                organization_id=organization.id,
                email=seed_user.email,
                password_hash=password_hash,
                display_name=seed_user.display_name,
                role=seed_user.role,
                created_at=SEED_BASE_TIME - timedelta(days=45),
            )
            db.add(user)
            users[seed_user.key] = user
        db.flush()

        for seed_ticket in seed_org.tickets:
            created_at = SEED_BASE_TIME + timedelta(days=seed_ticket.created_days_offset, hours=org_index)
            last_activity = created_at
            ticket = Ticket(
                organization_id=organization.id,
                subject=seed_ticket.subject,
                description=seed_ticket.description,
                customer_name=seed_ticket.customer_name,
                customer_email=seed_ticket.customer_email,
                status=seed_ticket.status,
                assigned_user_id=users[seed_ticket.assignee].id if seed_ticket.assignee else None,
                created_at=created_at,
                updated_at=created_at,
            )
            db.add(ticket)
            db.flush()
            for seed_note in seed_ticket.notes:
                note_time = created_at + timedelta(hours=seed_note.hours_after_creation)
                last_activity = max(last_activity, note_time)
                db.add(
                    InternalNote(
                        ticket_id=ticket.id,
                        author_id=users[seed_note.author].id,
                        content=seed_note.content,
                        created_at=note_time,
                    )
                )
            if seed_ticket.status != TicketStatus.OPEN or seed_ticket.notes:
                ticket.updated_at = last_activity + timedelta(hours=1)
    db.commit()
