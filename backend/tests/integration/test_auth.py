"""Sign-in, proved on the test database. Part of the scaffold's test kit.

The `auth_client` fixture (tests/conftest.py) signs in the same way, so a failure here
explains a failure in every test that uses it.
"""

import secrets
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import USER_ROLE, ensure_user
from app.models import User
from app.seed import seed

# US-001: clinician web login (AC-001, AC-002, AC-003).
PATIENT_5001 = "PT-5001"
CLINICIAN_EMAIL = "dr.chen@clinic.org"

# Tier severity for checking the worklist is sorted most-urgent first.
_TIER_RANK = {"High": 0, "Medium": 1, "Low": 2}


def test_a_signed_in_user_reads_their_profile(auth_client: TestClient) -> None:
    response = auth_client.get("/auth/me")

    assert response.status_code == 200
    assert response.json()["role"] == USER_ROLE


def test_without_a_token_the_profile_is_refused(client: TestClient) -> None:
    assert client.get("/auth/me").status_code == 401


def _email() -> str:
    """A new address per test: the database may already hold users the app seeded."""
    return f"kit-{uuid4().hex[:12]}@example.com"


def test_a_wrong_password_is_refused(client: TestClient, db_session: Session) -> None:
    email = _email()
    ensure_user(db_session, email=email, password=secrets.token_urlsafe(), role=USER_ROLE)

    response = client.post(
        "/auth/login", json={"email": email, "password": secrets.token_urlsafe()}
    )

    assert response.status_code == 401


def test_the_seed_makes_its_users_once(db_session: Session) -> None:
    settings = {
        "BOOTSTRAP_ADMIN_EMAIL": _email(),
        "BOOTSTRAP_ADMIN_PASSWORD": secrets.token_urlsafe(),
        "SMOKE_TEST_EMAIL": _email(),
        "SMOKE_TEST_PASSWORD": secrets.token_urlsafe(),
    }

    assert seed(db_session, settings) == 2
    assert seed(db_session, settings) == 0


def test_tc006_successful_login_returns_session_and_reaches_worklist(
    client: TestClient, db_session: Session
) -> None:
    pw = "MedSecure#88"
    ensure_user(db_session, email=CLINICIAN_EMAIL, password=pw, role=USER_ROLE)

    login_response = client.post("/auth/login", json={"email": CLINICIAN_EMAIL, "password": pw})

    assert login_response.status_code == 200, login_response.text
    login_body = login_response.json()
    assert login_body.get("token")
    tok = login_body["token"]
    client.headers["Authorization"] = f"Bearer {tok}"

    score_response = client.post(f"/patients/{PATIENT_5001}/score")
    assert score_response.status_code == 200, score_response.text

    worklist_response = client.get("/worklist")

    assert worklist_response.status_code == 200, worklist_response.text
    rows = worklist_response.json()["rows"]
    assert rows, "the worklist should return at least one entry"
    assert rows[0]["tier"] == "High"
    ranks = [_TIER_RANK[row["tier"]] for row in rows]
    assert ranks == sorted(ranks), "rows must be risk-sorted, most urgent first"
    assert any(row["patientId"] == PATIENT_5001 for row in rows)


def test_tc008_login_with_wrong_password_is_rejected_with_a_generic_error(
    client: TestClient, db_session: Session
) -> None:
    pw = "MedSecure#88"
    ensure_user(db_session, email=CLINICIAN_EMAIL, password=pw, role=USER_ROLE)

    wrong_pw = "WrongPass#1"
    response = client.post("/auth/login", json={"email": CLINICIAN_EMAIL, "password": wrong_pw})

    assert response.status_code == 401
    body = response.json()
    assert "token" not in body


def test_tc009_login_with_unregistered_email_gives_the_same_generic_error(
    client: TestClient, db_session: Session
) -> None:
    pw = "MedSecure#88"
    ensure_user(db_session, email=CLINICIAN_EMAIL, password=pw, role=USER_ROLE)

    wrong_pw = "WrongPass#1"
    known_wrong_response = client.post(
        "/auth/login", json={"email": CLINICIAN_EMAIL, "password": wrong_pw}
    )

    unknown_pw = "AnyPass#1"
    unknown_response = client.post(
        "/auth/login",
        json={"email": "unknown.clinician@clinic.org", "password": unknown_pw},
    )

    assert known_wrong_response.status_code == 401
    assert unknown_response.status_code == known_wrong_response.status_code
    assert unknown_response.json() == known_wrong_response.json(), (
        "the error for an unregistered email must be identical to the error for a "
        "wrong password, revealing nothing about account existence"
    )
    assert "token" not in unknown_response.json()


def test_tc011_stored_password_cannot_itself_be_used_to_sign_in(
    client: TestClient, db_session: Session
) -> None:
    pw = "MedSecure#88"
    ensure_user(db_session, email=CLINICIAN_EMAIL, password=pw, role=USER_ROLE)

    stored_user = db_session.execute(select(User).where(User.email == CLINICIAN_EMAIL)).scalar_one()
    stored_value = stored_user.password_hash
    assert stored_value != pw, "the stored value must not be the plain-text password"

    correct_response = client.post("/auth/login", json={"email": CLINICIAN_EMAIL, "password": pw})
    assert correct_response.status_code == 200, correct_response.text
    assert correct_response.json().get("token")

    stolen_response = client.post(
        "/auth/login", json={"email": CLINICIAN_EMAIL, "password": stored_value}
    )

    assert stolen_response.status_code == 401
    assert "token" not in stolen_response.json()
