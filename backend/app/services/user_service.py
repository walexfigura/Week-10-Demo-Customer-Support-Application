from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User


def get_organization_users(db: Session, *, organization_id: int) -> list[User]:
    statement = (
        select(User).where(User.organization_id == organization_id).order_by(User.display_name, User.id)
    )
    return list(db.scalars(statement))


def get_organization_user(db: Session, *, organization_id: int, user_id: int) -> User | None:
    return db.scalar(select(User).where(User.id == user_id, User.organization_id == organization_id))
