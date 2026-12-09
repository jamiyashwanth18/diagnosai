"""Unit tests for session lifecycle enforcement (app/auth.py): logout revocation,
inactivity expiry and rejection of a deactivated account's session (US-002).

A SQLite database built with `Base.metadata.create_all`, the same way the other auth
unit tests avoid the integration test database, since the rules under test do not depend
on the production schema's exact column types.
"""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.auth import (
    USER_ROLE,
    current_session,
    current_user,
    ensure_user,
    find_user,
    issue_token,
    session_expired,
)
from app.database import Base
from app.models import UserSession
from tests.helpers import strong_password


@pytest.fixture
def db() -> Iterator[Session]:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    with Session(engine, autoflush=False, expire_on_commit=False) as session:
        yield session
    engine.dispose()


def _email() -> str:
    return "dr.chen@clinic.org"


def _issue(db: Session) -> tuple[str, UserSession]:
    pw = strong_password()
    ensure_user(db, email=_email(), password=pw, role=USER_ROLE)
    user = find_user(db, _email())
    assert user is not None
    token = issue_token(user, db)
    user_session = db.scalars(select(UserSession)).first()
    assert user_session is not None
    return token, user_session


def _credentials(token: str) -> HTTPAuthorizationCredentials:
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


def test_ac004_logout_revokes_the_session(db: Session) -> None:
    token, user_session = _issue(db)

    user_session.revoked = True
    db.flush()

    with pytest.raises(HTTPException) as excinfo:
        current_session(_credentials(token), db)
    assert excinfo.value.status_code == 401


def test_ac004_logging_out_an_already_revoked_session_is_rejected(db: Session) -> None:
    token, user_session = _issue(db)
    user_session.revoked = True
    db.flush()

    # A second "logout" is just another protected call on a now-revoked session: it is
    # rejected, not treated as a fresh sign-out (TC-015).
    with pytest.raises(HTTPException) as excinfo:
        current_session(_credentials(token), db)
    assert excinfo.value.status_code == 401


def test_ac005_session_within_the_inactivity_window_is_accepted(db: Session) -> None:
    token, user_session = _issue(db)

    returned = current_session(_credentials(token), db)

    assert returned.jti == user_session.jti
    # Activity pushes the inactivity deadline back out.
    expires_at = returned.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    assert expires_at > datetime.now(UTC)


def test_ac005_session_past_the_inactivity_window_is_treated_as_expired(db: Session) -> None:
    token, user_session = _issue(db)
    user_session.expires_at = datetime.now(UTC).replace(tzinfo=None) - timedelta(minutes=1)
    db.flush()

    with pytest.raises(HTTPException) as excinfo:
        current_session(_credentials(token), db)
    assert excinfo.value.status_code == 401


def test_ac005_session_expired_helper_is_boundary_correct() -> None:
    now = datetime.now(UTC)
    user_session = UserSession(
        id="s1",
        jti="j1",
        user_id="u1",
        revoked=False,
        created_at=now,
        expires_at=now + timedelta(minutes=1),
    )

    assert session_expired(user_session, now=now) is False
    assert session_expired(user_session, now=now + timedelta(minutes=2)) is True


def test_ac006_deactivated_account_session_is_rejected(db: Session) -> None:
    token, user_session = _issue(db)
    returned = current_session(_credentials(token), db)

    user = find_user(db, _email())
    assert user is not None
    user.is_active = False
    db.flush()

    with pytest.raises(HTTPException) as excinfo:
        current_user(returned, db)
    assert excinfo.value.status_code == 401


def test_ac006_active_account_session_is_allowed(db: Session) -> None:
    token, user_session = _issue(db)
    returned = current_session(_credentials(token), db)

    user = current_user(returned, db)

    assert user.email == _email()
    assert user.is_active is True
