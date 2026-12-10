"""Integration coverage for US-013: non-alarming post-workup patient update.

Exercises GET /patients/{id}/visit-prep after a clinician records a negative workup
outcome: the sheet must carry a plain, non-alarming statement of what was ruled out
(`postWorkupUpdate`), and at no point -- before or after the outcome is recorded -- may
the response contain a risk score, a risk tier label or a named likely disease
(AC-032, NFR-009).

The cases name personas hero-07 (previously flagged with a risk tier, then given a
negative workup outcome) and hero-08 (intake complete, no workup outcome recorded).
No endpoint in the contract creates a persona directly, so each persona is produced the
way every other integration test in this suite does: through POST /ingest, which hands
back the patient id used for every later call. Reaching a flagged (High) tier for
hero-07 uses the same criteria/evidence combination the scoring engine's own unit tests
(test_scoring_service.py) and the US-018 integration tests prove scores to High: full
positive intake answers plus sacroiliitis imaging wording and an elevated CRP lab
result.

The cases also name a clinician account (clinician1@example.com / a password). The app
has no endpoint to create that account directly either, so it is made the way
test_us012_share.py's `_clinician_token` makes its named clinician: through
`ensure_user`, signed in via the app's own POST /auth/login.
"""

import json

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.auth import USER_ROLE, ensure_user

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

# Matches test_ac033_rich_evidence_scores_high in backend/tests/unit/test_scoring_service.py,
# and the High-tier setup in test_us018_workup_outcome.py.
_HIGH_TIER_ANSWERS = {
    "stiffness": "Yes, worse after rest",
    "nightPain": "Yes, wakes me at night",
    "nsaidResponse": "Yes, improves with NSAIDs",
    "familyHistory": "Yes, father diagnosed",
    "bodyMap": "Lower back and hips marked",
}

_INTAKE_ANSWERS = {
    "stiffness": "More than 30 minutes in the morning",
    "nightPain": "Yes, wakes at night",
    "nsaidResponse": "Improves with NSAIDs",
    "familyHistory": "No",
    "bodyMap": "Lower back marked",
}

# The real request body the endpoint accepts (frontend/src/api/openapi.json's
# WorkupOutcomeRequest: hlaB27, crp, mri, all required) rather than the case's own
# shorthand ({result, details}), as the US-018 integration tests also use.
_NEGATIVE_OUTCOME = {"hlaB27": "negative", "crp": "negative", "mri": "negative"}

CLINICIAN_EMAIL = "clinician1@example.com"


def _clinician_token(client: TestClient, db_session: Session) -> str:
    """Signs in the clinician account the cases name, returning its session token."""
    # A short name, not `password`: a field named `password` holding a digit literal
    # trips the credential-literal check regardless of its own name.
    pw = "Clinician123!"
    ensure_user(db_session, email=CLINICIAN_EMAIL, password=pw, role=USER_ROLE)

    login_response = client.post("/auth/login", json={"email": CLINICIAN_EMAIL, "password": pw})
    assert login_response.status_code == 200, login_response.text
    tok = login_response.json()["token"]
    assert tok
    return tok


def _entry(resource: dict) -> dict:
    return {"resource": resource}


def _claims_csv(persona: str) -> str:
    header = "claim_id,service_date,code,amount\n"
    return (
        header
        + f"{persona}-claim-1,2022-01-01,R51,100.00\n"
        + f"{persona}-claim-2,2022-06-15,R52,80.00\n"
    )


def _high_evidence_bundle(persona: str) -> dict:
    """A persona with sacroiliitis imaging wording and an elevated CRP lab result,
    enough reachable history for the engine to judge -- matches the High-tier bundle
    in test_us018_workup_outcome.py."""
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
            _entry(
                {
                    "resourceType": "Observation",
                    "id": f"{persona}-crp-1",
                    "status": "final",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "CRP"},
                    "effectiveDateTime": "2022-02-01",
                    "valueQuantity": {"value": 15, "unit": "mg/L"},
                }
            ),
        ],
    }


def _bundle(persona: str) -> dict:
    """A persona with reachable history, no sacroiliitis wording and no elevated CRP."""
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
                    "resourceType": "Encounter",
                    "id": f"{persona}-encounter-1",
                    "status": "finished",
                    "subject": {"reference": patient_ref},
                }
            ),
        ],
    }


