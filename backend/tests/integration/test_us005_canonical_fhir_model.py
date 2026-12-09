"""Integration coverage for US-005: canonical FHIR R4 internal data model.

Ingests a persona bundle (FHIR resources), a claims file and a patient-reported intake
answer, then checks that every stored record is represented as the correct FHIR R4
resource type (AC-013) and reads back tagged with its correct source origin (AC-014).
"""

import json

from fastapi.testclient import TestClient

_ALL_RESOURCE_TYPES = {
    "Patient",
    "Encounter",
    "Condition",
    "Observation",
    "MedicationRequest",
    "Procedure",
    "DiagnosticReport",
    "DocumentReference",
}


def _persona_bundle(persona: str) -> dict:
    """A minimal FHIR Bundle with one resource of each of the 8 supported types."""
    patient_ref = f"Patient/{persona}-patient"
    return {
        "resourceType": "Bundle",
        "type": "collection",
        "entry": [
            {
                "resource": {
                    "resourceType": "Patient",
                    "id": f"{persona}-patient",
                    "identifier": [{"system": "urn:persona", "value": persona}],
                }
            },
            {
                "resource": {
                    "resourceType": "Encounter",
                    "id": f"{persona}-encounter",
                    "status": "finished",
                    "subject": {"reference": patient_ref},
                }
            },
            {
                "resource": {
                    "resourceType": "Condition",
                    "id": f"{persona}-condition",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "Ankylosing spondylitis"},
                }
            },
            {
                "resource": {
                    "resourceType": "Observation",
                    "id": f"{persona}-observation",
                    "status": "final",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "CRP"},
                }
            },
            {
                "resource": {
                    "resourceType": "MedicationRequest",
                    "id": f"{persona}-medication",
                    "status": "active",
                    "intent": "order",
                    "subject": {"reference": patient_ref},
                    "medicationCodeableConcept": {"text": "Naproxen"},
                }
            },
            {
                "resource": {
                    "resourceType": "Procedure",
                    "id": f"{persona}-procedure",
                    "status": "completed",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "MRI sacroiliac joints"},
                }
            },
            {
                "resource": {
                    "resourceType": "DiagnosticReport",
                    "id": f"{persona}-diagnostic-report",
                    "status": "final",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "MRI report"},
                }
            },
            {
                "resource": {
                    "resourceType": "DocumentReference",
                    "id": f"{persona}-document",
                    "status": "current",
                    "subject": {"reference": patient_ref},
                    "content": [{"attachment": {"title": "Referral letter"}}],
                }
            },
        ],
    }


def _claims_csv(persona: str, lines: int) -> str:
    header = "claim_id,service_date,code,amount\n"
    rows = "\n".join(f"{persona}-claim-{i},2022-0{i}-01,R51,100.00" for i in range(1, lines + 1))
    return header + rows + "\n"


def _ingest(
    auth_client: TestClient,
    persona: str,
    bundle_name: str,
    bundle_content: str,
    claims_name: str,
    claims_content: str,
):
    return auth_client.post(
        "/ingest",
        data={"persona": persona},
        files={
            "bundle": (bundle_name, bundle_content, "application/json"),
            "claims": (claims_name, claims_content, "text/csv"),
        },
    )


def test_tc001_ingested_persona_is_stored_using_fhir_r4_resource_types(
    auth_client: TestClient,
) -> None:
    bundle_content = json.dumps(_persona_bundle("P001"))
    claims_content = _claims_csv("P001", 2)

    ingest_response = _ingest(
        auth_client,
        "P001",
        "persona-P001.json",
        bundle_content,
        "claims-P001.csv",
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
    patient = next(p for p in patients if p.get("personaId") == "P001")
    patient_id = patient["id"]

    timeline_response = auth_client.get(f"/patients/{patient_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    timeline = timeline_response.json()["timeline"]
    resource_types = {item["resourceType"] for item in timeline}
    assert resource_types == _ALL_RESOURCE_TYPES
    for item in timeline:
        assert "source" in item

    condition_item = next(item for item in timeline if item["resourceType"] == "Condition")
    medication_item = next(item for item in timeline if item["resourceType"] == "MedicationRequest")

    condition_resource = auth_client.get(
        f"/patients/{patient_id}/resources/{condition_item['resourceId']}"
    )
    assert condition_resource.status_code == 200, condition_resource.text
    assert condition_resource.json()["resourceType"] == "Condition"

    medication_resource = auth_client.get(
        f"/patients/{patient_id}/resources/{medication_item['resourceId']}"
    )
    assert medication_resource.status_code == 200, medication_resource.text
    assert medication_resource.json()["resourceType"] == "MedicationRequest"


def test_tc002_malformed_bundle_is_rejected_with_no_partial_record(
    auth_client: TestClient,
) -> None:
    malformed_bundle = "{ this is not valid JSON or FHIR "
    claims_content = _claims_csv("P002", 1)

    ingest_response = _ingest(
        auth_client,
        "P002",
        "bad-bundle-P002.json",
        malformed_bundle,
        "claims-P002.csv",
        claims_content,
    )
    assert ingest_response.status_code == 400, ingest_response.text
    assert "jobId" not in ingest_response.json()

    patients_response = auth_client.get("/patients")
    assert patients_response.status_code == 200, patients_response.text
    patients = patients_response.json()["patients"]
    assert all(p.get("personaId") != "P002" for p in patients)


def test_tc004_records_retain_correct_source_tag_on_read_back(
    auth_client: TestClient,
) -> None:
    bundle_content = json.dumps(_persona_bundle("P004"))
    claims_content = _claims_csv("P004", 1)

    ingest_response = _ingest(
        auth_client,
        "P004",
        "persona-P004.json",
        bundle_content,
        "claims-P004.csv",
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
    patient = next(p for p in patients if p.get("personaId") == "P004")
    patient_id = patient["id"]

    intake_response = auth_client.post(
        f"/patients/{patient_id}/intake",
        json={"question": "Have you had symptoms since 2022?", "answer": "Yes, since 2022"},
    )
    assert intake_response.status_code == 200, intake_response.text
    assert intake_response.json()["saved"] is True

    timeline_response = auth_client.get(f"/patients/{patient_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    timeline = timeline_response.json()["timeline"]
    sources = {item["source"] for item in timeline}
    assert {"Record", "Insurance claim", "You told us"} <= sources

    record_item = next(item for item in timeline if item["source"] == "Record")
    claim_item = next(item for item in timeline if item["source"] == "Insurance claim")
    intake_item = next(item for item in timeline if item["source"] == "You told us")

    record_resource = auth_client.get(
        f"/patients/{patient_id}/resources/{record_item['resourceId']}"
    )
    assert record_resource.status_code == 200, record_resource.text
    assert record_resource.json()["source"] == "Record"

    claim_resource = auth_client.get(f"/patients/{patient_id}/resources/{claim_item['resourceId']}")
    assert claim_resource.status_code == 200, claim_resource.text
    assert claim_resource.json()["source"] == "Insurance claim"

    intake_resource = auth_client.get(
        f"/patients/{patient_id}/resources/{intake_item['resourceId']}"
    )
    assert intake_resource.status_code == 200, intake_resource.text
    assert intake_resource.json()["source"] == "You told us"
