"""Integration coverage for US-021: risk-sorted worklist dashboard.

Calls GET /worklist to prove patients are listed sorted by risk tier with High first,
with Insufficient history kept as its own state rather than folded into Low (AC-050),
that each row carries a one-line reason for its tier and an indication of how much
history is reachable (AC-051), and that results are paginated with a fixed number of
patients per page (AC-053).

The High/Low evidence-and-answer combinations below reproduce the exact fixtures the
scoring engine's own unit tests (test_scoring_service.py) and the US-018 integration
tests (test_us018_workup_outcome.py) prove score to those exact tiers. The
Insufficient-history persona reproduces the hero-05 fixture from
test_us017_insufficient_history.py (a single finished encounter and nothing else
reachable). There is no equivalent fixture anywhere in the readable test kit for a
Moderate tier, so the Moderate persona below uses a partial mix of positive and
negative evidence (more than the Low fixture, less than the High one); see risk.
"""

import json

from fastapi.testclient import TestClient

_CREDENTIAL_ENV_VAR = "LLM_API_KEY"


def _entry(resource: dict) -> dict:
    return {"resource": resource}


def _claims_csv(persona: str, lines: int = 1) -> str:
    header = "claim_id,service_date,code,amount\n"
    rows = "\n".join(f"{persona}-claim-{i},2022-0{i}-01,R51,100.00" for i in range(1, lines + 1))
    return header + rows + "\n"


# Matches test_ac033_rich_evidence_scores_high in backend/tests/unit/test_scoring_service.py
# and _high_evidence_bundle/_HIGH_TIER_ANSWERS in test_us018_workup_outcome.py.
_HIGH_TIER_ANSWERS = {
    "stiffness": "Yes, worse after rest",
    "nightPain": "Yes, wakes me at night",
    "nsaidResponse": "Yes, improves with NSAIDs",
    "familyHistory": "Yes, father diagnosed",
    "bodyMap": "Lower back and hips marked",
}

# Matches test_ac033_sparse_positive_evidence_scores_low in the same unit test module
# and _low_evidence_bundle/_LOW_TIER_ANSWERS in test_us018_workup_outcome.py.
_LOW_TIER_ANSWERS = {
    "stiffness": "No",
    "nightPain": "No",
    "nsaidResponse": "Don't know",
    "familyHistory": "Don't know",
    "bodyMap": "Lower back marked",
}

# A partial mix: more positive evidence than the Low fixture (stiffness and NSAID
# response both positive) but short of the High fixture (no night pain, no family
# history, no sacroiliitis/CRP evidence in the bundle). No Moderate fixture exists
# in the readable test kit; see risk.
_MODERATE_TIER_ANSWERS = {
    "stiffness": "Yes, worse after rest",
    "nightPain": "No",
    "nsaidResponse": "Yes, improves with NSAIDs",
    "familyHistory": "No",
    "bodyMap": "Lower back marked",
}

_HERO05_INTAKE_ANSWERS = {
    "stiffness": "Don't know",
    "nightPain": "Don't know",
    "nsaidResponse": "Don't know",
    "familyHistory": "Don't know",
    "bodyMap": "No region selected",
}


def _high_evidence_bundle(persona: str) -> dict:
    """Sacroiliitis imaging wording and an elevated CRP result: enough reachable
    history for the engine to judge, matching test_us018_workup_outcome.py."""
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
    """Reachable history, but no sacroiliitis wording and no elevated CRP, matching
    test_us018_workup_outcome.py."""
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


def _moderate_evidence_bundle(persona: str) -> dict:
    """Reachable history with a non-alarming encounter note, but no sacroiliitis
    imaging wording and no elevated CRP."""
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
                    "resourceType": "DocumentReference",
                    "id": f"{persona}-DOC-1",
                    "status": "current",
                    "subject": {"reference": patient_ref},
                    "description": "Patient reports morning stiffness, improved with NSAIDs",
                    "content": [{"attachment": {"title": "Clinical note"}}],
                }
            ),
        ],
    }


