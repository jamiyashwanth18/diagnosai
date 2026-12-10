"""Integration coverage for US-026: side-by-side odyssey replay.

Exercises GET /patients/{id}/odyssey-replay for the scripted hero-01 persona
(Marcus): the side-by-side 'what happened' vs 'with the copilot' story with the
lead time gained (AC-063), and the cross-provider facts nobody had connected
before the copilot (AC-064).

Follows the approved hero-01 fixture shape used throughout this suite
(test_us019_hero_journeys.py, test_us025_signal_extraction.py): ingest the
persona's FHIR bundle and claims file, submit its intake answers, and score it
with the LLM boundary faked, before calling the replay endpoint. Two of
hero-01's records (the sacroiliitis imaging report and a separate family-history
note) are given distinct provider organizations -- City Imaging Center and
Lakeside Family Clinic -- the two named, previously-unlinked providers TC-197
expects the connected facts to be drawn from.
"""

import json

from fastapi.testclient import TestClient

_CREDENTIAL_ENV_VAR = "LLM_API_KEY"

_CITY_IMAGING = "City Imaging Center"
_LAKESIDE_CLINIC = "Lakeside Family Clinic"

_HERO01_INTAKE_ANSWERS = {
    "stiffness": "Yes, worse after rest",
    "nightPain": "Yes, wakes me at night",
    "nsaidResponse": "Yes, improves with NSAIDs",
    "familyHistory": "Yes, father diagnosed",
    "bodyMap": "Lower back and hips marked",
}

_HERO01_LLM_MAPPING = {
    "sacroiliit": "Sacroiliitis wording noted",
    "inflammatory back pain": "Inflammatory back pain reported",
}


def _entry(resource: dict) -> dict:
    return {"resource": resource}


def _claims_csv(persona: str, lines: int = 2) -> str:
    header = "claim_id,service_date,code,amount\n"
    rows = "\n".join(f"{persona}-claim-{i},2022-0{i}-01,R51,100.00" for i in range(1, lines + 1))
    return header + rows + "\n"


