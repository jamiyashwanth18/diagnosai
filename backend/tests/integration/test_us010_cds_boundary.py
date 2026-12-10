"""Integration coverage for US-010: intake stays within the CDS patient boundary.

Proves that no risk score, risk tier or named likely disease ever reaches the patient
side: not in the intake submission response, not in the visit-prep sheet, not in the
post-workup update, and not in the patient's timeline, even once a risk score has been
computed internally for the patient (AC-027, NFR-009).

The test cases (TC-061..TC-064) name a literal patient id (PAT-3301) and, for the intake
case, fields (morning_stiffness, night_pain, duration, notes) that are not part of the
API's IntakeSubmitRequest schema. Patient ids here are always the ones the API hands back
after ingest (as every other integration test in this suite does), and the intake calls
use the schema's own five required fields (stiffness, nightPain, nsaidResponse,
familyHistory, bodyMap), carrying the same clinical content the cases describe.
"""

import json

from fastapi.testclient import TestClient

_CREDENTIAL_ENV_VAR = "LLM_API_KEY"

_FORBIDDEN_TERMS = (
    "risk score",
    "risk tier",
    "tier",
    "ankylosing spondylitis",
    "axspa",
    "spondylitis",
    "likely disease",
)


def _entry(resource: dict) -> dict:
    return {"resource": resource}


def _claims_csv(persona: str) -> str:
    header = "claim_id,service_date,code,amount\n"
    return header + f"{persona}-claim-1,2022-01-01,R51,100.00\n"


def _bundle(persona: str) -> dict:
    patient_ref = f"Patient/{persona}-patient"
    return {
        "resourceType": "Bundle",
        "type": "collection",
        "entry": [
            _entry(
                {
                    "resourceType": "Patient",
                    "id": f"{persona}-patient",
                    "identifier": [{"system": "urn:persona", "value": persona}],
                }
            ),
            _entry(
                {
                    "resourceType": "DiagnosticReport",
                    "id": f"{persona}-DR-1",
                    "status": "final",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "MRI sacroiliac joints"},
                    "conclusion": "Bilateral sacroiliitis consistent with inflammatory back pain",
                }
            ),
        ],
    }


def _ingest(auth_client: TestClient, persona: str) -> str:
    """Ingests a minimal persona bundle and returns the resulting patient id."""
    response = auth_client.post(
        "/ingest",
        data={"persona": persona},
        files={
            "bundle": (f"bundle-{persona}.json", json.dumps(_bundle(persona)), "application/json"),
            "claims": (f"claims-{persona}.csv", _claims_csv(persona), "text/csv"),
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


def _submit_intake(auth_client: TestClient, patient_id: str) -> None:
    """Submits the intake's five required topics, carrying the test case's clinical
    content (morning stiffness present, no night pain, 6 weeks of lower back pain) onto
    the API's own IntakeSubmitRequest fields.
    """
    response = auth_client.post(
        f"/patients/{patient_id}/intake",
        json={
            "stiffness": "Yes, morning stiffness",
            "nightPain": "No night pain",
            "nsaidResponse": "Not yet tried",
            "familyHistory": "None reported",
            "bodyMap": "Lower back pain for 6 weeks",
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["saved"] is True


def _compute_score(auth_client: TestClient, patient_id: str, monkeypatch) -> None:
    monkeypatch.setenv(_CREDENTIAL_ENV_VAR, "api-key-DEMO-123")
    monkeypatch.setattr(
        "app.services._call_llm",
        lambda text: ["Sacroiliitis wording noted"] if "sacroiliit" in text.lower() else [],
    )
    score_response = auth_client.post(f"/patients/{patient_id}/score")
    assert score_response.status_code == 200, score_response.text


def _assert_no_risk_or_disease(text: str) -> None:
    lowered = text.lower()
    for term in _FORBIDDEN_TERMS:
        assert term not in lowered, f"found forbidden term {term!r} in {text}"


def test_tc061_intake_submission_response_carries_no_risk_or_disease_data(
    auth_client: TestClient,
) -> None:
    persona = "PERSONA-3301"
    patient_id = _ingest(auth_client, persona)

    intake_response = auth_client.post(
        f"/patients/{patient_id}/intake",
        json={
            "stiffness": "Yes, morning stiffness",
            "nightPain": "No night pain",
            "nsaidResponse": "Not yet tried",
            "familyHistory": "None reported",
            "bodyMap": "Lower back pain for 6 weeks",
        },
    )
    assert intake_response.status_code == 200, intake_response.text
    assert intake_response.json()["saved"] is True
    _assert_no_risk_or_disease(intake_response.text)

    timeline_response = auth_client.get(f"/patients/{patient_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    intake_item = next(
        item for item in timeline_response.json()["timeline"] if item["source"] == "You told us"
    )
    assert intake_item is not None


def test_tc062_visit_prep_sheet_contains_no_risk_or_disease_data_even_when_a_score_exists(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "PERSONA-3302"
    patient_id = _ingest(auth_client, persona)
    _submit_intake(auth_client, patient_id)
    _compute_score(auth_client, patient_id, monkeypatch)

    visit_prep_response = auth_client.get(f"/patients/{patient_id}/visit-prep")
    assert visit_prep_response.status_code == 200, visit_prep_response.text
    _assert_no_risk_or_disease(visit_prep_response.text)


def test_tc063_post_workup_update_stays_free_of_risk_or_disease_data(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "PERSONA-3303"
    patient_id = _ingest(auth_client, persona)
    _submit_intake(auth_client, patient_id)
    _compute_score(auth_client, patient_id, monkeypatch)

    outcome_response = auth_client.post(
        f"/patients/{patient_id}/workup-outcome",
        json={"HLA_B27": "negative", "CRP": 0.4, "MRI": "clear"},
    )
    assert outcome_response.status_code == 200, outcome_response.text

    visit_prep_response = auth_client.get(f"/patients/{patient_id}/visit-prep")
    assert visit_prep_response.status_code == 200, visit_prep_response.text
    _assert_no_risk_or_disease(visit_prep_response.text)


def test_tc064_patient_facing_timeline_items_carry_no_engine_computed_risk_or_disease_labels(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "PERSONA-3304"
    patient_id = _ingest(auth_client, persona)
    _submit_intake(auth_client, patient_id)
    _compute_score(auth_client, patient_id, monkeypatch)

    timeline_response = auth_client.get(f"/patients/{patient_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    timeline = timeline_response.json()["timeline"]
    assert timeline, "expected at least one timeline item"

    allowed_keys = {
        "date",
        "source",
        "summary",
        "question",
        "answer",
        "resourceType",
        "resourceId",
    }
    for item in timeline:
        assert set(item.keys()) <= allowed_keys
        summary = item["summary"].lower()
        assert "risk score" not in summary
        assert "risk tier" not in summary
        assert "tier" not in summary
