"""Integration coverage for US-023: suggested workup with reasoning.

Calls GET /patients/{id}/case-summary to verify the suggested workup list it returns
names items with a short reason attached (AC-056), and that viewing it is read-only:
no ordering, scheduling, treatment or billing action is performed anywhere in the
patient's record, including the timeline, as a result of the call (AC-057, NFR-010).
"""

import json

from fastapi.testclient import TestClient

_CREDENTIAL_ENV_VAR = "LLM_API_KEY"


def _entry(resource: dict) -> dict:
    return {"resource": resource}


def _patient_resource(persona: str) -> dict:
    return {
        "resourceType": "Patient",
        "id": f"{persona}-patient",
        "identifier": [{"system": "urn:persona", "value": persona}],
    }


def _axspa_rich_bundle(persona: str) -> dict:
    """A persona with enough reachable axSpA evidence (condition, imaging, lab,
    clinical note) to be scored, matching the bundle used for the same persona in
    test_us022_case_summary.py."""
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
                    "resourceType": "Observation",
                    "id": f"{persona}-crp-1",
                    "status": "final",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "CRP"},
                    "effectiveDateTime": "2022-02-01",
                    "valueQuantity": {"value": 15, "unit": "mg/L"},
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


_RICH_POSITIVE_ANSWERS = {
    "stiffness": "Yes, worse after rest, inflammatory pattern",
    "nightPain": "Wakes me at night",
    "nsaidResponse": "Improves with NSAIDs",
    "familyHistory": "Father diagnosed with ankylosing spondylitis",
    "bodyMap": "Lower back and sacroiliac region marked",
}


def _claims_csv(persona: str, lines: int = 2) -> str:
    header = "claim_id,service_date,code,amount\n"
    rows = "\n".join(f"{persona}-claim-{i},2022-0{i}-01,R51,100.00" for i in range(1, lines + 1))
    return header + rows + "\n"


def _ingest(auth_client: TestClient, persona: str, bundle: dict, lines: int = 2) -> str:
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


def _await_ingest(auth_client: TestClient, job_id: str) -> dict:
    status_response = auth_client.get(f"/ingest/{job_id}")
    assert status_response.status_code == 200, status_response.text
    body = status_response.json()
    assert body["status"] == "completed", body
    return body


def _patient_id_for(auth_client: TestClient, persona: str) -> str:
    patients_response = auth_client.get("/patients")
    assert patients_response.status_code == 200, patients_response.text
    patient = next(p for p in patients_response.json()["patients"] if p.get("personaId") == persona)
    return patient["id"]


def _ingest_and_wait(auth_client: TestClient, persona: str, bundle: dict, lines: int = 2) -> str:
    job_id = _ingest(auth_client, persona, bundle, lines=lines)
    _await_ingest(auth_client, job_id)
    return _patient_id_for(auth_client, persona)


def _submit_intake(auth_client: TestClient, patient_id: str, answers: dict) -> None:
    response = auth_client.post(f"/patients/{patient_id}/intake", json=answers)
    assert response.status_code == 200, response.text
    assert response.json()["saved"] is True


def _make_fake_call_llm(mapping: dict):
    """Stands in for the live LLM call, the way the other sprints' integration tests
    for this engine do: a trigger substring in the lower-cased text produces its mapped
    hit phrase, so the summary's evidence wording is under the test's control."""

    def _fake(text: str) -> list:
        lowered = text.lower()
        return [hit for trigger, hit in mapping.items() if trigger in lowered]

    return _fake


_DEFAULT_LLM_MAPPING = {
    "sacroiliit": "Sacroiliitis wording noted",
    "inflammatory back pain": "Inflammatory back pain reported",
}


def _score_sync(
    auth_client: TestClient, patient_id: str, monkeypatch, mapping: dict | None = None
) -> dict:
    """Scores a patient the way every sprint's integration tests for this engine do:
    POST /score answers 200 with the ScoreTriggerResponse directly."""
    monkeypatch.setenv(_CREDENTIAL_ENV_VAR, "api-key-DEMO-123")
    monkeypatch.setattr(
        "app.services._call_llm", _make_fake_call_llm(mapping or _DEFAULT_LLM_MAPPING)
    )
    response = auth_client.post(f"/patients/{patient_id}/score")
    assert response.status_code == 200, response.text
    return response.json()