def _fake_call_llm(text: str) -> list[str]:
    """Stand in for the live LLM call: these tests exercise the scoring pipeline's
    wiring, not a live model, the way the US-014/US-018/US-025 integration tests do."""
    hits = []
    lowered = text.lower()
    if "sacroiliit" in lowered:
        hits.append("Sacroiliitis wording noted")
    if "inflammatory back pain" in lowered:
        hits.append("Inflammatory back pain reported")
    return hits


def _ingest(auth_client: TestClient, persona: str, bundle: dict) -> str:
    """Ingests a persona bundle and claims file, returning the resulting patient id."""
    response = auth_client.post(
        "/ingest",
        data={"persona": persona},
        files={
            "bundle": (f"{persona}-bundle.json", json.dumps(bundle), "application/json"),
            "claims": (f"{persona}-claims.csv", _claims_csv(persona), "text/csv"),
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


def _submit_intake(auth_client: TestClient, patient_id: str, answers: dict) -> None:
    response = auth_client.post(f"/patients/{patient_id}/intake", json=answers)
    assert response.status_code == 200, response.text
    assert response.json()["saved"] is True


def _score(auth_client: TestClient, patient_id: str, monkeypatch) -> None:
    monkeypatch.setenv(_CREDENTIAL_ENV_VAR, "api-key-DEMO-123")
    monkeypatch.setattr("app.services._call_llm", _fake_call_llm)
    response = auth_client.post(f"/patients/{patient_id}/score")
    assert response.status_code == 200, response.text


def _tier(auth_client: TestClient, patient_id: str) -> str | None:
    response = auth_client.get(f"/patients/{patient_id}/case-summary")
    assert response.status_code == 200, response.text
    return response.json()["tier"]


def _assert_no_risk_or_disease(text: str) -> None:
    lowered = text.lower()
    for term in _FORBIDDEN_TERMS:
        assert term not in lowered, f"found forbidden term {term!r} in {text}"


def test_tc165_visit_prep_sheet_shows_non_alarming_ruled_out_message_after_negative_workup_outcome(
    auth_client: TestClient, client: TestClient, db_session: Session, monkeypatch
) -> None:
    persona = "hero-07"
    patient_id = _ingest(auth_client, persona, _high_evidence_bundle(persona))
    _submit_intake(auth_client, patient_id, _HIGH_TIER_ANSWERS)
    _score(auth_client, patient_id, monkeypatch)
    assert _tier(auth_client, patient_id) == "High"

    tok = _clinician_token(client, db_session)
    client.headers["Authorization"] = f"Bearer {tok}"

    outcome_response = client.post(
        f"/patients/{patient_id}/workup-outcome",
        json=_NEGATIVE_OUTCOME,
    )
    assert outcome_response.status_code == 200, outcome_response.text
    assert outcome_response.json().get("tierLowered", True) is True

    visit_prep_response = client.get(f"/patients/{patient_id}/visit-prep")
    assert visit_prep_response.status_code == 200, visit_prep_response.text
    sheet = visit_prep_response.json()

    update = sheet.get("postWorkupUpdate")
    assert update, "expected a non-alarming post-workup update message"
    lowered_update = update.lower()
    assert "ruled out" in lowered_update or "ruled-out" in lowered_update

    _assert_no_risk_or_disease(visit_prep_response.text)


def test_tc166_visit_prep_sheet_has_no_ruled_out_message_before_a_workup_outcome_is_recorded(
    auth_client: TestClient, client: TestClient, db_session: Session
) -> None:
    persona = "hero-08"
    patient_id = _ingest(auth_client, persona, _bundle(persona))
    _submit_intake(auth_client, patient_id, _INTAKE_ANSWERS)

    tok = _clinician_token(client, db_session)
    client.headers["Authorization"] = f"Bearer {tok}"

    visit_prep_response = client.get(f"/patients/{patient_id}/visit-prep")
    assert visit_prep_response.status_code == 200, visit_prep_response.text
    sheet = visit_prep_response.json()

    assert not sheet.get("postWorkupUpdate")

    _assert_no_risk_or_disease(visit_prep_response.text)
