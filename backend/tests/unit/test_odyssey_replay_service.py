"""Unit tests for the odyssey replay logic (app/services.py, US-026).

A SQLite database built with `Base.metadata.create_all`, like test_fhir_resource_service.py:
these tests prove the side-by-side replay, lead time and connected-facts rules
(AC-063, AC-064), not the production schema's exact column types.
"""

from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import Base
from app.models import Patient, Score
from app.services import SOURCE_RECORD, get_odyssey_replay, store_fhir_resource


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


def _add_resources(db: Session, patient_id: str) -> tuple[str, str]:
    condition = store_fhir_resource(
        db,
        patient_id,
        "Condition",
        SOURCE_RECORD,
        {
            "resourceType": "Condition",
            "code": {"text": "Chronic low back pain"},
            "recordedDate": "2016-03-10",
            "serviceProvider": {"display": "Lakeside Family Clinic"},
        },
    )
    report = store_fhir_resource(
        db,
        patient_id,
        "DiagnosticReport",
        SOURCE_RECORD,
        {
            "resourceType": "DiagnosticReport",
            "code": {"text": "Lumbar spine MRI"},
            "effectiveDateTime": "2022-11-02",
            "serviceProvider": {"display": "City Imaging Center"},
        },
    )
    return condition.id, report.id


def _add_score(db: Session, patient_id: str, condition_id: str, report_id: str) -> None:
    db.add(
        Score(
            patient_id=patient_id,
            tier="High",
            reason="Two providers' records had never been read together.",
            top_evidence=[],
            suggested_workup=[],
            evidence_for=[
                {
                    "description": "Chronic low back pain recorded at Lakeside Family Clinic since 2016.",
                    "source_id": condition_id,
                },
                {
                    "description": "2022 MRI from City Imaging Center shows sacroiliitis.",
                    "source_id": report_id,
                },
            ],
            evidence_against=[],
            conflicting_labels=[],
            created_at=datetime(2023, 1, 5, tzinfo=UTC).replace(tzinfo=None),
            lowered_by_workup=False,
        )
    )
    db.flush()


def test_ac063_replay_shows_what_happened_and_with_copilot_side_by_side(db: Session) -> None:
    _add_patient(db, "PT-H01")
    condition_id, report_id = _add_resources(db, "PT-H01")
    _add_score(db, "PT-H01", condition_id, report_id)

    replay = get_odyssey_replay(db, "PT-H01")

    assert len(replay["what_happened"]) == 2
    assert len(replay["with_copilot"]) == 2
    assert {step["description"] for step in replay["what_happened"]} == {
        step["description"] for step in replay["with_copilot"]
    }


def test_ac063_lead_time_is_a_positive_span_when_facts_are_years_apart(db: Session) -> None:
    _add_patient(db, "PT-H01")
    condition_id, report_id = _add_resources(db, "PT-H01")
    _add_score(db, "PT-H01", condition_id, report_id)

    replay = get_odyssey_replay(db, "PT-H01")

    assert replay["lead_time"] != "0 days"
    assert "year" in replay["lead_time"]


def test_ac063_lead_time_is_zero_for_a_single_dated_resource(db: Session) -> None:
    _add_patient(db, "PT-H02")
    store_fhir_resource(
        db,
        "PT-H02",
        "Condition",
        SOURCE_RECORD,
        {"resourceType": "Condition", "code": {"text": "Back pain"}},
    )

    replay = get_odyssey_replay(db, "PT-H02")

    assert replay["lead_time"] == "0 days"


def test_ac063_with_copilot_steps_share_a_single_date(db: Session) -> None:
    _add_patient(db, "PT-H01")
    condition_id, report_id = _add_resources(db, "PT-H01")
    _add_score(db, "PT-H01", condition_id, report_id)

    replay = get_odyssey_replay(db, "PT-H01")

    dates = {step["date"] for step in replay["with_copilot"]}
    assert len(dates) == 1


def test_ac063_replay_for_an_unknown_patient_is_rejected(db: Session) -> None:
    with pytest.raises(HTTPException) as exc_info:
        get_odyssey_replay(db, "PT-9999")
    assert exc_info.value.status_code == 404


def test_ac064_connected_facts_name_the_distinct_providers_behind_them(db: Session) -> None:
    _add_patient(db, "PT-H01")
    condition_id, report_id = _add_resources(db, "PT-H01")
    _add_score(db, "PT-H01", condition_id, report_id)

    replay = get_odyssey_replay(db, "PT-H01")

    providers = {fact["provider"] for fact in replay["connected_facts"]}
    assert "Lakeside Family Clinic" in providers
    assert "City Imaging Center" in providers
    assert len(replay["connected_facts"]) == 2


def test_ac064_connected_facts_are_empty_before_the_patient_is_scored(db: Session) -> None:
    _add_patient(db, "PT-H03")
    _add_resources(db, "PT-H03")

    replay = get_odyssey_replay(db, "PT-H03")

    assert replay["connected_facts"] == []
