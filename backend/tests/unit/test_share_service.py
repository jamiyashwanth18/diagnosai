"""Unit tests for the share-link logic (app/services.py, US-012).

A SQLite database built with `Base.metadata.create_all`, like test_visit_prep_service.py:
these tests prove the authorization and readiness rules (AC-030) and the token
resolution rule (AC-031), not the production schema's exact column types.
"""

from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import Base
from app.models import InviteLink, Patient, Persona
from app.services import create_share_link, record_intake_submission, resolve_share_token


@pytest.fixture
def db() -> Iterator[Session]:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    with Session(engine, autoflush=False, expire_on_commit=False) as session:
        yield session
    engine.dispose()


def _add_patient(db: Session, patient_id: str) -> Patient:
    patient = Patient(id=patient_id, history_status="sufficient", created_at=datetime.now(UTC))
    db.add(patient)
    db.flush()
    return patient


def _bind_invite_token(db: Session, token: str, persona_id: str, patient_id: str) -> None:
    db.add(InviteLink(token=token, created_at=datetime.now(UTC)))
    db.add(
        Persona(
            id=persona_id,
            invite_token=token,
            label=persona_id,
            patient_id=patient_id,
        )
    )
    db.flush()


def _complete_intake(db: Session, patient_id: str) -> None:
    record_intake_submission(
        db,
        patient_id,
        stiffness="more than 30 minutes in the morning",
        night_pain="yes wakes at night",
        nsaid_response="improves with NSAIDs",
        family_history="father has ankylosing spondylitis",
        body_map="lower back and hips marked",
    )


def test_ac030_creates_a_share_link_once_visit_prep_is_ready(db: Session) -> None:
    _add_patient(db, "P-7701")
    _bind_invite_token(db, "INV-7701", "PERSONA-7701", "P-7701")
    _complete_intake(db, "P-7701")

    link = create_share_link(db, "P-7701", "INV-7701")

    assert link.token
    assert link.patient_id == "P-7701"
    resolved = resolve_share_token(db, link.token)
    assert resolved.patient_id == "P-7701"


def test_ac030_rejects_a_token_not_bound_to_the_patient(db: Session) -> None:
    _add_patient(db, "P-7701")
    _add_patient(db, "P-9002")
    _bind_invite_token(db, "INV-7701", "PERSONA-7701", "P-7701")
    _complete_intake(db, "P-9002")

    with pytest.raises(HTTPException) as excinfo:
        create_share_link(db, "P-9002", "INV-7701")
    assert excinfo.value.status_code == 403


def test_ac030_rejects_sharing_before_the_visit_prep_sheet_is_ready(db: Session) -> None:
    _add_patient(db, "P-7705")
    _bind_invite_token(db, "INV-7705", "PERSONA-7705", "P-7705")

    with pytest.raises(HTTPException) as excinfo:
        create_share_link(db, "P-7705", "INV-7705")
    assert excinfo.value.status_code == 409


def test_ac030_rejects_sharing_an_unknown_patient(db: Session) -> None:
    with pytest.raises(HTTPException) as excinfo:
        create_share_link(db, "P-0000", "INV-0000")
    assert excinfo.value.status_code == 404


def test_ac031_resolves_a_valid_share_token_to_its_patient(db: Session) -> None:
    _add_patient(db, "P-7701")
    _bind_invite_token(db, "INV-7701", "PERSONA-7701", "P-7701")
    _complete_intake(db, "P-7701")
    link = create_share_link(db, "P-7701", "INV-7701")

    resolved = resolve_share_token(db, link.token)

    assert resolved.patient_id == "P-7701"


def test_ac031_rejects_an_invalid_share_token(db: Session) -> None:
    with pytest.raises(HTTPException) as excinfo:
        resolve_share_token(db, "INVALID-TOK-0000")
    assert excinfo.value.status_code == 404


def test_ac031_rejects_a_missing_share_token(db: Session) -> None:
    with pytest.raises(HTTPException) as excinfo:
        resolve_share_token(db, "")
    assert excinfo.value.status_code == 404
