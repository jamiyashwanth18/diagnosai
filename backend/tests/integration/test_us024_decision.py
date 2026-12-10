"""Integration coverage for US-024: decision capture.

Calls POST /patients/{id}/decision to verify a clinician's decision (agree, disagree or
need more info) and its reason are stored against the case (AC-058), and GET
/patients/{id}/decision to verify a previously recorded decision and reason are shown
when the case is reopened (AC-059).

The DecisionRequest contract (frontend/src/api/openapi.json) takes `decision` as one of
the enum values "agree", "disagree" or "need_more_info" and a required `reason` string;
the DecisionResponse contract returns `decision`, `reason` and `createdAt` only.
"""

import json

from fastapi.testclient import TestClient


def _entry(resource: dict) -> dict:
    return {"resource": resource}


def _claims_csv(persona: str) -> str:
    header = "claim_id,service_date,code,amount\n"
    row = f"{persona}-claim-1,2022-01-01,R51,100.00\n"
    return header + row


def _patient_resource(persona: str) -> dict:
    return {
        "resourceType": "Patient",
        "id": f"{persona}-patient",
        "identifier": [{"system": "urn:persona", "value": persona}],
    }


def _minimal_bundle(persona: str) -> dict:
    """A reachable record for `persona`: enough for the patient to exist and have a
    case summary, matching the minimal fixtures of the other case-summary tests."""
    patient_ref = f"Patient/{persona}-patient"
    return {
        "resourceType": "Bundle",
        "type": "collection",
        "entry": [
            _entry(_patient_resource(persona)),
            _entry(
                {
                    "resourceType": "Encounter",
                    "id": f"{persona}-encounter-1",
                    "status": "finished",
                    "subject": {"reference": patient_ref},
                }
            ),
            _entry(
                {
                    "resourceType": "Encounter",
                    "id": f"{persona}-encounter-2",
                    "status": "finished",
                    "subject": {"reference": patient_ref},
                }
            ),
        ],
    }


def _ingest(auth_client: TestClient, persona: str) -> str:
    response = auth_client.post(
        "/ingest",
        data={"persona": persona},
        files={
            "bundle": (
                f"{persona}-bundle.json",
                json.dumps(_minimal_bundle(persona)),
                "application/json",
            ),
            "claims": (f"{persona}-claims.csv", _claims_csv(persona), "text/csv"),
        },
    )
    assert response.status_code == 202, response.text
    return response.json()["jobId"]


def _await_ingest(auth_client: TestClient, job_id: str) -> None:
    status_response = auth_client.get(f"/ingest/{job_id}")
    assert status_response.status_code == 200, status_response.text
    assert status_response.json()["status"] == "completed", status_response.text


def _patient_id_for(auth_client: TestClient, persona: str) -> str:
    patients_response = auth_client.get("/patients")
    assert patients_response.status_code == 200, patients_response.text
    patient = next(p for p in patients_response.json()["patients"] if p.get("personaId") == persona)
    return patient["id"]


def _ingest_and_wait(auth_client: TestClient, persona: str) -> str:
    job_id = _ingest(auth_client, persona)
    _await_ingest(auth_client, job_id)
    return _patient_id_for(auth_client, persona)


def test_tc181_record_a_decision_with_a_reason_for_a_case(auth_client: TestClient) -> None:
    persona = "P-4101"
    patient_id = _ingest_and_wait(auth_client, persona)
    reason = "Meets ASAS criteria with clear sacroiliitis evidence"

    response = auth_client.post(
        f"/patients/{patient_id}/decision",
        json={"decision": "agree", "reason": reason},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["decision"] == "agree", (
        f"expected the response to confirm the decision was stored, got {body}"
    )
    assert body["reason"] == reason, (
        f"expected the response to confirm the reason was stored, got {body}"
    )

    get_response = auth_client.get(f"/patients/{patient_id}/decision")
    assert get_response.status_code == 200, get_response.text
    stored = get_response.json()
    assert stored["decision"] == "agree", stored
    assert stored["reason"] == reason, stored


def test_tc182_reject_a_decision_submitted_without_a_reason(auth_client: TestClient) -> None:
    persona = "P-4102"
    patient_id = _ingest_and_wait(auth_client, persona)

    response = auth_client.post(
        f"/patients/{patient_id}/decision",
        json={"decision": "disagree", "reason": ""},
    )

    assert response.status_code == 400, response.text

    get_response = auth_client.get(f"/patients/{patient_id}/decision")
    assert get_response.status_code == 200, get_response.text
    stored = get_response.json()
    assert stored["decision"] is None, f"expected no decision stored for P-4102, got {stored}"


def test_tc183_reject_an_unrecognised_decision_value(auth_client: TestClient) -> None:
    persona = "P-4103"
    patient_id = _ingest_and_wait(auth_client, persona)

    response = auth_client.post(
        f"/patients/{patient_id}/decision",
        json={"decision": "Maybe", "reason": "Not sure yet"},
    )

    assert response.status_code == 422, response.text

    get_response = auth_client.get(f"/patients/{patient_id}/decision")
    assert get_response.status_code == 200, get_response.text
    stored = get_response.json()
    assert stored["decision"] is None, f"expected no decision stored for P-4103, got {stored}"


def test_tc184_reject_decision_recording_without_authentication(
    auth_client: TestClient, client: TestClient
) -> None:
    persona = "P-4104"
    patient_id = _ingest_and_wait(auth_client, persona)

    response = client.post(
        f"/patients/{patient_id}/decision",
        json={"decision": "agree", "reason": "Clear evidence"},
    )

    assert response.status_code == 401, response.text

    get_response = auth_client.get(f"/patients/{patient_id}/decision")
    assert get_response.status_code == 200, get_response.text
    stored = get_response.json()
    assert stored["decision"] is None, f"expected no decision stored for P-4104, got {stored}"


def test_tc187_retrieve_a_previously_recorded_decision(auth_client: TestClient) -> None:
    persona = "P-4101"
    patient_id = _ingest_and_wait(auth_client, persona)
    reason = "Meets ASAS criteria with clear sacroiliitis evidence"
    post_response = auth_client.post(
        f"/patients/{patient_id}/decision",
        json={"decision": "agree", "reason": reason},
    )
    assert post_response.status_code == 200, post_response.text

    response = auth_client.get(f"/patients/{patient_id}/decision")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["decision"] == "agree", body
    assert body["reason"] == reason, body
    assert body["createdAt"], f"expected createdAt to be set, got {body}"


def test_tc188_retrieve_decision_status_when_none_has_been_recorded(
    auth_client: TestClient,
) -> None:
    persona = "P-4107"
    patient_id = _ingest_and_wait(auth_client, persona)

    response = auth_client.get(f"/patients/{patient_id}/decision")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["decision"] is None, f"expected no decision recorded for P-4107, got {body}"
    assert body["reason"] is None, f"expected no reason recorded for P-4107, got {body}"
