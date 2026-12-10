"""Unit tests for the persona ingestion pipeline (app/services.ingest_persona).

Covers AC-010 (every supported FHIR R4 resource type is stored and retrievable from a
persona bundle and claims file) and AC-012/NFR-015 (a file that is not valid FHIR R4 or
claims format is rejected with an identifying error and leaves no partial record).
"""

import json
from collections.abc import Iterator

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.database import Base
from app.models import FhirResource, IngestJob
from app.services import SUPPORTED_RESOURCE_TYPES, get_timeline, ingest_persona, list_patients


@pytest.fixture
def db() -> Iterator[Session]:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    with Session(engine, autoflush=False, expire_on_commit=False) as session:
        yield session
    engine.dispose()


def _bundle(persona: str) -> str:
    """A minimal FHIR Bundle carrying one resource of each supported clinical type."""
    patient_ref = f"Patient/{persona}-patient"
    clinical_types = [t for t in SUPPORTED_RESOURCE_TYPES if t != "Patient"]
    entries = [{"resource": {"resourceType": "Patient", "id": f"{persona}-patient"}}]
    entries += [
        {
            "resource": {
                "resourceType": resource_type,
                "id": f"{persona}-{resource_type.lower()}",
                "subject": {"reference": patient_ref},
            }
        }
        for resource_type in clinical_types
    ]
    return json.dumps({"resourceType": "Bundle", "type": "collection", "entry": entries})


def _claims(persona: str, rows: int = 1) -> str:
    header = "claim_id,service_date,code,amount\n"
    body = "\n".join(f"{persona}-claim-{i},2022-01-01,R51,100.00" for i in range(1, rows + 1))
    return header + body + "\n"


def test_ac010_every_supported_resource_type_is_stored_and_retrievable(db: Session) -> None:
    job = ingest_persona(db, "P-9001", _bundle("P-9001"), _claims("P-9001"))
    assert job.status == "completed"

    patient = next(p for p in list_patients(db) if p.persona_id == "P-9001")
    stored_types = {
        r.resource_type
        for r in db.scalars(select(FhirResource).where(FhirResource.patient_id == patient.id)).all()
    }
    assert set(SUPPORTED_RESOURCE_TYPES) <= stored_types

    timeline_types = {entry["resource_type"] for entry in get_timeline(db, patient.id)}
    assert set(SUPPORTED_RESOURCE_TYPES) <= timeline_types


def test_ac012_malformed_bundle_is_rejected_with_no_partial_record(db: Session) -> None:
    with pytest.raises(HTTPException) as exc_info:
        ingest_persona(db, "P-9002", "{ this is not valid JSON or FHIR ", _claims("P-9002"))
    assert exc_info.value.status_code == 400
    assert list_patients(db) == []
    assert db.scalars(select(IngestJob)).all() == []


def test_ac012_unsupported_resource_type_is_rejected_with_no_partial_record(db: Session) -> None:
    bundle = json.dumps(
        {
            "resourceType": "Bundle",
            "entry": [{"resource": {"resourceType": "Appointment", "id": "x"}}],
        }
    )
    with pytest.raises(HTTPException) as exc_info:
        ingest_persona(db, "P-9003", bundle, _claims("P-9003"))
    assert exc_info.value.status_code == 400
    assert list_patients(db) == []


def test_ac012_invalid_claims_file_is_rejected_with_no_partial_record(db: Session) -> None:
    bad_claims = "not,the,right,columns\n1,2,3,4\n"
    with pytest.raises(HTTPException) as exc_info:
        ingest_persona(db, "P-9004", _bundle("P-9004"), bad_claims)
    assert exc_info.value.status_code == 400
    assert list_patients(db) == []
    assert db.scalars(select(IngestJob)).all() == []
