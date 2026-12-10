"""Unit tests for labeled metrics cohort ingestion (app/services.ingest_persona).

Covers AC-011: each cohort patient is stored with its supplied label, available for
later metrics, and an invalid cohort bundle or claims file leaves no partial record
(NFR-015).
"""

import json
from collections.abc import Iterator

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import Base
from app.services import ingest_persona, list_patients


@pytest.fixture
def db() -> Iterator[Session]:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    with Session(engine, autoflush=False, expire_on_commit=False) as session:
        yield session
    engine.dispose()


def _cohort_bundle(personas_and_labels: list[tuple[str, str]]) -> str:
    entries = [
        {
            "resource": {
                "resourceType": "Patient",
                "id": f"{persona}-patient",
                "identifier": [{"system": "urn:persona", "value": persona}],
                "extension": [
                    {
                        "url": "https://diagnosai.example/fhir/StructureDefinition/cohort-label",
                        "valueCode": label,
                    }
                ],
            }
        }
        for persona, label in personas_and_labels
    ]
    return json.dumps({"resourceType": "Bundle", "type": "collection", "entry": entries})


def _cohort_claims(personas: list[str]) -> str:
    header = "claim_id,service_date,code,amount\n"
    rows = "\n".join(f"{p}-claim-1,2022-01-01,R51,100.00" for p in personas)
    return header + rows + "\n"


def test_ac011_each_cohort_patient_is_stored_with_its_supplied_label(db: Session) -> None:
    personas = [("C-3001", "positive"), ("C-3002", "negative"), ("C-3003", "positive")]
    bundle = _cohort_bundle(personas)
    claims = _cohort_claims([persona for persona, _ in personas])

    job = ingest_persona(db, None, bundle, claims)
    assert job.status == "completed"

    stored = {patient.persona_id: patient.label for patient in list_patients(db)}
    assert stored == dict(personas)


def test_ac011_cohort_bundle_with_no_patient_resource_is_rejected_with_no_partial_record(
    db: Session,
) -> None:
    bundle = json.dumps({"resourceType": "Bundle", "entry": []})
    with pytest.raises(HTTPException) as exc_info:
        ingest_persona(db, None, bundle, _cohort_claims([]))
    assert exc_info.value.status_code == 400
    assert list_patients(db) == []


def test_ac011_cohort_patient_missing_a_persona_identifier_is_rejected(db: Session) -> None:
    bundle = json.dumps(
        {
            "resourceType": "Bundle",
            "entry": [{"resource": {"resourceType": "Patient", "id": "no-persona"}}],
        }
    )
    with pytest.raises(HTTPException) as exc_info:
        ingest_persona(db, None, bundle, _cohort_claims([]))
    assert exc_info.value.status_code == 400
    assert list_patients(db) == []


def test_ac011_cohort_claims_row_for_an_unknown_persona_is_rejected_with_no_partial_record(
    db: Session,
) -> None:
    bundle = _cohort_bundle([("C-3004", "positive")])
    claims = _cohort_claims(["C-9999"])
    with pytest.raises(HTTPException) as exc_info:
        ingest_persona(db, None, bundle, claims)
    assert exc_info.value.status_code == 400
    assert list_patients(db) == []
