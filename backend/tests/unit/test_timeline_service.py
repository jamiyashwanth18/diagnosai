"""Unit tests for the merged timeline logic (app/services.py).

A SQLite database built with `Base.metadata.create_all`, like test_fhir_resource_service.py:
these tests prove the merge, ordering, tagging and gap rules (AC-018, AC-019, AC-020), not
the production schema's exact column types.
"""

from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import Base
from app.models import Patient
from app.services import (
    SOURCE_INSURANCE_CLAIM,
    SOURCE_RECORD,
    compute_timeline_gaps,
    get_timeline,
    record_intake_answer,
    store_fhir_resource,
)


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


def test_ac018_merges_records_and_claims_across_providers_in_date_order(db: Session) -> None:
    _add_patient(db, "P-3001")
    store_fhir_resource(
        db, "P-3001", "Condition", SOURCE_RECORD, {"code": {"text": "Provider B condition"}}
    )
    store_fhir_resource(
        db,
        "P-3001",
        "DiagnosticReport",
        SOURCE_INSURANCE_CLAIM,
        {"code": {"text": "Claim"}},
    )
    store_fhir_resource(
        db, "P-3001", "Condition", SOURCE_RECORD, {"code": {"text": "Provider A condition"}}
    )
    entries = get_timeline(db, "P-3001")
    dates = [entry["date"] for entry in entries]
    assert dates == sorted(dates)


def test_ac018_timeline_for_an_unknown_patient_is_rejected(db: Session) -> None:
    with pytest.raises(HTTPException) as excinfo:
        get_timeline(db, "P-9999")
    assert excinfo.value.status_code == 404


def test_ac019_each_item_carries_its_date_and_source_tag(db: Session) -> None:
    _add_patient(db, "P-3001")
    store_fhir_resource(db, "P-3001", "Condition", SOURCE_RECORD, {"code": {"text": "Visit"}})
    store_fhir_resource(
        db, "P-3001", "DiagnosticReport", SOURCE_INSURANCE_CLAIM, {"code": {"text": "Claim"}}
    )
    record_intake_answer(db, "P-3001", "Do you have joint pain?", "Yes, since March 2022")

    entries = get_timeline(db, "P-3001")
    sources = {entry["source"] for entry in entries}
    assert sources == {"Record", "Insurance claim", "You told us"}


def test_ac019_intake_item_is_dated_by_submission_not_by_its_answer_text(db: Session) -> None:
    _add_patient(db, "P-3001")
    before = datetime.now(UTC)
    item = record_intake_answer(db, "P-3001", "Do you have joint pain?", "Yes, since March 2022")
    after = datetime.now(UTC)

    entries = get_timeline(db, "P-3001")
    intake_entry = next(entry for entry in entries if entry["question"] is not None)
    assert before <= intake_entry["date"].replace(tzinfo=UTC) <= after
    assert intake_entry["date"] == item.occurred_at


def test_ac020_no_gap_reported_for_closely_spaced_items() -> None:
    entries = [
        {"date": datetime(2022, 1, 1, tzinfo=UTC)},
        {"date": datetime(2022, 2, 1, tzinfo=UTC)},
    ]
    assert compute_timeline_gaps(entries) == []


def test_ac020_a_large_stretch_with_no_data_is_marked_as_a_gap() -> None:
    first = datetime(2015, 3, 1, tzinfo=UTC)
    second = datetime(2023, 7, 15, tzinfo=UTC)
    entries = [{"date": first}, {"date": second}]

    gaps = compute_timeline_gaps(entries)

    assert gaps == [{"start": first, "end": second}]