def _hero05_bundle(persona: str) -> dict:
    """The insufficient-history persona: a Patient with a single finished encounter
    and nothing else reachable, matching test_us017_insufficient_history.py."""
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
    """Stand in for the live LLM call: these tests exercise the worklist's wiring,
    not a live model, the way the US-014/US-018/US-025 integration tests do."""
    hits = []
    lowered = text.lower()
    if "sacroiliit" in lowered:
        hits.append("Sacroiliitis wording noted")
    if "inflammatory back pain" in lowered:
        hits.append("Inflammatory back pain reported")
    return hits


def _ingest(auth_client: TestClient, persona: str, bundle: dict, lines: int = 1) -> str:
    """Posts /ingest for one persona and returns its job id (does not wait)."""
    response = auth_client.post(
        "/ingest",
        data={"persona": persona},
        files={
            "bundle": (f"{persona}-bundle.json", json.dumps(bundle), "application/json"),
            "claims": (f"{persona}-claims.csv", _claims_csv(persona, lines=lines), "text/csv"),
        },
    )
    assert response.status_code == 202, response.text
    return response.json()["jobId"]


def _await_ingest(auth_client: TestClient, job_id: str) -> None:
    status_response = auth_client.get(f"/ingest/{job_id}")
    assert status_response.status_code == 200, status_response.text
    assert status_response.json()["status"] == "completed"


def _patient_id_for(auth_client: TestClient, persona: str) -> str:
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


def _build_patient(
    auth_client: TestClient,
    persona: str,
    bundle: dict,
    answers: dict,
    monkeypatch,
    expected_tier: str,
) -> str:
    """Ingests, intakes and scores one persona, then confirms its tier."""
    job_id = _ingest(auth_client, persona, bundle)
    _await_ingest(auth_client, job_id)
    patient_id = _patient_id_for(auth_client, persona)
    _submit_intake(auth_client, patient_id, answers)
    _score(auth_client, patient_id, monkeypatch)
    assert _tier(auth_client, patient_id) == expected_tier, (
        f"expected {persona} to score {expected_tier!r}, got {_tier(auth_client, patient_id)!r}"
    )
    return patient_id


def test_tc126_worklist_sorted_by_tier_with_high_first_and_insufficient_history_separate(
    auth_client: TestClient, monkeypatch
) -> None:
    high_id = _build_patient(
        auth_client,
        "P-9001",
        _high_evidence_bundle("P-9001"),
        _HIGH_TIER_ANSWERS,
        monkeypatch,
        "High",
    )
    moderate_id = _build_patient(
        auth_client,
        "P-9002",
        _moderate_evidence_bundle("P-9002"),
        _MODERATE_TIER_ANSWERS,
        monkeypatch,
        "Moderate",
    )
    low_id = _build_patient(
        auth_client,
        "P-9003",
        _low_evidence_bundle("P-9003"),
        _LOW_TIER_ANSWERS,
        monkeypatch,
        "Low",
    )

    insufficient_job = _ingest(auth_client, "P-9004", _hero05_bundle("P-9004"))
    _await_ingest(auth_client, insufficient_job)
    insufficient_id = _patient_id_for(auth_client, "P-9004")
    _submit_intake(auth_client, insufficient_id, _HERO05_INTAKE_ANSWERS)
    _score(auth_client, insufficient_id, monkeypatch)
    assert _tier(auth_client, insufficient_id) == "Insufficient history"

    worklist_response = auth_client.get("/worklist", params={"page": 1, "page_size": 20})
    assert worklist_response.status_code == 200, worklist_response.text
    worklist = worklist_response.json()

    rows = worklist["rows"]
    row_ids = [row["patientId"] for row in rows]
    assert high_id in row_ids
    assert moderate_id in row_ids
    assert low_id in row_ids

    high_index = row_ids.index(high_id)
    moderate_index = row_ids.index(moderate_id)
    low_index = row_ids.index(low_id)
    assert high_index < moderate_index < low_index, (
        f"expected High before Moderate before Low, got order {row_ids} "
        f"with tiers {[row['tier'] for row in rows]}"
    )

    insufficient_ids = [row["patientId"] for row in worklist["insufficientHistory"]]
    assert insufficient_id in insufficient_ids
    assert insufficient_id not in row_ids, (
        "the Insufficient history patient must never be mixed into the tiered rows"
    )

    # The order is stable on repeat calls.
    repeat_response = auth_client.get("/worklist", params={"page": 1, "page_size": 20})
    assert repeat_response.status_code == 200, repeat_response.text
    repeat_rows = repeat_response.json()["rows"]
    assert [row["patientId"] for row in repeat_rows] == row_ids


