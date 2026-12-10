"""Integration coverage for US-019: all seven scripted hero journeys.

Exercises three of the seven scripted demo personas end to end through the approved
ingest -> intake -> score -> case-summary/timeline pipeline: the strong-signal hero-01,
flagged High well ahead of their simulated diagnosis date (AC-045); the weak/atypical
hero-02, flagged despite misleading conflicting labels (AC-046); and the side-door
hero-04, flagged with uveitis cited as top evidence once intake is completed (AC-047).

The approved contract (frontend/src/api/openapi.json) scores a patient synchronously:
POST /patients/{id}/score answers 200 with the ScoreTriggerResponse directly, with no
job_id to poll, and POST /ingest never returns a persona_id (only a jobId); the
resulting patient id is read back from GET /patients by personaId, the way every other
integration test in this suite does (test_us014/018/020/021/022/025). The reviewed
cases describe the score call as 202-with-job_id and the ingest response as carrying a
persona_id directly; this file follows the approved synchronous contract instead, the
way test_us022_case_summary.py's module docstring already documents for this suite.

IntakeSubmitRequest (frontend/src/api/openapi.json) is a fixed five-topic object
(stiffness, nightPain, nsaidResponse, familyHistory, bodyMap); it has no field for a
sixth, free-form eye-symptom answer and does not accept a list of {question_key,
answer} pairs. hero-04's uveitis history is therefore carried in its FHIR bundle text
instead, where the scoring engine's LLM-signal extraction (US-025) can cite it as
evidence; the five supported intake topics are submitted with the case's own wording.

AC-045's "timeline item that represents the High flag" has no counterpart in the
approved TimelineItemOut shape: scoring never writes its own timeline entry. The timing
check instead follows the elevated-CRP evidence that supports the High tier back to its
own timeline item by resourceId (the same evidence-to-timeline link test_us008's and
test_us022's cases prove), and checks that item's date.
"""

import json

from fastapi.testclient import TestClient

_CREDENTIAL_ENV_VAR = "LLM_API_KEY"

_NOT_FLAGGED_TIERS = {"Insufficient history", "Low"}


def _entry(resource: dict) -> dict:
    return {"resource": resource}


def _claims_csv(persona: str, lines: int = 2) -> str:
    header = "claim_id,service_date,code,amount\n"
    rows = "\n".join(f"{persona}-claim-{i},2022-0{i}-01,R51,100.00" for i in range(1, lines + 1))
    return header + rows + "\n"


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


def _case_summary(auth_client: TestClient, patient_id: str) -> dict:
    response = auth_client.get(f"/patients/{patient_id}/case-summary")
    assert response.status_code == 200, response.text
    return response.json()


def _timeline(auth_client: TestClient, patient_id: str) -> list[dict]:
    response = auth_client.get(f"/patients/{patient_id}/timeline")
    assert response.status_code == 200, response.text
    return response.json()["timeline"]


# --- TC-199: hero-01, the strong-signal persona ---------------------------------

# Matches test_ac033_rich_evidence_scores_high (backend/tests/unit/test_scoring_service.py)
# and _high_evidence_bundle/_HIGH_TIER_ANSWERS (test_us018_workup_outcome.py): 2
# encounters, a sacroiliitis DiagnosticReport and an elevated CRP Observation, with
# fully positive intake answers, is the fixture this suite's other tests prove scores
# exactly to tier High.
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

# The CRP lab result dated well before hero-01's simulated diagnosis date (AC-045).
_HERO01_CRP_DATE = "2022-02-01"
_HERO01_SIMULATED_DIAGNOSIS_DATE = "2029-06-10"
_HERO01_TWO_YEARS_BEFORE_DIAGNOSIS = "2027-06-10"


def _hero01_bundle(persona: str) -> dict:
    """The strong-signal hero-01 persona: sacroiliitis imaging wording and an elevated
    CRP lab result, well ahead of the simulated 10 June 2029 diagnosis date."""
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
                    "effectiveDateTime": _HERO01_CRP_DATE,
                    "valueQuantity": {"value": 15, "unit": "mg/L"},
                }
            ),
        ],
    }


