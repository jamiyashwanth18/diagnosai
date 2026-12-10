"""Integration coverage for US-006: browse and manage ingested synthetic patients.

Ingests patients through the documented ingestion pipeline, then checks the patient
management screen's three operations: listing ingested patients with persona identifier
and label (AC-015), viewing a patient's stored resources and source tags (AC-016), and
deleting a patient so it and its records no longer appear in the patient list, the
worklist or the timeline (AC-017).
"""

import json

from fastapi.testclient import TestClient


def _patient_resource(persona: str, label: str | None = None) -> dict:
    resource = {
        "resourceType": "Patient",
        "id": f"{persona}-patient",
        "identifier": [{"system": "urn:persona", "value": persona}],
    }
    if label is not None:
        resource["extension"] = [
            {
                "url": "https://diagnosai.example/fhir/StructureDefinition/cohort-label",
                "valueCode": label,
            }
        ]
    return resource


def _cohort_bundle(entries: list[dict]) -> dict:
    return {
        "resourceType": "Bundle",
        "type": "collection",
        "entry": [{"resource": e} for e in entries],
    }


def _persona_bundle_with_condition(persona: str) -> dict:
    patient_ref = f"Patient/{persona}-patient"
    return {
        "resourceType": "Bundle",
        "type": "collection",
        "entry": [
            {"resource": _patient_resource(persona)},
            {
                "resource": {
                    "resourceType": "Condition",
                    "id": f"{persona}-condition-1",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "Ankylosing spondylitis"},
                }
            },
            {
                "resource": {
                    "resourceType": "Condition",
                    "id": f"{persona}-condition-2",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "Sacroiliitis"},
                }
            },
            {
                "resource": {
                    "resourceType": "Encounter",
                    "id": f"{persona}-encounter-1",
                    "status": "finished",
                    "subject": {"reference": patient_ref},
                }
            },
        ],
    }


def _claims_csv(persona: str, lines: int = 1) -> str:
    header = "claim_id,service_date,code,amount\n"
    rows = "\n".join(f"{persona}-claim-{i},2022-0{i}-01,R51,100.00" for i in range(1, lines + 1))
    return header + rows + "\n"


def _ingest(
    auth_client: TestClient,
    bundle: dict,
    claims_content: str,
    persona: str | None = None,
    bundle_name: str = "bundle.json",
    claims_name: str = "claims.csv",
):
    data = {"persona": persona} if persona else {}
    return auth_client.post(
        "/ingest",
        data=data,
        files={
            "bundle": (bundle_name, json.dumps(bundle), "application/json"),
            "claims": (claims_name, claims_content, "text/csv"),
        },
    )


def _ingest_and_complete(
    auth_client: TestClient,
    bundle: dict,
    claims_content: str,
    persona: str | None = None,
    bundle_name: str = "bundle.json",
    claims_name: str = "claims.csv",
):
    response = _ingest(auth_client, bundle, claims_content, persona, bundle_name, claims_name)
    assert response.status_code == 202, response.text
    job_id = response.json()["jobId"]
    status_response = auth_client.get(f"/ingest/{job_id}")
    assert status_response.status_code == 200, status_response.text
    assert status_response.json()["status"] == "completed"


def test_tc052_list_ingested_patients_shows_persona_identifier_and_label(
    auth_client: TestClient,
) -> None:
    bundle = _cohort_bundle(
        [
            _patient_resource("PERSONA-001", label="Ankylosing spondylitis - typical"),
            _patient_resource("PERSONA-002"),
        ]
    )
    claims_content = (
        "claim_id,service_date,code,amount\n"
        "PERSONA-001-claim-1,2022-01-01,R51,100.00\n"
        "PERSONA-002-claim-1,2022-01-01,R51,100.00\n"
    )

    _ingest_and_complete(
        auth_client,
        bundle,
        claims_content,
        bundle_name="cohort.json",
        claims_name="cohort-claims.csv",
    )

    patients_response = auth_client.get("/patients")
    assert patients_response.status_code == 200, patients_response.text
    patients = patients_response.json()["patients"]

    patient_1001 = next(p for p in patients if p.get("personaId") == "PERSONA-001")
    assert patient_1001.get("label") == "Ankylosing spondylitis - typical"

    patient_1002 = next(p for p in patients if p.get("personaId") == "PERSONA-002")
    assert not patient_1002.get("label")


