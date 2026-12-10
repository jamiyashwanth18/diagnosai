"""Integration coverage for US-014: rules-plus-model risk tier.

Calls POST /patients/{id}/score to verify the returned tier is exactly one of the
allowed values (AC-033), that re-scoring unchanged data (and recording a clinician
decision) never changes the result, proving the static model is used for inference
only (AC-034), and that the case summary lists the ASAS/SPARTAN criteria met and
missing for a scored patient, and shows none for an unscored one (AC-035).
"""

import json

from fastapi.testclient import TestClient

_CREDENTIAL_ENV_VAR = "LLM_API_KEY"

_ALLOWED_TIERS = {"High", "Moderate", "Low", "Insufficient history"}


def _entry(resource: dict) -> dict:
    return {"resource": resource}


def _claims_csv(persona: str, lines: int = 1) -> str:
    header = "claim_id,service_date,code,amount\n"
    rows = "\n".join(f"{persona}-claim-{i},2022-0{i}-01,R51,100.00" for i in range(1, lines + 1))
    return header + rows + "\n"


def _rich_bundle(persona: str) -> dict:
    """A persona with inflammatory back pain findings reachable from several resources,
    giving the engine enough history to judge."""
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
                    "resourceType": "Condition",
                    "id": f"{persona}-condition-1",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "Ankylosing spondylitis"},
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
                    "resourceType": "DocumentReference",
                    "id": f"{persona}-DOC-1",
                    "status": "current",
                    "subject": {"reference": patient_ref},
                    "description": "Patient reports inflammatory back pain, improved with NSAIDs",
                    "content": [{"attachment": {"title": "Clinical note"}}],
                }
            ),
        ],
    }


def _sparse_bundle(persona: str) -> dict:
    """A persona with only one encounter and no diagnostic reports: too little
    reachable history for the engine to judge."""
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


def _simple_bundle(persona: str) -> dict:
    """A minimal persona, enough to ingest and intake, with no specific clinical slant."""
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
    }


def _fake_call_llm(text: str) -> list[str]:
    """Stand in for the live LLM call: these tests exercise the scoring pipeline's
    wiring, not a live model, the way the US-025 integration tests do."""
    hits = []
    lowered = text.lower()
    if "sacroiliit" in lowered:
        hits.append("Sacroiliitis wording noted")
    if "inflammatory back pain" in lowered:
        hits.append("Inflammatory back pain reported")
    return hits


def _ingest(
    auth_client: TestClient,
    persona: str,
    bundle: dict,
    claims_content: str,
    bundle_name: str,
    claims_name: str,
) -> str:
    """Ingests a persona bundle and claims file and returns the resulting patient id."""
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


def _submit_intake(auth_client: TestClient, patient_id: str, answers: dict) -> None:
    response = auth_client.post(f"/patients/{patient_id}/intake", json=answers)
    assert response.status_code == 200, response.text
    assert response.json()["saved"] is True


def _score(auth_client: TestClient, patient_id: str, monkeypatch) -> dict:
    monkeypatch.setenv(_CREDENTIAL_ENV_VAR, "api-key-DEMO-123")
    monkeypatch.setattr("app.services._call_llm", _fake_call_llm)
    response = auth_client.post(f"/patients/{patient_id}/score")
    assert response.status_code == 200, response.text
    return response.json()


def _case_summary(auth_client: TestClient, patient_id: str) -> dict:
    response = auth_client.get(f"/patients/{patient_id}/case-summary")
    assert response.status_code == 200, response.text
    return response.json()


_RICH_POSITIVE_ANSWERS = {
    "stiffness": "Yes, worse after rest, inflammatory pattern",
    "nightPain": "Wakes me at night",
    "nsaidResponse": "Improves with NSAIDs",
    "familyHistory": "Father diagnosed with ankylosing spondylitis",
    "bodyMap": "Lower back and sacroiliac region marked",
}

_SPARSE_ANSWERS = {
    "stiffness": "No",
    "nightPain": "No",
    "nsaidResponse": "Don't know",
    "familyHistory": "Don't know",
    "bodyMap": "No region selected",
}


