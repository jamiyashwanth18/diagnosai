"""Integration coverage for US-004: ingest supplied synthetic FHIR bundles and claims.

Ingests a persona bundle and claims file (AC-010), a labeled metrics cohort file
(AC-011), and files that are not valid FHIR R4 or claims format (AC-012, NFR-015),
checking what is stored and retrievable, and that a rejected ingestion leaves no
partial record.
"""

import json

from fastapi.testclient import TestClient

_ALL_RESOURCE_TYPES = {
    "Encounter",
    "Condition",
    "Observation",
    "MedicationRequest",
    "Procedure",
    "DiagnosticReport",
    "DocumentReference",
}


def _entry(resource: dict) -> dict:
    return {"resource": resource}


def _persona_bundle_full(persona: str) -> dict:
    """A FHIR Bundle for one persona with 2 encounters, 2 conditions, 3 observations,
    1 medication request, 1 procedure, 1 diagnostic report and 1 document reference."""
    patient_ref = f"Patient/{persona}-patient"
    entries = [
        _entry(
            {
                "resourceType": "Patient",
                "id": f"{persona}-patient",
                "identifier": [{"system": "urn:persona", "value": persona}],
            }
        )
    ]
    for i in range(1, 3):
        entries.append(
            _entry(
                {
                    "resourceType": "Encounter",
                    "id": f"{persona}-encounter-{i}",
                    "status": "finished",
                    "subject": {"reference": patient_ref},
                }
            )
        )
    for i in range(1, 3):
        entries.append(
            _entry(
                {
                    "resourceType": "Condition",
                    "id": f"{persona}-condition-{i}",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "Ankylosing spondylitis"},
                }
            )
        )
    for i in range(1, 4):
        entries.append(
            _entry(
                {
                    "resourceType": "Observation",
                    "id": f"{persona}-observation-{i}",
                    "status": "final",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "CRP"},
                }
            )
        )
    entries.append(
        _entry(
            {
                "resourceType": "MedicationRequest",
                "id": f"{persona}-medication",
                "status": "active",
                "intent": "order",
                "subject": {"reference": patient_ref},
                "medicationCodeableConcept": {"text": "Naproxen"},
            }
        )
    )
    entries.append(
        _entry(
            {
                "resourceType": "Procedure",
                "id": f"{persona}-procedure",
                "status": "completed",
                "subject": {"reference": patient_ref},
                "code": {"text": "MRI sacroiliac joints"},
            }
        )
    )
    entries.append(
        _entry(
            {
                "resourceType": "DiagnosticReport",
                "id": f"{persona}-diagnostic-report",
                "status": "final",
                "subject": {"reference": patient_ref},
                "code": {"text": "MRI report"},
            }
        )
    )
    entries.append(
        _entry(
            {
                "resourceType": "DocumentReference",
                "id": f"{persona}-document",
                "status": "current",
                "subject": {"reference": patient_ref},
                "content": [{"attachment": {"title": "Referral letter"}}],
            }
        )
    )
    return {"resourceType": "Bundle", "type": "collection", "entry": entries}