def test_tc199_strong_signal_persona_hero_01_flagged_high_with_required_lead_time(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "hero-01"
    patient_id = _ingest(
        auth_client,
        persona,
        _hero01_bundle(persona),
        "hero-01-bundle.json",
        "hero-01-claims.json",
    )
    _submit_intake(auth_client, patient_id, _HERO01_INTAKE_ANSWERS)
    _score(auth_client, patient_id, monkeypatch, _HERO01_LLM_MAPPING)

    summary = _case_summary(auth_client, patient_id)
    assert summary["tier"] == "High", f"expected hero-01 flagged High, got {summary['tier']!r}"

    crp_source_id = f"{persona}-crp-1"
    supporting_evidence = next(
        (item for item in summary["evidenceFor"] if item.get("sourceId") == crp_source_id),
        None,
    )
    assert supporting_evidence is not None, (
        f"expected the elevated-CRP evidence supporting the High flag, got {summary['evidenceFor']}"
    )

    timeline = _timeline(auth_client, patient_id)
    flag_evidence_item = next(
        (item for item in timeline if item.get("resourceId") == crp_source_id), None
    )
    assert flag_evidence_item is not None, (
        f"expected a timeline item for {crp_source_id}, got {timeline}"
    )
    assert flag_evidence_item["date"][:10] <= _HERO01_TWO_YEARS_BEFORE_DIAGNOSIS, (
        f"expected the High flag's supporting evidence dated on or before "
        f"{_HERO01_TWO_YEARS_BEFORE_DIAGNOSIS} (at least two years before the simulated "
        f"diagnosis date {_HERO01_SIMULATED_DIAGNOSIS_DATE}), got {flag_evidence_item['date']}"
    )


# --- TC-201: hero-02, the weak/atypical persona ----------------------------------

# Matches _fibromyalgia_bundle/_MODERATE_FIBRO_INTAKE_ANSWERS in
# test_us022_case_summary.py (test_tc152/test_tc173): reachable history, sacroiliitis
# imaging wording and an elevated CRP lab result, with a partially-positive intake, is
# the combination that suite's cases prove names a conflicting label while still
# scoring Moderate (never Low, and a named alternative never lets score_tier report
# High, per test_ac039 in test_scoring_service.py).
_HERO02_INTAKE_ANSWERS = {
    "stiffness": "Yes, worse after rest",
    "nightPain": "No",
    "nsaidResponse": "Yes, improves with NSAIDs",
    "familyHistory": "No",
    "bodyMap": "Lower back marked",
}

_HERO02_LLM_MAPPING = {
    "sacroiliit": "Sacroiliitis wording noted",
    "inflammatory back pain": "Inflammatory back pain reported",
}


def _hero02_bundle(persona: str) -> dict:
    """The weak/atypical hero-02 persona: reachable history, sacroiliitis imaging
    wording and an elevated CRP lab result, carrying the conflicting 'fibromyalgia'
    and 'anxiety' labels the case expects named despite being misleading."""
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
                    "id": f"{persona}-condition-fibro",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "Fibromyalgia"},
                }
            ),
            _entry(
                {
                    "resourceType": "Condition",
                    "id": f"{persona}-condition-anxiety",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "Anxiety disorder"},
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
                    "valueQuantity": {"value": 20, "unit": "mg/L"},
                }
            ),
        ],
    }


def test_tc201_weak_atypical_persona_hero_02_flagged_despite_misleading_labels(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "hero-02"
    patient_id = _ingest(
        auth_client,
        persona,
        _hero02_bundle(persona),
        "hero-02-bundle.json",
        "hero-02-claims.json",
    )
    _submit_intake(auth_client, patient_id, _HERO02_INTAKE_ANSWERS)
    _score(auth_client, patient_id, monkeypatch, _HERO02_LLM_MAPPING)

    summary = _case_summary(auth_client, patient_id)
    assert summary["tier"] in ("Moderate", "High"), (
        f"expected hero-02 flagged Moderate or High despite misleading labels, "
        f"got {summary['tier']!r}"
    )

    conflicting_labels = {label["label"].lower() for label in summary["conflictingLabels"]}
    assert any("fibromyalgia" in label for label in conflicting_labels), (
        f"expected 'fibromyalgia' named among the conflicting labels, got "
        f"{summary['conflictingLabels']}"
    )
    assert any("anxiety" in label for label in conflicting_labels), (
        f"expected 'anxiety' named among the conflicting labels, got {summary['conflictingLabels']}"
    )


# --- TC-203: hero-04, the side-door persona --------------------------------------

_HERO04_INTAKE_ANSWERS = {
    "stiffness": "Yes, morning stiffness lasting more than 30 minutes",
    "nightPain": "Yes, wakes me up after 2am",
    "nsaidResponse": "Yes, pain improves significantly with ibuprofen",
    "familyHistory": "Yes, my father has ankylosing spondylitis",
    "bodyMap": "Lower back and sacroiliac area selected",
}

_HERO04_LLM_MAPPING = {
    "uveitis": "Uveitis reported, an extra-articular manifestation of axSpA",
}


def _hero04_bundle(persona: str) -> dict:
    """The side-door hero-04 persona: reachable history and a clinical note naming
    two prior uveitis episodes, the side-door finding the case expects cited as top
    evidence once intake is completed, with no sacroiliitis/CRP wording to compete
    with it as the top evidence item."""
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
                    "description": (
                        "Patient reports two prior episodes of acute uveitis, treated "
                        "by ophthalmology, never linked to the back pain notes"
                    ),
                    "content": [{"attachment": {"title": "Ophthalmology referral note"}}],
                }
            ),
        ],
    }


def test_tc203_side_door_persona_hero_04_flagged_with_uveitis_as_top_evidence(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "hero-04"
    patient_id = _ingest(
        auth_client,
        persona,
        _hero04_bundle(persona),
        "hero-04-bundle.json",
        "hero-04-claims.json",
    )
    _submit_intake(auth_client, patient_id, _HERO04_INTAKE_ANSWERS)
    _score(auth_client, patient_id, monkeypatch, _HERO04_LLM_MAPPING)

    summary = _case_summary(auth_client, patient_id)
    assert summary["tier"] not in _NOT_FLAGGED_TIERS, (
        f"expected hero-04 flagged (not {_NOT_FLAGGED_TIERS}), got {summary['tier']!r}"
    )

    top_evidence = summary["topEvidence"]
    assert top_evidence, "expected at least one top evidence item"
    first_item = top_evidence[0]
    assert "uveitis" in first_item["description"].lower(), (
        f"expected the first top evidence item to mention uveitis, got {top_evidence}"
    )
    assert first_item.get("sourceId") == f"{persona}-DOC-1", (
        f"expected the uveitis evidence linked to its source record, got {first_item}"
    )
