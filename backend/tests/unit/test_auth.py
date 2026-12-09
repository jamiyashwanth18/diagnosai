"""Unit tests for sign-in (app/auth.py): hashing, generic failure, token issuance.

A SQLite database built with `Base.metadata.create_all`, the same way the other unit
tests avoid the integration test database, since the rules under test (hashing,
verification, the shape of the login error) do not depend on the production schema's
exact column types.
"""

from collections.abc import Iterator

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.auth import (
    USER_ROLE,
    ensure_user,
    find_user,
    login,
    verify_password,
)
from app.database import Base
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


def test_ac003_password_is_stored_as_a_hash_never_as_readable_text(db: Session) -> None:
    pw = strong_password()
    ensure_user(db, email=_email(), password=pw, role=USER_ROLE)

    user = find_user(db, _email())

    assert user is not None
    assert user.password_hash != pw
    assert verify_password(pw, user.password_hash)


def test_ac003_the_stored_hash_itself_does_not_work_as_the_password(db: Session) -> None:
    pw = strong_password()
    ensure_user(db, email=_email(), password=pw, role=USER_ROLE)
    user = find_user(db, _email())
    assert user is not None

    # The hash cannot itself be used to sign in: it is not the plain-text password.
    assert not verify_password(user.password_hash, user.password_hash)


def test_ac002_wrong_password_and_unknown_email_raise_the_same_generic_error(
    db: Session,
) -> None:
    pw = strong_password()
    ensure_user(db, email=_email(), password=pw, role=USER_ROLE)

    from app.auth import LoginRequest

    with pytest.raises(HTTPException) as wrong_password_error:
        login(LoginRequest(email=_email(), password=strong_password()), db)

    with pytest.raises(HTTPException) as unknown_email_error:
        login(LoginRequest(email="unknown.clinician@clinic.org", password=strong_password()), db)

    assert wrong_password_error.value.status_code == 401
    assert unknown_email_error.value.status_code == 401
    assert wrong_password_error.value.detail == unknown_email_error.value.detail


def test_ac001_correct_credentials_issue_an_opaque_session_token(db: Session) -> None:
    pw = strong_password()
    ensure_user(db, email=_email(), password=pw, role=USER_ROLE)

    from app.auth import LoginRequest

    response = login(LoginRequest(email=_email(), password=pw), db)

    assert isinstance(response.token, str)
    assert response.token