def test_tc054_patient_list_is_empty_before_any_ingestion(auth_client: TestClient) -> None:
    patients_response = auth_client.get("/patients")

    assert patients_response.status_code == 200, patients_response.text
    assert patients_response.json()["patients"] == []


def test_tc055_view_stored_resources_and_source_tags_for_a_patient(
    auth_client: TestClient,
) -> None:
    bundle = _persona_bundle_with_condition("P-1001")
    claims_content = _claims_csv("P-1001", 1)

    _ingest_and_complete(
        auth_client,
        bundle,
        claims_content,
        persona="P-1001",
        bundle_name="persona-P-1001.json",
        claims_name="claims-P-1001.csv",
    )

    patients_response = auth_client.get("/patients")
    assert patients_response.status_code == 200, patients_response.text
    patient = next(
        p for p in patients_response.json()["patients"] if p.get("personaId") == "P-1001"
    )
    patient_id = patient["id"]

    intake_response = auth_client.post(
        f"/patients/{patient_id}/intake",
        json={
            "stiffness": "Yes, worse after rest",
            "nightPain": "Wakes me at night",
            "nsaidResponse": "Improves with NSAIDs",
            "familyHistory": "Father diagnosed with ankylosing spondylitis",
            "bodyMap": "Lower back and hips marked",
        },
    )
    assert intake_response.status_code == 200, intake_response.text
    assert intake_response.json()["saved"] is True

    timeline_response = auth_client.get(f"/patients/{patient_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    timeline = timeline_response.json()["timeline"]

    record_item = next(
        item
        for item in timeline
        if item["resourceType"] == "Condition" and item["source"] == "Record"
    )
    intake_item = next(item for item in timeline if item["source"] == "You told us")
    assert intake_item is not None

    resource_response = auth_client.get(
        f"/patients/{patient_id}/resources/{record_item['resourceId']}"
    )
    assert resource_response.status_code == 200, resource_response.text
    resource_body = resource_response.json()
    assert resource_body["source"] == "Record"
    assert resource_body["resourceType"] == "Condition"


def test_tc057_opening_a_non_existent_patients_resources_fails(auth_client: TestClient) -> None:
    timeline_response = auth_client.get("/patients/P-9999/timeline")

    assert timeline_response.status_code == 404, timeline_response.text


def test_tc058_deleting_a_patient_removes_it_from_worklist_and_timeline(
    auth_client: TestClient,
) -> None:
    bundle = _persona_bundle_with_condition("PERSONA-003")
    claims_content = _claims_csv("PERSONA-003", 1)

    _ingest_and_complete(
        auth_client,
        bundle,
        claims_content,
        persona="PERSONA-003",
        bundle_name="persona-PERSONA-003.json",
        claims_name="claims-PERSONA-003.csv",
    )

    patients_response = auth_client.get("/patients")
    assert patients_response.status_code == 200, patients_response.text
    patient = next(
        p for p in patients_response.json()["patients"] if p.get("personaId") == "PERSONA-003"
    )
    patient_id = patient["id"]

    score_response = auth_client.post(f"/patients/{patient_id}/score")
    assert score_response.status_code == 200, score_response.text

    before_worklist_response = auth_client.get("/worklist")
    assert before_worklist_response.status_code == 200, before_worklist_response.text
    before_body = before_worklist_response.json()
    assert any(row["patientId"] == patient_id for row in before_body["rows"]) or any(
        row["patientId"] == patient_id for row in before_body["insufficientHistory"]
    )

    delete_response = auth_client.delete(f"/patients/{patient_id}")
    assert delete_response.status_code in (200, 204), delete_response.text

    patients_after_response = auth_client.get("/patients")
    assert patients_after_response.status_code == 200, patients_after_response.text
    assert all(
        p.get("personaId") != "PERSONA-003" for p in patients_after_response.json()["patients"]
    )

    after_worklist_response = auth_client.get("/worklist")
    assert after_worklist_response.status_code == 200, after_worklist_response.text
    after_body = after_worklist_response.json()
    assert all(row["patientId"] != patient_id for row in after_body["rows"])
    assert all(row["patientId"] != patient_id for row in after_body["insufficientHistory"])

    timeline_response = auth_client.get(f"/patients/{patient_id}/timeline")
    assert timeline_response.status_code == 404, timeline_response.text


def test_tc060_deleting_a_non_existent_patient_fails(auth_client: TestClient) -> None:
    delete_response = auth_client.delete("/patients/P-9999")

    assert delete_response.status_code == 404, delete_response.text
