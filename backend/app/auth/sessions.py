"""Server-side session management with opaque bearer tokens.

The client receives a random token. The database stores only an HMAC-SHA256 of
that token keyed with SESSION_SECRET, so a leaked database cannot be replayed
as valid tokens and sessions can be revoked on sign-out.
"""

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.auth.passwords import DUMMY_PASSWORD_HASH, verify_password
from app.configuration import Settings
from app.database import utc_now
from app.errors import AuthenticationError
from app.models import User, UserSession


@dataclass(frozen=True)
class IssuedSession:
    token: str
    expires_at: datetime
    user: User


def hash_token(token: str, secret: str) -> str:
    return hmac.new(secret.encode("utf-8"), token.encode("utf-8"), hashlib.sha256).hexdigest()


def authenticate_user(db: Session, email: str, password: str) -> User:
    normalized_email = email.strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if user is None:
        verify_password(password, DUMMY_PASSWORD_HASH)
        raise AuthenticationError("Invalid email or password.")
    if not verify_password(password, user.password_hash):
        raise AuthenticationError("Invalid email or password.")
    return user


def create_session(db: Session, user: User, settings: Settings) -> IssuedSession:
    token = secrets.token_urlsafe(32)
    now = utc_now()
    expires_at = now + timedelta(minutes=settings.session_ttl_minutes)
    db.execute(delete(UserSession).where(UserSession.expires_at <= now))
    db.add(
        UserSession(
            user_id=user.id,
            token_hash=hash_token(token, settings.session_secret),
            created_at=now,
            expires_at=expires_at,
        )
    )
    db.commit()
    return IssuedSession(token=token, expires_at=expires_at, user=user)


def resolve_session(db: Session, token: str, settings: Settings) -> UserSession:
    session = db.scalar(
        select(UserSession).where(UserSession.token_hash == hash_token(token, settings.session_secret))
    )
    if session is None or session.expires_at <= utc_now():
        raise AuthenticationError("Your session is invalid or has expired.")
    return session


def revoke_session(db: Session, session: UserSession) -> None:
    db.delete(session)
    db.commit()