def test_tc128_worklist_row_includes_one_line_reason_and_reachable_history(
    auth_client: TestClient, monkeypatch
) -> None:
    patient_id = _build_patient(
        auth_client,
        "P-9001",
        _high_evidence_bundle("P-9001"),
        _HIGH_TIER_ANSWERS,
        monkeypatch,
        "High",
    )

    worklist_response = auth_client.get("/worklist", params={"page": 1, "page_size": 20})
    assert worklist_response.status_code == 200, worklist_response.text
    worklist = worklist_response.json()

    row = next((r for r in worklist["rows"] if r["patientId"] == patient_id), None)
    assert row is not None, f"expected {patient_id} in the worklist rows, got {worklist['rows']}"

    assert row["reason"], f"expected a one-line reason for the tier, got {row!r}"
    assert isinstance(row["reason"], str)

    reachable_history = row.get("historyReachable") or row.get("historyLink")
    assert reachable_history, (
        f"expected an indication of how much history is reachable, got {row!r}"
    )


def test_tc132_worklist_paginates_a_fixed_number_of_patients_per_page(
    auth_client: TestClient, monkeypatch
) -> None:
    personas = [f"P-90{n:02d}" for n in range(1, 56)]
    assert len(personas) == 55

    job_ids = {
        persona: _ingest(auth_client, persona, _low_evidence_bundle(persona))
        for persona in personas
    }
    for job_id in job_ids.values():
        _await_ingest(auth_client, job_id)

    patients_response = auth_client.get("/patients")
    assert patients_response.status_code == 200, patients_response.text
    persona_to_id = {
        p["personaId"]: p["id"]
        for p in patients_response.json()["patients"]
        if p.get("personaId") in personas
    }
    assert len(persona_to_id) == 55

    for persona in personas:
        patient_id = persona_to_id[persona]
        _submit_intake(auth_client, patient_id, _LOW_TIER_ANSWERS)
        _score(auth_client, patient_id, monkeypatch)

    page_1 = auth_client.get("/worklist", params={"page": 1, "page_size": 20})
    assert page_1.status_code == 200, page_1.text
    page_1_body = page_1.json()
    assert len(page_1_body["rows"]) == 20
    assert page_1_body["total"] == 55

    page_2 = auth_client.get("/worklist", params={"page": 2, "page_size": 20})
    assert page_2.status_code == 200, page_2.text
    page_2_body = page_2.json()
    assert len(page_2_body["rows"]) == 20
    assert page_2_body["total"] == 55

    page_1_ids = {row["patientId"] for row in page_1_body["rows"]}
    page_2_ids = {row["patientId"] for row in page_2_body["rows"]}
    assert page_1_ids.isdisjoint(page_2_ids), "page 2 must not repeat page 1's patients"

    page_3 = auth_client.get("/worklist", params={"page": 3, "page_size": 20})
    assert page_3.status_code == 200, page_3.text
    page_3_body = page_3.json()
    assert len(page_3_body["rows"]) == 15
    assert page_3_body["total"] == 55

    page_3_ids = {row["patientId"] for row in page_3_body["rows"]}
    assert page_3_ids.isdisjoint(page_1_ids)
    assert page_3_ids.isdisjoint(page_2_ids)

    all_ids = page_1_ids | page_2_ids | page_3_ids
    assert len(all_ids) == 55, (
        "the three pages together must cover all 55 patients with no duplicates"
    )