def _case_summary(auth_client: TestClient, patient_id: str):
    return auth_client.get(f"/patients/{patient_id}/case-summary")


def _timeline(auth_client: TestClient, patient_id: str):
    return auth_client.get(f"/patients/{patient_id}/timeline")


def _ingest_score_and_intake_hero01(auth_client: TestClient, monkeypatch) -> str:
    """Persona hero-01: ingested, intake complete, then scored -- the precondition
    every case in this file shares."""
    persona = "hero-01"
    patient_id = _ingest_and_wait(auth_client, persona, _axspa_rich_bundle(persona))
    _submit_intake(auth_client, patient_id, _RICH_POSITIVE_ANSWERS)
    _score_sync(auth_client, patient_id, monkeypatch)
    return patient_id


def test_tc176_case_summary_returns_suggested_workup_items_with_reasons(
    auth_client: TestClient, monkeypatch
) -> None:
    patient_id = _ingest_score_and_intake_hero01(auth_client, monkeypatch)

    response = _case_summary(auth_client, patient_id)
    assert response.status_code == 200, response.text
    summary = response.json()
    assert "suggestedWorkup" in summary

    workup = summary["suggestedWorkup"]
    assert workup, f"expected a non-empty suggested workup list, got {summary}"

    for item in workup:
        assert item["item"], f"expected a named workup item, got {item}"
        assert item["reason"], f"expected a short reason for {item['item']}"

    item_names = {entry["item"].lower() for entry in workup}
    expected_examples = {
        "crp": "CRP",
        "esr": "ESR",
        "hla-b27": "HLA-B27",
        "si-joint": "SI-joint MRI",
        "rheumatology": "rheumatology referral",
    }
    missing = [
        label
        for key, label in expected_examples.items()
        if not any(key in name for name in item_names)
    ]
    assert not missing, (
        f"expected the suggested workup to list items such as {list(expected_examples.values())}, "
        f"but it did not name {missing}; got {workup}"
    )

    repeat_response = _case_summary(auth_client, patient_id)
    assert repeat_response.status_code == 200, repeat_response.text
    assert repeat_response.json() == summary, (
        "expected the same case summary, including the suggested workup, on a repeat call"
    )


def test_tc178_case_summary_for_an_unknown_patient_returns_an_error_not_a_workup_list(
    auth_client: TestClient,
) -> None:
    response = auth_client.get("/patients/P-9999/case-summary")

    assert response.status_code >= 400, response.text
    body_text = response.text.lower()
    assert "suggestedworkup" not in body_text
    assert '"item"' not in body_text
    assert '"reason"' not in body_text


def test_tc179_viewing_the_suggested_workup_performs_no_ordering_scheduling_treatment_or_billing_action(
    auth_client: TestClient, monkeypatch
) -> None:
    patient_id = _ingest_score_and_intake_hero01(auth_client, monkeypatch)

    before_response = _timeline(auth_client, patient_id)
    assert before_response.status_code == 200, before_response.text
    timeline_before = before_response.json()["timeline"]

    summary_response = _case_summary(auth_client, patient_id)
    assert summary_response.status_code == 200, summary_response.text
    summary = summary_response.json()

    workup = summary["suggestedWorkup"]
    assert workup, f"expected a suggested workup list, got {summary}"
    no_action_keys = {"order", "orderStatus", "schedule", "scheduleStatus", "treatment", "billing"}
    for item in workup:
        assert set(item.keys()) == {"item", "reason"}, (
            f"expected a suggestion-only item with only 'item' and 'reason', got {item}"
        )
        assert not no_action_keys & set(item.keys())

    after_response = _timeline(auth_client, patient_id)
    assert after_response.status_code == 200, after_response.text
    timeline_after = after_response.json()["timeline"]

    assert timeline_after == timeline_before, (
        "expected the timeline to be unchanged after viewing the suggested workup, got "
        f"before={timeline_before} after={timeline_after}"
    )
    for timeline_item in timeline_after:
        assert not no_action_keys & set(timeline_item.keys())
