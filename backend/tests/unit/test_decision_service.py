"""Unit tests for the clinician decision logic (app/services.py, US-024).

A SQLite database built with `Base.metadata.create_all`, like test_visit_prep_service.py:
these tests prove the storing/retrieving rules (AC-058, AC-059), not the production
schema's exact column types.
"""

from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import Base
from app.models import Patient
from app.services import get_decision, record_decision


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


def test_ac058_records_a_decision_and_reason_against_the_case(db: Session) -> None:
    _add_patient(db, "P-5101")

    row = record_decision(db, "P-5101", "agree", "Meets ASAS criteria")

    assert row.decision == "agree"
    assert row.reason == "Meets ASAS criteria"
    assert row.created_at is not None


def test_ac058_rejects_a_decision_with_a_blank_reason(db: Session) -> None:
    _add_patient(db, "P-5102")

    with pytest.raises(HTTPException) as excinfo:
        record_decision(db, "P-5102", "disagree", "   ")

    assert excinfo.value.status_code == 400
    assert get_decision(db, "P-5102") is None


def test_ac058_recording_for_an_unknown_patient_is_rejected(db: Session) -> None:
    with pytest.raises(HTTPException) as excinfo:
        record_decision(db, "P-9999", "agree", "Some reason")

    assert excinfo.value.status_code == 404


def test_ac059_reopening_the_case_shows_the_earlier_decision_and_reason(db: Session) -> None:
    _add_patient(db, "P-5103")
    record_decision(db, "P-5103", "need_more_info", "Awaiting MRI results")

    row = get_decision(db, "P-5103")

    assert row is not None
    assert row.decision == "need_more_info"
    assert row.reason == "Awaiting MRI results"


def test_ac059_a_later_decision_replaces_the_earlier_one(db: Session) -> None:
    _add_patient(db, "P-5104")
    record_decision(db, "P-5104", "agree", "First read")

    record_decision(db, "P-5104", "disagree", "Changed my mind")

    row = get_decision(db, "P-5104")
    assert row is not None
    assert row.decision == "disagree"
    assert row.reason == "Changed my mind"


def test_ac059_no_decision_is_returned_when_none_was_ever_recorded(db: Session) -> None:
    _add_patient(db, "P-5105")

    assert get_decision(db, "P-5105") is None


def test_ac059_retrieving_for_an_unknown_patient_is_rejected(db: Session) -> None:
    with pytest.raises(HTTPException) as excinfo:
        get_decision(db, "P-9999")

    assert excinfo.value.status_code == 404
