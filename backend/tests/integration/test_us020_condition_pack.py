"""Integration coverage for US-020: pluggable, configuration-driven condition pack.

Proves the engine depends entirely on the condition pack's own configuration: when the
axSpA pack's configuration is broken (AC-048), or a new condition's pack configuration
is supplied incomplete (AC-049), scoring fails clearly with a configuration error
instead of silently falling back to hidden logic or producing a partial result.
"""

import json
from contextlib import contextmanager
from pathlib import Path

from fastapi.testclient import TestClient

_CREDENTIAL_ENV_VAR = "LLM_API_KEY"

_BROKEN_NEW_CONDITION_PACK = {
    # Modeled on the "new condition" configuration the unit tests for the generic
    # condition-pack loader use (backend/tests/unit/test_condition_pack.py), minus the
    # required "signals" section the precondition calls out.
    "name": "demo-condition",
    "criteria": [
        {"name": "Elevated marker X", "weight": 0.6},
        {"name": "Symptom Y reported", "weight": 0.4},
    ],
    "rules": {
        "Elevated marker X": ["marker_x_elevated"],
        "Symptom Y reported": ["symptom_y_positive"],
    },
    "thresholds": {"high": 0.5, "moderate": 0.25},
    "scoring": {"min_criteria_met_to_score": 1},
}


@contextmanager
def _supplied_broken_new_condition_pack():
    """Drops `demo-condition-broken.json`, missing its required `signals` section, next
    to the built-in packs (`app/conditions/packs/`), the way a newly supplied condition
    pack configuration would land, then removes it again."""
    import app.conditions.packs as packs_package

    packs_dir = Path(packs_package.__file__).parent
    broken_path = packs_dir / "demo-condition-broken.json"
    broken_path.write_text(json.dumps(_BROKEN_NEW_CONDITION_PACK))
    try:
        yield broken_path
    finally:
        broken_path.unlink(missing_ok=True)


@contextmanager
def _axspa_pack_configuration_replaced_with_a_broken_version():
    """Replaces the real axSpA condition pack configuration file with a malformed
    version missing its required `criteria` section, named axspa-pack-broken.json
    alongside the original (TC-135's precondition), then restores the original axSpA
    configuration file afterward."""
    import app.conditions.packs.axspa as axspa_module

    config_path = axspa_module._CONFIG_PATH
    original_content = config_path.read_text()
    broken_config = {
        key: value for key, value in json.loads(original_content).items() if key != "criteria"
    }
    broken_content = json.dumps(broken_config)
    broken_path = config_path.parent / "axspa-pack-broken.json"
    broken_path.write_text(broken_content)
    config_path.write_text(broken_content)
    try:
        yield broken_path
    finally:
        config_path.write_text(original_content)
        broken_path.unlink(missing_ok=True)


_INTAKE_ANSWERS = {
    "stiffness": "Yes, worse after rest, inflammatory pattern",
    "nightPain": "Wakes me at night",
    "nsaidResponse": "Improves with NSAIDs",
    "familyHistory": "Father diagnosed with ankylosing spondylitis",
    "bodyMap": "Lower back and sacroiliac region marked",
}


def _entry(resource: dict) -> dict:
    return {"resource": resource}


def _claims_csv(persona: str, lines: int = 1) -> str:
    header = "claim_id,service_date,code,amount\n"
    rows = "\n".join(f"{persona}-claim-{i},2022-0{i}-01,R51,100.00" for i in range(1, lines + 1))
    return header + rows + "\n"


def _bundle(persona: str) -> dict:
    """A persona with enough reachable history (encounters, a condition, a diagnostic
    report and a document reference) for intake and scoring to proceed."""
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


def _ingest_with_intake_complete(auth_client: TestClient, persona: str) -> str:
    """Ingests a persona bundle and claims file, completes intake, and returns the
    resulting patient id."""
    response = auth_client.post(
        "/ingest",
        data={"persona": persona},
        files={
            "bundle": (f"{persona}-bundle.json", json.dumps(_bundle(persona)), "application/json"),
            "claims": (f"{persona}-claims.csv", _claims_csv(persona, lines=2), "text/csv"),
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
    patient_id = patient["id"]

    intake_response = auth_client.post(f"/patients/{patient_id}/intake", json=_INTAKE_ANSWERS)
    assert intake_response.status_code == 200, intake_response.text
    assert intake_response.json()["saved"] is True

    return patient_id


def _fake_call_llm(text: str) -> list[str]:
    """Stand in for the live LLM call: these tests exercise the condition-pack wiring,
    not a live model, the way the US-014 and US-025 integration tests do."""
    hits = []
    lowered = text.lower()
    if "sacroiliit" in lowered:
        hits.append("Sacroiliitis wording noted")
    if "inflammatory back pain" in lowered:
        hits.append("Inflammatory back pain reported")
    return hits


def test_tc135_malformed_axspa_pack_configuration_fails_scoring_clearly(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "hero-02"
    patient_id = _ingest_with_intake_complete(auth_client, persona)

    monkeypatch.setenv(_CREDENTIAL_ENV_VAR, "api-key-DEMO-123")
    monkeypatch.setattr("app.services._call_llm", _fake_call_llm)

    with _axspa_pack_configuration_replaced_with_a_broken_version():
        score_response = auth_client.post(f"/patients/{patient_id}/score")
        assert score_response.status_code == 202, score_response.text
        job_id = score_response.json()["jobId"]

        status_response = auth_client.get(f"/ingest/{job_id}")

    assert status_response.status_code == 200, status_response.text
    status_body = status_response.json()
    assert status_body["status"] == "failed"
    error_message = str(status_body.get("error", "")).lower()
    assert "axspa" in error_message
    assert "pack" in error_message or "config" in error_message

    summary_response = auth_client.get(f"/patients/{patient_id}/case-summary")
    assert summary_response.status_code == 200, summary_response.text
    assert summary_response.json()["tier"] is None


def test_tc138_incomplete_new_condition_pack_configuration_fails_clearly(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "demo-03"
    patient_id = _ingest_with_intake_complete(auth_client, persona)

    monkeypatch.setenv(_CREDENTIAL_ENV_VAR, "api-key-DEMO-123")
    monkeypatch.setattr("app.services._call_llm", _fake_call_llm)
    with _supplied_broken_new_condition_pack():
        score_response = auth_client.post(f"/patients/{patient_id}/score")
        assert score_response.status_code == 202, score_response.text
        job_id = score_response.json()["jobId"]

        status_response = auth_client.get(f"/ingest/{job_id}")
    assert status_response.status_code == 200, status_response.text
    status_body = status_response.json()
    assert status_body["status"] == "failed"
    error_message = str(status_body.get("error", "")).lower()
    assert "signals" in error_message

    summary_response = auth_client.get(f"/patients/{patient_id}/case-summary")
    assert summary_response.status_code == 200, summary_response.text
    assert summary_response.json()["tier"] is None