def test_tc116_scoring_a_fully_intaken_patient_returns_exactly_one_tier(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "PID-ASAS-07"
    patient_id = _ingest(
        auth_client,
        persona,
        _rich_bundle(persona),
        _claims_csv(persona, lines=3),
        "alex-bundle.json",
        "alex-claims.csv",
    )
    _submit_intake(auth_client, patient_id, _RICH_POSITIVE_ANSWERS)

    score_result = _score(auth_client, patient_id, monkeypatch)
    assert score_result.get("triggered", True) is True

    summary = _case_summary(auth_client, patient_id)
    tier = summary["tier"]
    assert tier is not None
    assert isinstance(tier, str)
    assert tier in _ALLOWED_TIERS, f"unexpected tier {tier!r}, allowed: {_ALLOWED_TIERS}"


def test_tc118_scoring_a_patient_with_sparse_history_returns_insufficient_history(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "PID-SPARSE-02"
    patient_id = _ingest(
        auth_client,
        persona,
        _sparse_bundle(persona),
        _claims_csv(persona, lines=1),
        "jordan-bundle.json",
        "jordan-claims.csv",
    )
    _submit_intake(auth_client, patient_id, _SPARSE_ANSWERS)

    _score(auth_client, patient_id, monkeypatch)

    summary = _case_summary(auth_client, patient_id)
    assert summary["tier"] == "Insufficient history"


def test_tc120_rescoring_the_same_unchanged_patient_gives_an_identical_result(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "PID-ASAS-07"
    patient_id = _ingest(
        auth_client,
        persona,
        _rich_bundle(persona),
        _claims_csv(persona, lines=3),
        "alex-bundle.json",
        "alex-claims.csv",
    )
    _submit_intake(auth_client, patient_id, _RICH_POSITIVE_ANSWERS)

    _score(auth_client, patient_id, monkeypatch)
    result_1 = _case_summary(auth_client, patient_id)

    _score(auth_client, patient_id, monkeypatch)
    result_2 = _case_summary(auth_client, patient_id)

    assert result_2["tier"] == result_1["tier"]
    assert result_2["criteria"] == result_1["criteria"]


def test_tc121_recording_a_decision_does_not_change_a_prior_score_on_re_run(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "PID-ASAS-09"
    patient_id = _ingest(
        auth_client,
        persona,
        _rich_bundle(persona),
        _claims_csv(persona, lines=3),
        "casey-bundle.json",
        "casey-claims.csv",
    )
    _submit_intake(auth_client, patient_id, _RICH_POSITIVE_ANSWERS)

    _score(auth_client, patient_id, monkeypatch)
    result_1 = _case_summary(auth_client, patient_id)

    decision_response = auth_client.post(
        f"/patients/{patient_id}/decision",
        json={
            "decision": "disagree",
            "reason": "Clinical exam does not support this tier",
        },
    )
    assert decision_response.status_code == 200, decision_response.text

    _score(auth_client, patient_id, monkeypatch)
    result_2 = _case_summary(auth_client, patient_id)

    assert result_2["tier"] == result_1["tier"]


def test_tc123_case_summary_lists_criteria_met_and_missing_for_a_scored_patient(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "PID-ASAS-07"
    patient_id = _ingest(
        auth_client,
        persona,
        _rich_bundle(persona),
        _claims_csv(persona, lines=3),
        "alex-bundle.json",
        "alex-claims.csv",
    )
    _submit_intake(auth_client, patient_id, _RICH_POSITIVE_ANSWERS)
    _score(auth_client, patient_id, monkeypatch)

    summary = _case_summary(auth_client, patient_id)
    criteria = summary["criteria"]
    assert criteria, "expected at least one ASAS/SPARTAN criterion in the case summary"

    met = [c for c in criteria if c["met"] is True]
    missing = [c for c in criteria if c["met"] is False]
    assert met, f"expected at least one criterion met, got {criteria}"
    assert missing, f"expected at least one criterion missing, got {criteria}"

    met_names = {c["criterion"] for c in met}
    missing_names = {c["criterion"] for c in missing}
    assert met_names.isdisjoint(missing_names)


def test_tc125_case_summary_before_scoring_has_no_criteria_to_show(
    auth_client: TestClient,
) -> None:
    persona = "PID-ASAS-11"
    patient_id = _ingest(
        auth_client,
        persona,
        _simple_bundle(persona),
        _claims_csv(persona, lines=1),
        "riley-bundle.json",
        "riley-claims.csv",
    )
    _submit_intake(auth_client, patient_id, _RICH_POSITIVE_ANSWERS)

    summary = _case_summary(auth_client, patient_id)
    assert summary["tier"] is None
    assert summary["criteria"] == []
