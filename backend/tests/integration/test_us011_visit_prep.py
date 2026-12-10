"""Integration coverage for US-011: plain-language visit-prep sheet.

Exercises GET /patients/{id}/visit-prep: once intake is complete it must return a
plain-language timeline summary, patterns worth raising and suggested questions
(AC-028); before intake is complete it must show no patterns or questions (AC-028);
and at every stage -- after scoring, and after a post-workup update -- it must never
contain a risk score, a risk tier label or a named likely disease (AC-029, NFR-009).

The test cases name personas (Luis/P-2301, Maria/P-2410) and source file names
(luis-bundle.json, luis-claims.csv, maria-bundle.json, maria-claims.csv); the ingest
endpoint itself hands back the patient id used for every later call, as every other
integration test in this suite does, so persona ids below are carried as the ingest's
`persona` field and the returned id is used for intake, scoring, workup-outcome and
visit-prep.
"""

import json

from fastapi.testclient import TestClient

_CREDENTIAL_ENV_VAR = "LLM_API_KEY"

_FORBIDDEN_TERMS = (
    "risk score",
    "risk tier",
    "tier",
    "high",
    "medium",
    "low",
    "ankylosing spondylitis",
    "axspa",
    "spondylitis",
    "likely disease",
)

_LUIS_ANSWERS = {
    "stiffness": "More than 30 minutes in the morning",
    "nightPain": "Yes, wakes at night",
    "nsaidResponse": "Improves with NSAIDs",
    "familyHistory": "Father has ankylosing spondylitis",
    "bodyMap": "Lower back and hips marked",
}


def _entry(resource: dict) -> dict:
    return {"resource": resource}


def _bundle(persona: str, filename: str) -> dict:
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
            )
        ],
        "id": filename,
    }


def _claims_csv(persona: str) -> str:
    header = "claim_id,service_date,code,amount\n"
    return (
        header
        + f"{persona}-claim-1,2022-01-01,R51,100.00\n"
        + f"{persona}-claim-2,2022-06-15,R52,80.00\n"
    )


def _ingest(auth_client: TestClient, persona: str, bundle_name: str, claims_name: str) -> str:
    """Ingests a persona bundle and claims file, returning the resulting patient id."""
    response = auth_client.post(
        "/ingest",
        data={"persona": persona},
        files={
            "bundle": (bundle_name, json.dumps(_bundle(persona, bundle_name)), "application/json"),
            "claims": (claims_name, _claims_csv(persona), "text/csv"),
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


def _assert_no_risk_or_disease(text: str) -> None:
    lowered = text.lower()
    for term in _FORBIDDEN_TERMS:
        assert term not in lowered, f"found forbidden term {term!r} in {text}"


def test_tc103_visit_prep_sheet_returns_plain_language_timeline_patterns_and_questions_after_intake(
    auth_client: TestClient,
) -> None:
    patient_id = _ingest(auth_client, "P-2301", "luis-bundle.json", "luis-claims.csv")

    intake_response = auth_client.post(
        f"/patients/{patient_id}/intake",
        json=_LUIS_ANSWERS,
    )
    assert intake_response.status_code in (200, 201), intake_response.text

    visit_prep_response = auth_client.get(f"/patients/{patient_id}/visit-prep")
    assert visit_prep_response.status_code == 200, visit_prep_response.text
    sheet = visit_prep_response.json()

    assert sheet.get("timeline") or sheet.get("plainLanguageTimeline") or sheet.get("summary")
    patterns = sheet.get("patterns") or sheet.get("patternsWorthRaising")
    questions = sheet.get("questions") or sheet.get("suggestedQuestions")
    assert patterns, "expected at least one pattern worth raising"
    assert questions, "expected at least one suggested question"

    repeat_response = auth_client.get(f"/patients/{patient_id}/visit-prep")
    assert repeat_response.status_code == 200, repeat_response.text
    assert repeat_response.json() == sheet


def test_tc105_visit_prep_sheet_requested_before_intake_is_complete(
    auth_client: TestClient,
) -> None:
    patient_id = _ingest(auth_client, "P-2410", "maria-bundle.json", "maria-claims.csv")

    visit_prep_response = auth_client.get(f"/patients/{patient_id}/visit-prep")
    assert visit_prep_response.status_code == 200, visit_prep_response.text
    sheet = visit_prep_response.json()

    intake_complete = sheet.get("intakeComplete")
    if intake_complete is not None:
        assert intake_complete is False

    patterns = sheet.get("patterns") or sheet.get("patternsWorthRaising") or []
    questions = sheet.get("questions") or sheet.get("suggestedQuestions") or []
    assert patterns == []
    assert questions == []


def test_tc106_visit_prep_sheet_excludes_risk_score_tier_and_disease_after_scoring(
    auth_client: TestClient, monkeypatch
) -> None:
    patient_id = _ingest(auth_client, "P-2301", "luis-bundle.json", "luis-claims.csv")

    intake_response = auth_client.post(
        f"/patients/{patient_id}/intake",
        json=_LUIS_ANSWERS,
    )
    assert intake_response.status_code in (200, 201), intake_response.text

    monkeypatch.setenv(_CREDENTIAL_ENV_VAR, "api-key-DEMO-123")
    monkeypatch.setattr(
        "app.services._call_llm",
        lambda text: ["Sacroiliitis wording noted"] if "sacroiliit" in text.lower() else [],
        raising=False,
    )
    score_response = auth_client.post(f"/patients/{patient_id}/score")
    assert score_response.status_code == 200, score_response.text

    visit_prep_response = auth_client.get(f"/patients/{patient_id}/visit-prep")
    assert visit_prep_response.status_code == 200, visit_prep_response.text
    sheet = visit_prep_response.json()

    patterns = sheet.get("patterns") or sheet.get("patternsWorthRaising")
    questions = sheet.get("questions") or sheet.get("suggestedQuestions")
    assert patterns, "expected at least one pattern worth raising"
    assert questions, "expected at least one suggested question"
    _assert_no_risk_or_disease(visit_prep_response.text)


def test_tc108_post_workup_visit_prep_update_still_excludes_risk_score_tier_and_disease(
    auth_client: TestClient, monkeypatch
) -> None:
    patient_id = _ingest(auth_client, "P-2301", "luis-bundle.json", "luis-claims.csv")

    intake_response = auth_client.post(
        f"/patients/{patient_id}/intake",
        json=_LUIS_ANSWERS,
    )
    assert intake_response.status_code in (200, 201), intake_response.text

    monkeypatch.setenv(_CREDENTIAL_ENV_VAR, "api-key-DEMO-123")
    monkeypatch.setattr(
        "app.services._call_llm",
        lambda text: ["Sacroiliitis wording noted"] if "sacroiliit" in text.lower() else [],
        raising=False,
    )
    score_response = auth_client.post(f"/patients/{patient_id}/score")
    assert score_response.status_code == 200, score_response.text

    outcome_response = auth_client.post(
        f"/patients/{patient_id}/workup-outcome",
        json={"HLA_B27": "negative", "CRP": "negative", "MRI": "negative"},
    )
    assert outcome_response.status_code == 200, outcome_response.text

    visit_prep_response = auth_client.get(f"/patients/{patient_id}/visit-prep")
    assert visit_prep_response.status_code == 200, visit_prep_response.text
    _assert_no_risk_or_disease(visit_prep_response.text)
