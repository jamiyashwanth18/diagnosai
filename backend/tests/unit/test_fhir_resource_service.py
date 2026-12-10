"""Unit tests for the canonical FHIR resource storage logic (app/services.py).

A SQLite database built with `Base.metadata.create_all`, like test_services.py: these
tests prove the storage rules (supported types, source tagging), not the production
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
from app.services import (
    SOURCE_INSURANCE_CLAIM,
    SOURCE_PATIENT_REPORTED,
    SOURCE_RECORD,
    SUPPORTED_RESOURCE_TYPES,
    get_fhir_resource,
    list_fhir_resources,
    source_label,
    store_fhir_resource,
    trigger_score,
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


def test_ac013_all_eight_fhir_r4_resource_types_are_supported() -> None:
    assert SUPPORTED_RESOURCE_TYPES == (
        "Patient",
        "Encounter",
        "Condition",
        "Observation",
        "MedicationRequest",
        "Procedure",
        "DiagnosticReport",
        "DocumentReference",
    )


def test_ac013_each_supported_resource_type_is_stored_and_read_back_as_itself(
    db: Session,
) -> None:
    _add_patient(db, "PT-1")
    for resource_type in SUPPORTED_RESOURCE_TYPES:
        stored = store_fhir_resource(
            db, "PT-1", resource_type, SOURCE_RECORD, {"resourceType": resource_type}
        )
        read_back = get_fhir_resource(db, "PT-1", stored.id)
        assert read_back.resource_type == resource_type


def test_ac013_an_unsupported_resource_type_is_rejected(db: Session) -> None:
    _add_patient(db, "PT-1")
    with pytest.raises(HTTPException) as exc_info:
        store_fhir_resource(db, "PT-1", "Appointment", SOURCE_RECORD, {})
    assert exc_info.value.status_code == 400
    assert list_fhir_resources(db, "PT-1") == []


def test_ac013_storing_for_an_unknown_patient_is_rejected(db: Session) -> None:
    with pytest.raises(HTTPException) as exc_info:
        store_fhir_resource(db, "PT-missing", "Patient", SOURCE_RECORD, {})
    assert exc_info.value.status_code == 404


def test_ac014_bundle_derived_resource_reads_back_tagged_record(db: Session) -> None:
    _add_patient(db, "PT-1")
    stored = store_fhir_resource(db, "PT-1", "Condition", SOURCE_RECORD, {})
    assert source_label(get_fhir_resource(db, "PT-1", stored.id).source) == "Record"


def test_ac014_claims_derived_resource_reads_back_tagged_insurance_claim(db: Session) -> None:
    _add_patient(db, "PT-1")
    stored = store_fhir_resource(db, "PT-1", "Procedure", SOURCE_INSURANCE_CLAIM, {})
    assert source_label(get_fhir_resource(db, "PT-1", stored.id).source) == "Insurance claim"


def test_ac014_intake_derived_resource_reads_back_tagged_you_told_us(db: Session) -> None:
    _add_patient(db, "PT-1")
    stored = store_fhir_resource(db, "PT-1", "Observation", SOURCE_PATIENT_REPORTED, {})
    assert source_label(get_fhir_resource(db, "PT-1", stored.id).source) == "You told us"


def test_ac014_reading_back_an_unknown_resource_is_rejected(db: Session) -> None:
    _add_patient(db, "PT-1")
    with pytest.raises(HTTPException) as exc_info:
        get_fhir_resource(db, "PT-1", "missing-resource-id")
    assert exc_info.value.status_code == 404


def test_ac014_list_fhir_resources_returns_every_stored_resource_for_the_patient(
    db: Session,
) -> None:
    _add_patient(db, "PT-1")
    store_fhir_resource(db, "PT-1", "Patient", SOURCE_RECORD, {})
    store_fhir_resource(db, "PT-1", "Encounter", SOURCE_INSURANCE_CLAIM, {})
    resources = list_fhir_resources(db, "PT-1")
    assert len(resources) == 2
    assert {r.resource_type for r in resources} == {"Patient", "Encounter"}


def test_ac022_resource_detail_matches_the_record_it_was_derived_from(db: Session) -> None:
    _add_patient(db, "PT-1")
    stored = store_fhir_resource(
        db,
        "PT-1",
        "Observation",
        SOURCE_RECORD,
        {"resourceType": "Observation", "valueQuantity": {"value": 12, "unit": "mg/L"}},
    )
    detail = get_fhir_resource(db, "PT-1", stored.id)
    assert detail.id == stored.id
    assert detail.data["valueQuantity"]["value"] == 12
    assert source_label(detail.source) == "Record"


def test_ac022_a_resource_id_that_does_not_exist_for_the_patient_is_rejected(
    db: Session,
) -> None:
    _add_patient(db, "PT-1")
    _add_patient(db, "PT-2")
    stored = store_fhir_resource(db, "PT-2", "Observation", SOURCE_RECORD, {})
    with pytest.raises(HTTPException) as exc_info:
        get_fhir_resource(db, "PT-1", stored.id)
    assert exc_info.value.status_code == 404


def test_ac022_resource_lookup_for_an_unknown_patient_is_rejected(db: Session) -> None:
    with pytest.raises(HTTPException) as exc_info:
        get_fhir_resource(db, "PT-missing", "some-resource-id")
    assert exc_info.value.status_code == 404


def test_ac022_a_resource_keeps_its_own_fhir_id_so_a_reference_to_it_resolves(
    db: Session,
) -> None:
    _add_patient(db, "PT-1")
    stored = store_fhir_resource(
        db,
        "PT-1",
        "Observation",
        SOURCE_RECORD,
        {"resourceType": "Observation", "id": "R-5501"},
    )
    assert stored.id == "R-5501"
    assert get_fhir_resource(db, "PT-1", "R-5501").id == "R-5501"


def test_ac022_a_resource_with_no_id_of_its_own_still_gets_one(db: Session) -> None:
    _add_patient(db, "PT-1")
    stored = store_fhir_resource(db, "PT-1", "Procedure", SOURCE_INSURANCE_CLAIM, {})
    assert stored.id
    assert get_fhir_resource(db, "PT-1", stored.id).id == stored.id


def test_ac021_an_elevated_crp_observation_is_cited_as_top_evidence_linked_to_it(
    db: Session,
) -> None:
    _add_patient(db, "PT-1")
    store_fhir_resource(
        db,
        "PT-1",
        "Observation",
        SOURCE_RECORD,
        {
            "resourceType": "Observation",
            "id": "R-5501",
            "code": {"text": "CRP"},
            "effectiveDateTime": "2025-03-14",
            "valueQuantity": {"value": 12, "unit": "mg/L"},
        },
    )
    score = trigger_score(db, "PT-1")
    evidence = next(
        (item for item in score.top_evidence if item.get("source_id") == "R-5501"), None
    )
    assert evidence is not None
    assert "CRP" in evidence["description"]
    assert "12" in evidence["description"]
    assert "14 Mar 2025" in evidence["description"]


def test_ac021_a_normal_crp_value_is_not_cited_as_evidence(db: Session) -> None:
    _add_patient(db, "PT-1")
    store_fhir_resource(
        db,
        "PT-1",
        "Observation",
        SOURCE_RECORD,
        {
            "resourceType": "Observation",
            "id": "R-6001",
            "code": {"text": "CRP"},
            "effectiveDateTime": "2025-03-14",
            "valueQuantity": {"value": 3, "unit": "mg/L"},
        },
    )
    score = trigger_score(db, "PT-1")
    assert all(item.get("source_id") != "R-6001" for item in score.top_evidence)
