"""US-002: session expiry and sign-out (AC-004, AC-005, AC-006).

Logout revokes the server-side session record a token points to (app.auth.issue_token /
current_session), so a revoked or otherwise-invalid session is rejected on the next
protected call even though the JWT itself still looks well-formed.
"""

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import USER_ROLE, ensure_user
from app.models import User, UserSession
from tests.helpers import strong_password

CLINICIAN_CHEN = "dr.chen@clinic.com"
CLINICIAN_PATEL = "dr.patel@clinic.com"
CLINICIAN_ORTIZ = "dr.ortiz@clinic.com"


def _latest_session(db_session: Session, email: str) -> UserSession:
    user = db_session.scalars(select(User).where(User.email == email)).one()
    user_session = db_session.scalars(
        select(UserSession)
        .where(UserSession.user_id == user.id)
        .order_by(UserSession.created_at.desc())
    ).first()
    assert user_session is not None, f"no session was recorded for {email}"
    return user_session


def test_tc013_logout_revokes_session_and_blocks_further_access(
    client: TestClient, db_session: Session
) -> None:
    pw = strong_password()
    ensure_user(db_session, email=CLINICIAN_CHEN, password=pw, role=USER_ROLE)

    login_response = client.post("/auth/login", json={"email": CLINICIAN_CHEN, "password": pw})
    assert login_response.status_code == 200, login_response.text
    tok = login_response.json()["token"]
    client.headers["Authorization"] = f"Bearer {tok}"

    before_logout_response = client.get("/worklist")
    assert before_logout_response.status_code == 200, before_logout_response.text

    logout_response = client.post("/auth/logout")
    assert logout_response.status_code == 200, logout_response.text

    after_logout_response = client.get("/worklist")
    assert after_logout_response.status_code == 401, (
        "the worklist must be unreachable with the same token once it has been signed out"
    )


def test_tc015_logging_out_an_already_revoked_session_fails(
    client: TestClient, db_session: Session
) -> None:
    pw = strong_password()
    ensure_user(db_session, email=CLINICIAN_CHEN, password=pw, role=USER_ROLE)

    login_response = client.post("/auth/login", json={"email": CLINICIAN_CHEN, "password": pw})
    assert login_response.status_code == 200, login_response.text
    tok = login_response.json()["token"]
    client.headers["Authorization"] = f"Bearer {tok}"

    first_logout_response = client.post("/auth/logout")
    assert first_logout_response.status_code == 200, first_logout_response.text

    second_logout_response = client.post("/auth/logout")

    assert second_logout_response.status_code == 401, (
        "signing out with an already-revoked token must not be treated as a fresh sign-out"
    )


def test_tc016_session_is_treated_as_expired_after_configured_inactivity(
    client: TestClient, db_session: Session
) -> None:
    pw = strong_password()
    ensure_user(db_session, email=CLINICIAN_PATEL, password=pw, role=USER_ROLE)

    login_response = client.post("/auth/login", json={"email": CLINICIAN_PATEL, "password": pw})
    assert login_response.status_code == 200, login_response.text
    tok = login_response.json()["token"]
    client.headers["Authorization"] = f"Bearer {tok}"

    # The suite does not sleep 16 real minutes: it backdates the session's recorded expiry
    # past "now" to stand in for the configured 15-minute inactivity lifetime having
    # elapsed with no other calls in between.
    user_session = _latest_session(db_session, CLINICIAN_PATEL)
    user_session.expires_at = datetime.now(UTC) - timedelta(minutes=1)
    db_session.flush()
    db_session.commit()

    response = client.get("/worklist")

    assert response.status_code == 401, (
        "a session unused beyond the configured inactivity lifetime must be treated as expired"
    )


def test_tc018_deactivated_accounts_existing_session_is_rejected(
    client: TestClient, db_session: Session
) -> None:
    pw = strong_password()
    ensure_user(db_session, email=CLINICIAN_ORTIZ, password=pw, role=USER_ROLE)

    login_response = client.post("/auth/login", json={"email": CLINICIAN_ORTIZ, "password": pw})
    assert login_response.status_code == 200, login_response.text
    tok = login_response.json()["token"]
    client.headers["Authorization"] = f"Bearer {tok}"

    # Flip the account's active flag directly in the test database, standing in for an
    # administrator deactivating the clinician while their session is still open.
    user = db_session.scalars(select(User).where(User.email == CLINICIAN_ORTIZ)).one()
    user.is_active = False
    db_session.flush()
    db_session.commit()

    response = client.get("/worklist")

    assert response.status_code == 401, (
        "a session for a deactivated account must be rejected on its next protected call"
    )
