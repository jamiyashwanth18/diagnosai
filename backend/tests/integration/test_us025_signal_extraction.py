"""Integration coverage for US-025: extract axSpA-relevant signals from report and note
text via an LLM, linked back to their source (AC-060), using only report/note text and
never imaging pixels (AC-061), and reporting a missing LLM credential clearly rather than
failing silently (AC-062).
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


def _ingest(
    auth_client: TestClient,
    persona: str,
    bundle: dict,
    claims_content: str,
) -> dict:
    response = auth_client.post(
        "/ingest",
        data={"persona": persona},
        files={
            "bundle": (f"bundle-{persona}.json", json.dumps(bundle), "application/json"),
            "claims": (f"claims-{persona}.csv", claims_content, "text/csv"),
        },
    )
    assert response.status_code == 202, response.text
    job_id = response.json()["jobId"]
    status_response = auth_client.get(f"/ingest/{job_id}")
    assert status_response.status_code == 200, status_response.text
    assert status_response.json()["status"] == "completed"
    return status_response.json()


def _patient_id_for(auth_client: TestClient, persona: str) -> str:
    patients_response = auth_client.get("/patients")
    assert patients_response.status_code == 200, patients_response.text
    patients = patients_response.json()["patients"]
    patient = next(p for p in patients if p.get("personaId") == persona)
    return patient["id"]


def _fake_call_llm(text: str) -> list[str]:
    """Stand in for the real LLM call: the credential and wiring are what these
    integration tests exercise, not the live model (which the provider can retire
    out from under the suite), so the LLM boundary is faked the way the unit tests do.
    """
    hits = []
    lowered = text.lower()
    if "sacroiliit" in lowered:
        hits.append("Sacroiliitis wording noted")
    if "inflammatory back pain" in lowered:
        hits.append("Inflammatory back pain reported")
    return hits


def test_tc074_extract_signals_from_report_and_note_text_linked_to_source(
    auth_client: TestClient, monkeypatch
) -> None:
    monkeypatch.setenv(_CREDENTIAL_ENV_VAR, "api-key-DEMO-123")
    monkeypatch.setattr("app.services._call_llm", _fake_call_llm)

    persona = "PERSONA-204"
    patient_ref = f"Patient/{persona}-patient"
    bundle = {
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
                    "id": "DR-204-1",
                    "status": "final",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "MRI sacroiliac joints"},
                    "conclusion": "Bilateral sacroiliitis consistent with inflammatory back pain",
                }
            ),
            _entry(
                {
                    "resourceType": "DocumentReference",
                    "id": "DOC-204-1",
                    "status": "current",
                    "subject": {"reference": patient_ref},
                    "description": "Patient reports inflammatory back pain for 4 months",
                    "content": [{"attachment": {"title": "Clinical note"}}],
                }
            ),
        ],
    }

    _ingest(auth_client, persona, bundle, _claims_csv(persona))
    patient_id = _patient_id_for(auth_client, persona)

    score_response = auth_client.post(f"/patients/{patient_id}/score")
    assert score_response.status_code == 200, score_response.text

    summary_response = auth_client.get(f"/patients/{patient_id}/case-summary")
    assert summary_response.status_code == 200, summary_response.text
    evidence = summary_response.json()["topEvidence"]

    sacroiliitis_hits = [
        item
        for item in evidence
        if "sacroiliit" in item["description"].lower() and item.get("sourceId") == "DR-204-1"
    ]
    assert sacroiliitis_hits, f"no sacroiliitis signal linked to DR-204-1 in {evidence}"

    back_pain_hits = [
        item
        for item in evidence
        if "inflammatory back pain" in item["description"].lower()
        and item.get("sourceId") in ("DR-204-1", "DOC-204-1")
    ]
    assert back_pain_hits, f"no inflammatory-back-pain signal linked to its source in {evidence}"


def test_tc076_extraction_uses_only_report_text_never_imaging_pixels(
    auth_client: TestClient, monkeypatch
) -> None:
    monkeypatch.setenv(_CREDENTIAL_ENV_VAR, "api-key-DEMO-123")
    monkeypatch.setattr("app.services._call_llm", _fake_call_llm)

    persona = "PERSONA-206"
    patient_ref = f"Patient/{persona}-patient"
    bundle = {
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
                    "id": "DR-206-1",
                    "status": "final",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "MRI sacroiliac joints"},
                    "conclusion": "Sacroiliitis noted on imaging report",
                    "presentedForm": [
                        {
                            "contentType": "image/png",
                            "title": "SI joint MRI image",
                            # Deliberately not valid base64/image data: proves the
                            # extraction pipeline never tries to decode it as pixels.
                            "data": "***NOT-VALID-BASE64-IMAGE-DATA***",
                        }
                    ],
                }
            ),
        ],
    }

    ingest_status = _ingest(auth_client, persona, bundle, _claims_csv(persona))
    assert "image" not in str(ingest_status).lower()
    assert "decod" not in str(ingest_status).lower()

    patient_id = _patient_id_for(auth_client, persona)

    score_response = auth_client.post(f"/patients/{patient_id}/score")
    assert score_response.status_code == 200, score_response.text
    assert "image" not in score_response.text.lower()
    assert "decod" not in score_response.text.lower()

    summary_response = auth_client.get(f"/patients/{patient_id}/case-summary")
    assert summary_response.status_code == 200, summary_response.text
    body = summary_response.json()
    evidence = body["topEvidence"]

    sacroiliitis_hits = [
        item
        for item in evidence
        if "sacroiliit" in item["description"].lower() and item.get("sourceId") == "DR-206-1"
    ]
    assert sacroiliitis_hits, f"no sacroiliitis signal linked to DR-206-1 in {evidence}"
    for item in evidence:
        assert "image" not in item["description"].lower()
        assert "decod" not in item["description"].lower()


def test_tc078_missing_llm_credential_is_reported_clearly_not_silently(
    auth_client: TestClient, monkeypatch
) -> None:
    monkeypatch.delenv(_CREDENTIAL_ENV_VAR, raising=False)

    persona = "PERSONA-208"
    patient_ref = f"Patient/{persona}-patient"
    bundle = {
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
                    "id": "DR-208-1",
                    "status": "final",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "MRI sacroiliac joints"},
                    "conclusion": "Sacroiliitis noted on imaging report",
                }
            ),
        ],
    }

    _ingest(auth_client, persona, bundle, _claims_csv(persona))
    patient_id = _patient_id_for(auth_client, persona)

    score_response = auth_client.post(f"/patients/{patient_id}/score")
    assert score_response.status_code != 200, score_response.text
    detail = str(score_response.json()).lower()
    assert "credential" in detail
    assert "llm" in detail or "api" in detail
