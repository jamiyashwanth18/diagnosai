"""Integration coverage for US-015: evidence for and against with conflicting labels.

Covers requesting a source record for a scored patient with an invalid resource id,
confirming the API fails clearly rather than returning unrelated or partial data
(AC-038).
"""

import json

from fastapi.testclient import TestClient


def _patient_resource(persona: str) -> dict:
    return {
        "resourceType": "Patient",
        "id": f"{persona}-patient",
        "identifier": [{"system": "urn:persona", "value": persona}],
    }


def _condition_resource(persona: str, resource_id: str) -> dict:
    return {
        "resourceType": "Condition",
        "id": resource_id,
        "subject": {"reference": f"Patient/{persona}-patient"},
        "code": {"text": "Ankylosing spondylitis"},
    }


def _bundle(persona: str, resources: list[dict]) -> dict:
    entries = [{"resource": _patient_resource(persona)}]
    entries.extend({"resource": r} for r in resources)
    return {"resourceType": "Bundle", "type": "collection", "entry": entries}


def _claims_csv(persona: str, lines: int = 1) -> str:
    header = "claim_id,service_date,code,amount\n"
    rows = "\n".join(f"{persona}-claim-{i},2022-0{i}-01,R51,100.00" for i in range(1, lines + 1))
    return header + rows + "\n"


def _ingest_and_complete(
    auth_client: TestClient,
    persona: str,
    bundle: dict,
    claims_content: str,
    bundle_name: str,
    claims_name: str,
) -> str:
    response = auth_client.post(
        "/ingest",
        data={"persona": persona},
        files={
            "bundle": (bundle_name, json.dumps(bundle), "application/json"),
            "claims": (claims_name, claims_content, "text/csv"),
        },
    )
    assert response.status_code == 202, response.text
    job_id = response.json()["jobId"]
    status_response = auth_client.get(f"/ingest/{job_id}")
    assert status_response.status_code == 200, status_response.text
    assert status_response.json()["status"] == "completed"

    patients_response = auth_client.get("/patients")
    assert patients_response.status_code == 200, patients_response.text
    patient = next(p for p in patients_response.json()["patients"] if p.get("personaId") == persona)
    return patient["id"]


def test_tc158_request_for_a_non_existent_source_record_is_rejected_clearly(
    auth_client: TestClient,
) -> None:
    persona = "P-3301"
    bundle = _bundle(persona, [_condition_resource(persona, "R-3301-1")])
    claims_content = _claims_csv(persona)

    patient_id = _ingest_and_complete(
        auth_client,
        persona,
        bundle,
        claims_content,
        "taylor-fhir.json",
        "taylor-claims.csv",
    )

    score_response = auth_client.post(f"/patients/{patient_id}/score")
    assert score_response.status_code == 200, score_response.text

    resource_response = auth_client.get(f"/patients/{patient_id}/resources/NOPE-0000")

    assert resource_response.status_code == 404, resource_response.text