def _cohort_bundle(labels: dict) -> dict:
    """A FHIR Bundle with one Patient per cohort persona, each carrying its label."""
    entries = []
    for persona, label in labels.items():
        entries.append(
            _entry(
                {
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
            )
        )
    return {"resourceType": "Bundle", "type": "collection", "entry": entries}


def _claims_csv(persona: str, lines: int) -> str:
    header = "claim_id,service_date,code,amount\n"
    rows = "\n".join(f"{persona}-claim-{i},2022-0{i}-01,R51,100.00" for i in range(1, lines + 1))
    return header + rows + "\n"


def _cohort_claims_csv(personas: list[str]) -> str:
    header = "claim_id,service_date,code,amount\n"
    rows = "\n".join(f"{persona}-claim-1,2022-01-01,R51,100.00" for persona in personas)
    return header + rows + "\n"


def _ingest(
    auth_client: TestClient,
    bundle_name: str,
    bundle_content: str,
    claims_name: str,
    claims_content: str,
    persona: str | None = None,
):
    data = {"persona": persona} if persona else {}
    return auth_client.post(
        "/ingest",
        data=data,
        files={
            "bundle": (bundle_name, bundle_content, "application/json"),
            "claims": (claims_name, claims_content, "text/csv"),
        },
    )


def test_tc037_successful_persona_ingestion_stores_and_retrieves_all_resource_types(
    auth_client: TestClient,
) -> None:
    bundle_content = json.dumps(_persona_bundle_full("P-1001"))
    claims_content = _claims_csv("P-1001", 2)

    ingest_response = _ingest(
        auth_client,
        "persona-P-1001.json",
        bundle_content,
        "claims-P-1001.csv",
        claims_content,
        persona="P-1001",
    )
    assert ingest_response.status_code == 202, ingest_response.text
    job_id = ingest_response.json()["jobId"]

    status_response = auth_client.get(f"/ingest/{job_id}")
    assert status_response.status_code == 200, status_response.text
    assert status_response.json()["status"] == "completed"

    patients_response = auth_client.get("/patients")
    assert patients_response.status_code == 200, patients_response.text
    patients = patients_response.json()["patients"]
    patient = next(p for p in patients if p.get("personaId") == "P-1001")
    patient_id = patient["id"]

    timeline_response = auth_client.get(f"/patients/{patient_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    timeline = timeline_response.json()["timeline"]
    resource_types = {item["resourceType"] for item in timeline}
    assert _ALL_RESOURCE_TYPES <= resource_types
    for item in timeline:
        assert item.get("source")

    encounter_item = next(item for item in timeline if item["resourceType"] == "Encounter")
    resource_response = auth_client.get(
        f"/patients/{patient_id}/resources/{encounter_item['resourceId']}"
    )
    assert resource_response.status_code == 200, resource_response.text
    assert resource_response.json()["resourceType"] == "Encounter"


def test_tc039_labeled_cohort_ingestion_stores_each_patient_with_their_label(
    auth_client: TestClient,
) -> None:
    labels = {
        "C-2001": "positive",
        "C-2002": "negative",
        "C-2003": "positive",
        "C-2004": "negative",
        "C-2005": "positive",
    }
    bundle_content = json.dumps(_cohort_bundle(labels))
    claims_content = _cohort_claims_csv(list(labels.keys()))

    ingest_response = _ingest(
        auth_client,
        "cohort-metrics-batch1.json",
        bundle_content,
        "cohort-metrics-batch1-claims.csv",
        claims_content,
    )
    assert ingest_response.status_code == 202, ingest_response.text
    job_id = ingest_response.json()["jobId"]

    status_response = auth_client.get(f"/ingest/{job_id}")
    assert status_response.status_code == 200, status_response.text
    assert status_response.json()["status"] == "completed"

    patients_response = auth_client.get("/patients")
    assert patients_response.status_code == 200, patients_response.text
    patients = patients_response.json()["patients"]
    found = {p["personaId"]: p for p in patients if p.get("personaId") in labels}
    assert set(found.keys()) == set(labels.keys())
    for persona, expected_label in labels.items():
        assert found[persona].get("label") == expected_label

    # NOTE: TC-039 also expects GET /cohort/metrics to return metrics computed
    # over the 5 labeled cohort patients (3 positive, 2 negative), but the API
    # spec (frontend/src/api/openapi.json) has no /cohort/metrics endpoint.
    # That part of the case cannot be exercised through the API as specified.


def test_tc041_invalid_fhir_bundle_is_rejected_with_no_partial_record(
    auth_client: TestClient,
) -> None:
    bad_bundle = json.dumps({"notAFhirBundle": True, "entry": [{"resource": {"id": "x"}}]})
    claims_content = _claims_csv("P-1003", 1)

    ingest_response = _ingest(
        auth_client,
        "bad-format.json",
        bad_bundle,
        "claims-P-1003.csv",
        claims_content,
        persona="P-1003",
    )
    assert ingest_response.status_code == 400, ingest_response.text
    detail = str(ingest_response.json())
    assert "fhir" in detail.lower()

    patients_response = auth_client.get("/patients")
    assert patients_response.status_code == 200, patients_response.text
    patients = patients_response.json()["patients"]
    assert all(p.get("personaId") != "P-1003" for p in patients)


def test_tc042_invalid_claims_file_is_rejected_with_no_partial_record(
    auth_client: TestClient,
) -> None:
    bundle_content = json.dumps(_persona_bundle_full("P-1004"))
    bad_claims = "not,the,right,columns\nsome,junk,row,here\n"

    ingest_response = _ingest(
        auth_client,
        "persona-P-1004.json",
        bundle_content,
        "claims-bad-format.csv",
        bad_claims,
        persona="P-1004",
    )
    assert ingest_response.status_code == 400, ingest_response.text
    detail = str(ingest_response.json())
    assert "claim" in detail.lower()

    patients_response = auth_client.get("/patients")
    assert patients_response.status_code == 200, patients_response.text
    patients = patients_response.json()["patients"]
    assert all(p.get("personaId") != "P-1004" for p in patients)
