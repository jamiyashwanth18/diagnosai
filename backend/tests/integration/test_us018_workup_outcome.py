"""Integration coverage for US-018: flagged-then-negative-workup outcome capture.

Calls POST /patients/{id}/workup-outcome to prove that recording a negative workup
(HLA-B27, CRP, MRI) for a previously flagged (High-tier) patient captures the outcome
and lowers the stored risk tier (AC-043), that an incomplete submission, an unknown
patient id, or a patient who is not currently flagged are all rejected without changing
anything, and that once the outcome is captured the visit-prep sheet reflects the
non-alarming ruled-out message rather than any risk score or tier (AC-044).

The test cases name personas (P-4001/Maria, P-4002/Carlos, P-4005/Tom); the ingest
endpoint hands back the patient id used for every later call, as every other
integration test in this suite does, so persona ids below are carried as the ingest's
`persona` field and the returned id is used for intake, scoring, workup-outcome and
case-summary/visit-prep. Reaching a High tier (Maria, Carlos) or a Low tier (Tom) uses
the same criteria/evidence combinations the scoring engine's own unit tests
(test_scoring_service.py) prove score to those exact tiers: full positive intake
answers plus sacroiliitis imaging wording and an elevated CRP lab result score High;
sparse intake answers with only the body map marked, and no such evidence, score Low.
"""

import json

from fastapi.testclient import TestClient

_CREDENTIAL_ENV_VAR = "LLM_API_KEY"

_ALLOWED_TIERS = {"High", "Moderate", "Low", "Insufficient history"}

# Matches test_ac033_rich_evidence_scores_high in backend/tests/unit/test_scoring_service.py.
_HIGH_TIER_ANSWERS = {
    "stiffness": "Yes, worse after rest",
    "nightPain": "Yes, wakes me at night",
    "nsaidResponse": "Yes, improves with NSAIDs",
    "familyHistory": "Yes, father diagnosed",
    "bodyMap": "Lower back and hips marked",
}

# Matches test_ac033_sparse_positive_evidence_scores_low in the same unit test module.
_LOW_TIER_ANSWERS = {
    "stiffness": "No",
    "nightPain": "No",
    "nsaidResponse": "Don't know",
    "familyHistory": "Don't know",
    "bodyMap": "Lower back marked",
}

_NEGATIVE_OUTCOME = {"hlaB27": "negative", "crp": "negative", "mri": "negative"}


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
    """A persona with sacroiliitis imaging wording (for the LLM-extracted signal) and
    an elevated CRP lab result, enough reachable history for the engine to judge."""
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


def _low_evidence_bundle(persona: str) -> dict:
    """A persona with reachable history but no sacroiliitis wording and no elevated
    CRP result."""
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
        ],
    }


def _fake_call_llm(text: str) -> list[str]:
    """Stand in for the live LLM call: these tests exercise the scoring pipeline's
    wiring, not a live model, the way the US-014/US-025 integration tests do."""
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


def _flagged_high_patient(auth_client: TestClient, persona: str, monkeypatch) -> str:
    """Ingests, intakes and scores a persona so its stored risk tier is High."""
    patient_id = _ingest(auth_client, persona, _high_evidence_bundle(persona))
    _submit_intake(auth_client, patient_id, _HIGH_TIER_ANSWERS)
    _score(auth_client, patient_id, monkeypatch)
    assert _tier(auth_client, patient_id) == "High"
    return patient_id


def test_tc109_recording_a_negative_workup_outcome_lowers_the_risk_tier(
    auth_client: TestClient, monkeypatch
) -> None:
    patient_id = _flagged_high_patient(auth_client, "P-4001", monkeypatch)

    outcome_response = auth_client.post(
        f"/patients/{patient_id}/workup-outcome",
        json=_NEGATIVE_OUTCOME,
    )
    assert outcome_response.status_code == 200, outcome_response.text
    outcome_body = outcome_response.json()
    assert outcome_body.get("tierLowered", True) is True

    new_tier = _tier(auth_client, patient_id)
    assert new_tier is not None
    assert new_tier in _ALLOWED_TIERS
    assert new_tier != "High", f"expected the tier to be lowered from High, got {new_tier!r}"


def test_tc110_submitting_an_incomplete_workup_outcome_is_rejected(
    auth_client: TestClient, monkeypatch
) -> None:
    patient_id = _flagged_high_patient(auth_client, "P-4002", monkeypatch)

    outcome_response = auth_client.post(
        f"/patients/{patient_id}/workup-outcome",
        json={"hlaB27": "negative", "crp": "negative"},
    )
    assert outcome_response.status_code == 422, outcome_response.text
    assert "mri" in outcome_response.text.lower()

    assert _tier(auth_client, patient_id) == "High"


def test_tc111_recording_an_outcome_for_a_non_existent_patient_is_rejected(
    auth_client: TestClient,
) -> None:
    outcome_response = auth_client.post(
        "/patients/P-9999/workup-outcome",
        json=_NEGATIVE_OUTCOME,
    )
    assert outcome_response.status_code == 404, outcome_response.text


def test_tc113_recording_an_outcome_for_a_non_flagged_patient_is_rejected(
    auth_client: TestClient, monkeypatch
) -> None:
    patient_id = _ingest(auth_client, "P-4005", _low_evidence_bundle("P-4005"))
    _submit_intake(auth_client, patient_id, _LOW_TIER_ANSWERS)
    _score(auth_client, patient_id, monkeypatch)
    assert _tier(auth_client, patient_id) == "Low"

    outcome_response = auth_client.post(
        f"/patients/{patient_id}/workup-outcome",
        json=_NEGATIVE_OUTCOME,
    )
    assert outcome_response.status_code == 409, outcome_response.text

    assert _tier(auth_client, patient_id) == "Low"


def test_tc114_visit_prep_reflects_the_non_alarming_ruled_out_message_after_outcome_capture(
    auth_client: TestClient, monkeypatch
) -> None:
    patient_id = _flagged_high_patient(auth_client, "P-4001", monkeypatch)

    outcome_response = auth_client.post(
        f"/patients/{patient_id}/workup-outcome",
        json=_NEGATIVE_OUTCOME,
    )
    assert outcome_response.status_code == 200, outcome_response.text

    visit_prep_response = auth_client.get(f"/patients/{patient_id}/visit-prep")
    assert visit_prep_response.status_code == 200, visit_prep_response.text
    sheet = visit_prep_response.json()

    update = sheet.get("postWorkupUpdate")
    assert update, "expected a non-alarming post-workup update message"
    lowered = update.lower()
    assert "ruled out" in lowered or "ruled-out" in lowered

    lowered_body = visit_prep_response.text.lower()
    assert "risk score" not in lowered_body
    assert "risk tier" not in lowered_body
    assert '"tier"' not in lowered_body

    repeat_response = auth_client.get(f"/patients/{patient_id}/visit-prep")
    assert repeat_response.status_code == 200, repeat_response.text
    assert repeat_response.json().get("postWorkupUpdate") == update
