"""Integration coverage for US-017: insufficient-history tier, never false reassurance.

Ingests the insufficient-history persona (hero-05), scores it, and proves the tier is
'Insufficient history' and never 'Low' (AC-041), that the worklist places it under its
own Insufficient history state and never under Low (AC-041), and that the case summary
carries a clear 'what we need' list naming the specific missing data (AC-042).
"""

import json

from fastapi.testclient import TestClient

_CREDENTIAL_ENV_VAR = "LLM_API_KEY"

_PERSONA = "hero-05"


def _entry(resource: dict) -> dict:
    return {"resource": resource}


def _claims_csv(persona: str, lines: int = 1) -> str:
    header = "claim_id,service_date,code,amount\n"
    rows = "\n".join(f"{persona}-claim-{i},2022-0{i}-01,R51,100.00" for i in range(1, lines + 1))
    return header + rows + "\n"


def _hero05_bundle(persona: str) -> dict:
    """The insufficient-history persona: a Patient with a single finished encounter
    and nothing else reachable, too little history for the engine to judge."""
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


_HERO05_INTAKE_ANSWERS = {
    "stiffness": "Don't know",
    "nightPain": "Don't know",
    "nsaidResponse": "Don't know",
    "familyHistory": "Don't know",
    "bodyMap": "No region selected",
}


def _fake_call_llm(text: str) -> list[str]:
    """Stand in for the live LLM call: these tests exercise the scoring pipeline's
    wiring, not a live model, the way the US-025 integration tests do."""
    return []


def _ingest_hero05(auth_client: TestClient) -> str:
    """Ingests the hero-05 persona bundle and claims file and returns the patient id."""
    response = auth_client.post(
        "/ingest",
        data={"persona": _PERSONA},
        files={
            "bundle": (
                "hero-05-fhir-bundle.json",
                json.dumps(_hero05_bundle(_PERSONA)),
                "application/json",
            ),
            "claims": ("hero-05-claims.csv", _claims_csv(_PERSONA), "text/csv"),
        },
    )
    assert response.status_code == 202, response.text
    job_id = response.json()["jobId"]

    status_response = auth_client.get(f"/ingest/{job_id}")
    assert status_response.status_code == 200, status_response.text
    assert status_response.json()["status"] == "completed"

    patients_response = auth_client.get("/patients")
    assert patients_response.status_code == 200, patients_response.text
    patient = next(
        p for p in patients_response.json()["patients"] if p.get("personaId") == _PERSONA
    )
    return patient["id"]


def _score_hero05(auth_client: TestClient, patient_id: str, monkeypatch) -> dict:
    monkeypatch.setenv(_CREDENTIAL_ENV_VAR, "api-key-DEMO-123")
    monkeypatch.setattr("app.services._call_llm", _fake_call_llm)
    response = auth_client.post(f"/patients/{patient_id}/score")
    assert response.status_code == 200, response.text
    return response.json()


def _case_summary(auth_client: TestClient, patient_id: str) -> dict:
    response = auth_client.get(f"/patients/{patient_id}/case-summary")
    assert response.status_code == 200, response.text
    return response.json()


def test_tc098_insufficient_history_persona_scores_as_insufficient_history(
    auth_client: TestClient, monkeypatch
) -> None:
    patient_id = _ingest_hero05(auth_client)
    auth_client.post(f"/patients/{patient_id}/intake", json=_HERO05_INTAKE_ANSWERS)

    score_result = _score_hero05(auth_client, patient_id, monkeypatch)
    assert score_result.get("triggered", True) is True

    summary = _case_summary(auth_client, patient_id)
    assert summary["tier"] == "Insufficient history"
    assert summary["tier"] != "Low"


def test_tc099_worklist_places_hero05_in_its_own_insufficient_history_state_never_low(
    auth_client: TestClient, monkeypatch
) -> None:
    patient_id = _ingest_hero05(auth_client)
    auth_client.post(f"/patients/{patient_id}/intake", json=_HERO05_INTAKE_ANSWERS)
    _score_hero05(auth_client, patient_id, monkeypatch)

    worklist_response = auth_client.get("/worklist")
    assert worklist_response.status_code == 200, worklist_response.text
    worklist = worklist_response.json()

    insufficient_history_entry = next(
        (row for row in worklist["insufficientHistory"] if row["patientId"] == patient_id),
        None,
    )
    assert insufficient_history_entry is not None, (
        f"expected patient {patient_id} under insufficientHistory, got "
        f"{worklist['insufficientHistory']}"
    )
    assert insufficient_history_entry["reason"]

    low_state_entry = next(
        (
            row
            for row in worklist["rows"]
            if row["patientId"] == patient_id and row["tier"] == "Low"
        ),
        None,
    )
    assert low_state_entry is None, f"patient {patient_id} must never be shown as Low"

    rows_entry = next(
        (row for row in worklist["rows"] if row["patientId"] == patient_id),
        None,
    )
    assert rows_entry is None, (
        f"patient {patient_id} must be shown only under insufficientHistory, got "
        f"{rows_entry} in rows"
    )


def test_tc101_case_summary_returns_what_we_need_list_of_missing_data_for_hero05(
    auth_client: TestClient, monkeypatch
) -> None:
    patient_id = _ingest_hero05(auth_client)
    auth_client.post(f"/patients/{patient_id}/intake", json=_HERO05_INTAKE_ANSWERS)
    _score_hero05(auth_client, patient_id, monkeypatch)

    summary = _case_summary(auth_client, patient_id)
    assert summary["tier"] == "Insufficient history"

    what_we_need = summary["suggestedWorkup"]
    assert what_we_need, f"expected a what-we-need list naming missing data, got {summary}"
    for need in what_we_need:
        assert need["item"], f"expected a named missing data item, got {need}"
        assert need["reason"], f"expected a reason for {need['item']}"