def _hero01_bundle_with_cross_provider_facts(persona: str) -> dict:
    """The scripted hero-01 (Marcus) persona: sacroiliitis imaging read at City
    Imaging Center and a family-history note recorded separately at Lakeside Family
    Clinic -- two facts spread across providers, scripted as never having been
    linked together before the copilot (AC-064)."""
    patient_ref = f"Patient/{persona}-patient"
    city_imaging_ref = f"Organization/{persona}-org-city-imaging"
    lakeside_clinic_ref = f"Organization/{persona}-org-lakeside-clinic"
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
                    "resourceType": "Organization",
                    "id": f"{persona}-org-city-imaging",
                    "name": _CITY_IMAGING,
                }
            ),
            _entry(
                {
                    "resourceType": "Organization",
                    "id": f"{persona}-org-lakeside-clinic",
                    "name": _LAKESIDE_CLINIC,
                }
            ),
            _entry(
                {
                    "resourceType": "Encounter",
                    "id": f"{persona}-encounter-1",
                    "status": "finished",
                    "subject": {"reference": patient_ref},
                    "serviceProvider": {"reference": city_imaging_ref, "display": _CITY_IMAGING},
                }
            ),
            _entry(
                {
                    "resourceType": "Encounter",
                    "id": f"{persona}-encounter-2",
                    "status": "finished",
                    "subject": {"reference": patient_ref},
                    "serviceProvider": {
                        "reference": lakeside_clinic_ref,
                        "display": _LAKESIDE_CLINIC,
                    },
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
                    "performer": [{"reference": city_imaging_ref, "display": _CITY_IMAGING}],
                }
            ),
            _entry(
                {
                    "resourceType": "DocumentReference",
                    "id": f"{persona}-DOC-1",
                    "status": "current",
                    "subject": {"reference": patient_ref},
                    "description": (
                        "Family history of father diagnosed with ankylosing spondylitis, "
                        "noted at a routine visit, never linked to the sacroiliitis imaging "
                        "from the other provider"
                    ),
                    "author": [{"reference": lakeside_clinic_ref, "display": _LAKESIDE_CLINIC}],
                    "content": [{"attachment": {"title": "Family history note"}}],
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


def _ingest(
    auth_client: TestClient,
    persona: str,
    bundle: dict,
    bundle_name: str,
    claims_name: str,
) -> str:
    """Ingests a persona bundle and claims file and returns the resulting patient id."""
    response = auth_client.post(
        "/ingest",
        data={"persona": persona},
        files={
            "bundle": (bundle_name, json.dumps(bundle), "application/json"),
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


def _submit_intake(auth_client: TestClient, patient_id: str, answers: dict) -> None:
    response = auth_client.post(f"/patients/{patient_id}/intake", json=answers)
    assert response.status_code == 200, response.text
    assert response.json()["saved"] is True


def _make_fake_call_llm(mapping: dict):
    """Stands in for the live LLM call (US-025): a trigger substring in the
    lower-cased report/note text produces its mapped hit phrase, the way every other
    scoring integration test in this suite fakes the LLM boundary."""

    def _fake(text: str) -> list[str]:
        lowered = text.lower()
        return [hit for trigger, hit in mapping.items() if trigger in lowered]

    return _fake


def _score(auth_client: TestClient, patient_id: str, monkeypatch, mapping: dict) -> dict:
    monkeypatch.setenv(_CREDENTIAL_ENV_VAR, "api-key-DEMO-123")
    monkeypatch.setattr("app.services._call_llm", _make_fake_call_llm(mapping))
    response = auth_client.post(f"/patients/{patient_id}/score")
    assert response.status_code == 200, response.text
    return response.json()


def _ingest_intake_and_score_hero01(auth_client: TestClient, monkeypatch) -> str:
    persona = "hero-01"
    patient_id = _ingest(
        auth_client,
        persona,
        _hero01_bundle_with_cross_provider_facts(persona),
        "hero-01-bundle.json",
        "hero-01-claims.json",
    )
    _submit_intake(auth_client, patient_id, _HERO01_INTAKE_ANSWERS)
    _score(auth_client, patient_id, monkeypatch, _HERO01_LLM_MAPPING)
    return patient_id


def test_tc194_replay_returns_what_happened_with_copilot_lead_time_and_connected_facts_for_marcus(
    auth_client: TestClient, monkeypatch
) -> None:
    patient_id = _ingest_intake_and_score_hero01(auth_client, monkeypatch)

    response = auth_client.get(f"/patients/{patient_id}/odyssey-replay")
    assert response.status_code == 200, response.text
    body = response.json()

    assert body.get("whatHappened"), f"expected a non-empty what-happened story, got {body}"
    assert body.get("withCopilot"), f"expected a non-empty with-copilot story, got {body}"
    assert body.get("leadTime"), f"expected a lead time gained to be reported, got {body}"
    assert body.get("connectedFacts"), f"expected connected facts to be listed, got {body}"

    providers = {fact["provider"] for fact in body["connectedFacts"]}
    assert len(providers) > 1, (
        f"expected the connected facts to be drawn from more than one provider, got {providers}"
    )


def test_tc196_replay_for_unknown_patient_fails(auth_client: TestClient) -> None:
    response = auth_client.get("/patients/PT-9999/odyssey-replay")
    assert response.status_code != 200, response.text
    assert response.status_code == 404, response.text

    detail = str(response.json()).lower()
    assert "patient" in detail, f"expected the error to mention the patient, got {detail}"
    assert "not found" in detail or "does not exist" in detail or "no patient" in detail, (
        f"expected the error to say the patient was not found, got {detail}"
    )


def test_tc197_connected_facts_tied_to_distinct_previously_unlinked_providers(
    auth_client: TestClient, monkeypatch
) -> None:
    patient_id = _ingest_intake_and_score_hero01(auth_client, monkeypatch)

    response = auth_client.get(f"/patients/{patient_id}/odyssey-replay")
    assert response.status_code == 200, response.text
    connected_facts = response.json()["connectedFacts"]

    city_imaging_facts = [fact for fact in connected_facts if fact["provider"] == _CITY_IMAGING]
    lakeside_facts = [fact for fact in connected_facts if fact["provider"] == _LAKESIDE_CLINIC]
    assert city_imaging_facts, (
        f"expected a connected fact sourced from {_CITY_IMAGING}, got {connected_facts}"
    )
    assert lakeside_facts, (
        f"expected a connected fact sourced from {_LAKESIDE_CLINIC}, got {connected_facts}"
    )
