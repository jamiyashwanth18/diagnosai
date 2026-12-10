"""Integration coverage for US-022: one-page case summary.

Calls GET /patients/{id}/case-summary to verify the top card shows the risk tier and
the top evidence items, each linked to its source (AC-054), and that the summary shows
evidence for and against, conflicting labels named, and the ASAS/SPARTAN criteria met
and missing (AC-055). Also covers related case summary and scoring behaviour named in
the reviewed test cases for this batch (AC-036 through AC-065): separate evidence
lists, named conflicting labels, evidence source links, look-alike personas, the
pluggable condition pack, the worklist hand-off, unauthenticated/invite-token access,
a non-existent patient, and the full ingest-to-summary pipeline timing.

Several cases describe the scoring engine's exact wording for a conflicting label, an
evidence item or a criterion (e.g. 'Elevated CRP', 'Age at onset 45', 'Sacroiliitis on
imaging'). POST /patients/{id}/score itself is called synchronously (200 with the
ScoreTriggerResponse directly), matching the approved contract
(frontend/src/api/openapi.json, ScoreTriggerResponse) and every other integration test
in this suite (test_us014/015/018/020/021/025); only the broken-pack error path in
test_us020_condition_pack.py observes a 202, which does not apply to the successful
scoring these cases describe.
"""

import json
import time
from contextlib import contextmanager
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.auth import USER_ROLE, ensure_user

_CREDENTIAL_ENV_VAR = "LLM_API_KEY"


def _entry(resource: dict) -> dict:
    return {"resource": resource}


def _claims_csv(persona: str, lines: int = 1) -> str:
    header = "claim_id,service_date,code,amount\n"
    rows = "\n".join(f"{persona}-claim-{i},2022-0{i}-01,R51,100.00" for i in range(1, lines + 1))
    return header + rows + "\n"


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


def _ingest_and_wait(auth_client: TestClient, persona: str, bundle: dict, lines: int = 1) -> str:
    job_id = _ingest(auth_client, persona, bundle, lines=lines)
    _await_ingest(auth_client, job_id)
    return _patient_id_for(auth_client, persona)


def _submit_intake(auth_client: TestClient, patient_id: str, answers: dict) -> None:
    response = auth_client.post(f"/patients/{patient_id}/intake", json=answers)
    assert response.status_code == 200, response.text
    assert response.json()["saved"] is True


def _make_fake_call_llm(mapping: dict):
    """Builds a stand-in for the live LLM call, the way the US-014/US-018/US-020/US-025
    integration tests do: a trigger substring in the lower-cased text produces its
    mapped hit phrase, so the summary's evidence wording is under the test's control
    rather than a live model's."""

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
    """Scores a patient the way every other sprint's integration tests for this
    endpoint do: POST /score answers 200 with the ScoreTriggerResponse directly."""
    monkeypatch.setenv(_CREDENTIAL_ENV_VAR, "api-key-DEMO-123")
    monkeypatch.setattr(
        "app.services._call_llm", _make_fake_call_llm(mapping or _DEFAULT_LLM_MAPPING)
    )
    response = auth_client.post(f"/patients/{patient_id}/score")
    assert response.status_code == 200, response.text
    return response.json()


def _case_summary(auth_client: TestClient, patient_id: str) -> dict:
    response = auth_client.get(f"/patients/{patient_id}/case-summary")
    assert response.status_code == 200, response.text
    return response.json()


def _patient_resource(persona: str, birth_date: str | None = None) -> dict:
    resource = {
        "resourceType": "Patient",
        "id": f"{persona}-patient",
        "identifier": [{"system": "urn:persona", "value": persona}],
    }
    if birth_date:
        resource["birthDate"] = birth_date
    return resource


def _mixed_evidence_bundle(persona: str) -> dict:
    """A persona with both a positive imaging finding (sacroiliitis on MRI, for
    evidence_for) and a non-alarming second encounter plus a negative document (for
    evidence_against), giving the engine both kinds of evidence to report."""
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
                    "description": "No morning stiffness reported, symptoms not worse after rest",
                    "content": [{"attachment": {"title": "Clinical note"}}],
                }
            ),
        ],
    }


_MIXED_INTAKE_ANSWERS = {
    "stiffness": "Yes, worse after rest",
    "nightPain": "No",
    "nsaidResponse": "Yes, improves with NSAIDs",
    "familyHistory": "No",
    "bodyMap": "Lower back and sacroiliac region marked",
}


def test_tc150_case_summary_returns_separate_evidence_for_and_evidence_against_lists(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "P-3301"
    patient_id = _ingest_and_wait(auth_client, persona, _mixed_evidence_bundle(persona), lines=2)
    _submit_intake(auth_client, patient_id, _MIXED_INTAKE_ANSWERS)
    _score_sync(auth_client, patient_id, monkeypatch)

    summary = _case_summary(auth_client, patient_id)
    evidence_for = summary["evidenceFor"]
    evidence_against = summary["evidenceAgainst"]

    assert len(evidence_for) >= 2, f"expected >= 2 evidence_for items, got {evidence_for}"
    assert len(evidence_against) >= 2, (
        f"expected >= 2 evidence_against items, got {evidence_against}"
    )

    for_descriptions = {item["description"] for item in evidence_for}
    against_descriptions = {item["description"] for item in evidence_against}
    assert for_descriptions.isdisjoint(against_descriptions), (
        f"evidence_for and evidence_against must be distinct lists, got {evidence_for} "
        f"and {evidence_against}"
    )


def _fibromyalgia_bundle(persona: str) -> dict:
    """A persona whose record carries a fibromyalgia condition, the conflicting label
    this case names, alongside enough reachable history to score."""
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
                    "id": f"{persona}-condition-fibro",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "Fibromyalgia"},
                }
            ),
        ],
    }


def _no_conflicting_label_bundle(persona: str) -> dict:
    """A persona with reachable history and no conflicting-label condition at all."""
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
        ],
    }


def test_tc152_case_summary_names_a_conflicting_label_with_its_explanation(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "P-3302"
    patient_id = _ingest_and_wait(auth_client, persona, _fibromyalgia_bundle(persona), lines=2)
    _submit_intake(auth_client, patient_id, _MIXED_INTAKE_ANSWERS)
    _score_sync(auth_client, patient_id, monkeypatch)

    summary = _case_summary(auth_client, patient_id)
    conflicting = summary["conflictingLabels"]
    fibromyalgia = next((c for c in conflicting if "fibromyalgia" in c["label"].lower()), None)
    assert fibromyalgia is not None, (
        f"expected a 'fibromyalgia' conflicting label, got {conflicting}"
    )
    assert fibromyalgia["explanation"], (
        f"expected an explanation of why fibromyalgia may not fully explain the findings, "
        f"got {fibromyalgia}"
    )


def test_tc154_no_conflicting_label_shown_when_none_exists_on_the_record(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "P-3303"
    patient_id = _ingest_and_wait(
        auth_client, persona, _no_conflicting_label_bundle(persona), lines=1
    )
    _submit_intake(auth_client, patient_id, _MIXED_INTAKE_ANSWERS)
    _score_sync(auth_client, patient_id, monkeypatch)

    summary = _case_summary(auth_client, patient_id)
    assert summary["conflictingLabels"] == [], (
        f"expected no conflicting label, got {summary['conflictingLabels']}"
    )


def test_tc155_every_evidence_item_links_to_its_specific_source_record(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "P-3301"
    patient_ref = f"Patient/{persona}-patient"
    bundle = {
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
                    "resourceType": "Observation",
                    "id": "Obs-9981",
                    "status": "final",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "CRP"},
                    "effectiveDateTime": "2022-02-01",
                    "valueQuantity": {"value": 18, "unit": "mg/L"},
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
        ],
    }
    patient_id = _ingest_and_wait(auth_client, persona, bundle, lines=2)
    _submit_intake(auth_client, patient_id, _MIXED_INTAKE_ANSWERS)
    _score_sync(auth_client, patient_id, monkeypatch)

    summary = _case_summary(auth_client, patient_id)
    all_evidence = summary["topEvidence"] + summary["evidenceFor"] + summary["evidenceAgainst"]
    assert all_evidence, "expected at least one evidence item in the case summary"
    for item in all_evidence:
        assert item.get("sourceId"), f"expected every evidence item to carry a sourceId, got {item}"

    evidence_for_obs_9981 = next(
        (item for item in summary["evidenceFor"] if item.get("sourceId") == "Obs-9981"), None
    )
    assert evidence_for_obs_9981 is not None, (
        f"expected an evidence_for item referencing Obs-9981, got {summary['evidenceFor']}"
    )

    resource_response = auth_client.get(f"/patients/{patient_id}/resources/Obs-9981")
    assert resource_response.status_code == 200, resource_response.text
    resource_body = resource_response.json()
    assert resource_body["id"] == "Obs-9981"
    assert resource_body["resourceType"] == "Observation"
    assert resource_body["source"]
    resource_text = json.dumps(resource_body["data"])
    assert "CRP" in resource_text
    assert "18" in resource_text


def _hero03_bundle(persona: str) -> dict:
    """The osteitis condensans ilii look-alike: reachable history with the
    look-alike condition recorded, but no sacroiliitis imaging wording and no
    elevated CRP, matching the Low/Moderate fixtures in test_us021_worklist.py."""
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
                    "id": f"{persona}-condition-ocd",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "Osteitis condensans ilii"},
                }
            ),
            _entry(
                {
                    "resourceType": "DiagnosticReport",
                    "id": f"{persona}-DR-1",
                    "status": "final",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "X-ray sacroiliac joints"},
                    "conclusion": "Sclerosis consistent with osteitis condensans ilii, no sacroiliitis",
                }
            ),
        ],
    }


_LOW_TIER_ANSWERS = {
    "stiffness": "No",
    "nightPain": "No",
    "nsaidResponse": "Don't know",
    "familyHistory": "Don't know",
    "bodyMap": "Lower back marked",
}


def test_tc161_score_osteitis_condensans_ilii_look_alike_persona_hero_03(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "hero-03"
    patient_id = _ingest_and_wait(auth_client, persona, _hero03_bundle(persona), lines=1)
    _submit_intake(auth_client, patient_id, _LOW_TIER_ANSWERS)
    _score_sync(auth_client, patient_id, monkeypatch)

    summary = _case_summary(auth_client, patient_id)
    assert summary["tier"] in ("Moderate", "Low"), (
        f"expected Moderate or Low, got {summary['tier']!r}"
    )
    assert summary["evidenceAgainst"], "expected counter-evidence against the axSpA flag"

    conflicting = summary["conflictingLabels"]
    alternative = next(
        (c for c in conflicting if "osteitis condensans ilii" in c["label"].lower()), None
    )
    assert alternative is not None, (
        f"expected osteitis condensans ilii named as the alternative, got {conflicting}"
    )


def _hero06_bundle(persona: str) -> dict:
    """The fibromyalgia look-alike: reachable history with the look-alike condition
    recorded, but no sacroiliitis imaging wording and no elevated CRP."""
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
                    "id": f"{persona}-condition-fibro",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "Fibromyalgia"},
                }
            ),
        ],
    }


def test_tc163_score_fibromyalgia_look_alike_persona_hero_06(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "hero-06"
    patient_id = _ingest_and_wait(auth_client, persona, _hero06_bundle(persona), lines=1)
    _submit_intake(auth_client, patient_id, _LOW_TIER_ANSWERS)
    _score_sync(auth_client, patient_id, monkeypatch)

    summary = _case_summary(auth_client, patient_id)
    assert summary["tier"] in ("Low", "Moderate"), (
        f"expected Low or Moderate, got {summary['tier']!r}"
    )
    assert summary["tier"] != "High"
    assert summary["evidenceAgainst"], "expected counter-evidence against the axSpA flag"


_RICH_POSITIVE_ANSWERS = {
    "stiffness": "Yes, worse after rest, inflammatory pattern",
    "nightPain": "Wakes me at night",
    "nsaidResponse": "Improves with NSAIDs",
    "familyHistory": "Father diagnosed with ankylosing spondylitis",
    "bodyMap": "Lower back and sacroiliac region marked",
}


def _axspa_rich_bundle(persona: str) -> dict:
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


def test_tc134_axspa_pack_drives_rules_signals_and_criteria_during_scoring(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "patient-hero-01"
    patient_id = _ingest_and_wait(auth_client, persona, _axspa_rich_bundle(persona), lines=2)
    _submit_intake(auth_client, patient_id, _RICH_POSITIVE_ANSWERS)
    _score_sync(auth_client, patient_id, monkeypatch)

    summary = _case_summary(auth_client, patient_id)
    assert summary["tier"] in ("High", "Moderate", "Low", "Insufficient history")

    criterion_names = {c["criterion"] for c in summary["criteria"]}
    assert criterion_names, "expected ASAS/SPARTAN criteria from the axSpA pack"
    assert "Inflammatory back pain" in criterion_names, (
        f"expected the axSpA pack's own criterion names, got {criterion_names}"
    )
    assert "Elevated marker X" not in criterion_names
    assert "Symptom Y reported" not in criterion_names


_VALID_DEMO_CONDITION_X_CONFIG = {
    "name": "demo-condition-X",
    "criteria": [
        {"name": "Elevated marker X", "weight": 0.6},
        {"name": "Symptom Y reported", "weight": 0.4},
    ],
    "signals": {
        "marker_x_elevated": {"input": "marker_x", "type": "boolean"},
        "symptom_y_positive": {"input": "symptom_y", "type": "positive_answer"},
    },
    "rules": {
        "Elevated marker X": ["marker_x_elevated"],
        "Symptom Y reported": ["symptom_y_positive"],
    },
    "thresholds": {"high": 0.5, "moderate": 0.25},
    "scoring": {"min_criteria_met_to_score": 1},
}


@contextmanager
def _supplied_demo_condition_x_pack():
    """Drops demo-condition-X.json, a complete configuration for a brand-new
    condition, next to the built-in packs (app/conditions/packs/), the way a newly
    supplied condition pack configuration would land, with no change to the
    application's core code, then removes it again."""
    import app.conditions.packs as packs_package

    packs_dir = Path(packs_package.__file__).parent
    config_path = packs_dir / "demo-condition-X.json"
    config_path.write_text(json.dumps(_VALID_DEMO_CONDITION_X_CONFIG))
    try:
        yield config_path
    finally:
        config_path.unlink(missing_ok=True)


def test_tc137_a_new_condition_pack_configuration_can_be_loaded_and_scored(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "patient-demo-02"
    patient_id = _ingest_and_wait(auth_client, persona, _axspa_rich_bundle(persona), lines=2)
    _submit_intake(auth_client, patient_id, _RICH_POSITIVE_ANSWERS)

    with _supplied_demo_condition_x_pack():
        _score_sync(auth_client, patient_id, monkeypatch)
        summary = _case_summary(auth_client, patient_id)

    criterion_names = {c["criterion"] for c in summary["criteria"]}
    assert criterion_names, "expected the engine to score demo-02 using a pack's own criteria"
    axspa_only_criteria = {"Inflammatory back pain"}
    assert not (criterion_names & axspa_only_criteria), (
        f"expected demo-condition-X's own criteria, distinct from the axSpA set, got {criterion_names}"
    )


def test_tc130_selected_worklist_patients_case_summary_can_be_retrieved(
    client: TestClient, db_session: Session, monkeypatch
) -> None:
    email = "alice@clinic.com"
    pw = "Clinic-Pass-9f2a"
    ensure_user(db_session, email=email, password=pw, role=USER_ROLE)
    login_response = client.post("/auth/login", json={"email": email, "password": pw})
    assert login_response.status_code == 200, login_response.text
    tok = login_response.json()["token"]
    client.headers["Authorization"] = f"Bearer {tok}"

    persona = "P-9001"
    patient_id = _ingest_and_wait(client, persona, _axspa_rich_bundle(persona), lines=2)
    _submit_intake(client, patient_id, _RICH_POSITIVE_ANSWERS)
    _score_sync(client, patient_id, monkeypatch)

    worklist_response = client.get("/worklist", params={"page": 1, "page_size": 20})
    assert worklist_response.status_code == 200, worklist_response.text
    worklist = worklist_response.json()
    row_ids = [row["patientId"] for row in worklist["rows"]]
    assert patient_id in row_ids, f"expected {patient_id} in the worklist rows, got {row_ids}"

    summary = _case_summary(client, patient_id)
    assert summary["tier"]
    assert summary["topEvidence"]
    assert "evidenceFor" in summary
    assert "evidenceAgainst" in summary
    assert "criteria" in summary
    assert "suggestedWorkup" in summary


# Matches test_ac033_rich_evidence_scores_high in backend/tests/unit/test_scoring_service.py
# and _high_evidence_bundle/_HIGH_TIER_ANSWERS in test_us018_workup_outcome.py: 2 encounters, a
# sacroiliitis DiagnosticReport and an elevated CRP Observation, with fully positive intake
# answers, is the fixture this suite's other tests prove scores exactly to tier High.
_HIGH_TIER_ANSWERS = {
    "stiffness": "Yes, worse after rest",
    "nightPain": "Yes, wakes me at night",
    "nsaidResponse": "Yes, improves with NSAIDs",
    "familyHistory": "Yes, father diagnosed",
    "bodyMap": "Lower back and hips marked",
}


def test_tc168_case_summary_returns_tier_and_top_evidence(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "P-7010"
    patient_ref = f"Patient/{persona}-patient"
    bundle = {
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
                    "resourceType": "DiagnosticReport",
                    "id": "R-2031",
                    "status": "final",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "MRI sacroiliac joints"},
                    "conclusion": "Sacroiliitis on MRI, bilateral, consistent with inflammatory back pain",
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
    mapping = {
        "sacroiliitis on mri": "Sacroiliitis on MRI",
        "inflammatory back pain": "Inflammatory back pain reported",
    }
    patient_id = _ingest_and_wait(auth_client, persona, bundle, lines=2)
    _submit_intake(auth_client, patient_id, _HIGH_TIER_ANSWERS)
    _score_sync(auth_client, patient_id, monkeypatch, mapping=mapping)

    summary = _case_summary(auth_client, patient_id)
    assert summary["tier"] == "High", f"expected tier High, got {summary['tier']!r}"
    top_evidence = summary["topEvidence"]
    assert top_evidence, "expected at least one top evidence item"
    sacroiliitis_item = next(
        (item for item in top_evidence if "Sacroiliitis on MRI" in item["description"]), None
    )
    assert sacroiliitis_item is not None, (
        f"expected a top evidence item mentioning 'Sacroiliitis on MRI', got {top_evidence}"
    )


def test_tc169_unauthenticated_request_to_case_summary_is_rejected(
    auth_client: TestClient, client: TestClient, monkeypatch
) -> None:
    persona = "P-7010"
    patient_id = _ingest_and_wait(auth_client, persona, _axspa_rich_bundle(persona), lines=2)
    _submit_intake(auth_client, patient_id, _RICH_POSITIVE_ANSWERS)
    _score_sync(auth_client, patient_id, monkeypatch)

    response = client.get(f"/patients/{patient_id}/case-summary")

    assert response.status_code == 401, response.text
    body_text = response.text.lower()
    assert "tier" not in body_text
    assert "evidencefor" not in body_text


def test_tc170_top_evidence_item_links_to_its_exact_source_record(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "P-7010"
    patient_ref = f"Patient/{persona}-patient"
    bundle = {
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
                    "resourceType": "DiagnosticReport",
                    "id": "R-2031",
                    "status": "final",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "MRI sacroiliac joints"},
                    "conclusion": "Sacroiliitis on MRI, bilateral, consistent with inflammatory back pain",
                }
            ),
        ],
    }
    mapping = {
        "sacroiliitis on mri": "Sacroiliitis on MRI",
        "inflammatory back pain": "Inflammatory back pain reported",
    }
    patient_id = _ingest_and_wait(auth_client, persona, bundle, lines=2)
    _submit_intake(auth_client, patient_id, _RICH_POSITIVE_ANSWERS)
    _score_sync(auth_client, patient_id, monkeypatch, mapping=mapping)

    summary = _case_summary(auth_client, patient_id)
    top_evidence = summary["topEvidence"]
    sacroiliitis_item = next(
        (item for item in top_evidence if "Sacroiliitis on MRI" in item["description"]), None
    )
    assert sacroiliitis_item is not None, (
        f"expected a top evidence item mentioning 'Sacroiliitis on MRI', got {top_evidence}"
    )
    assert sacroiliitis_item["sourceId"] == "R-2031"

    resource_response = auth_client.get(f"/patients/{patient_id}/resources/R-2031")
    assert resource_response.status_code == 200, resource_response.text
    resource_body = resource_response.json()
    assert resource_body["resourceType"] == "DiagnosticReport"
    resource_text = json.dumps(resource_body["data"])
    assert "Sacroiliitis" in resource_text


def test_tc172_patient_side_invite_token_cannot_read_the_clinician_case_summary(
    auth_client: TestClient, client: TestClient, monkeypatch
) -> None:
    persona = "P-7010"
    patient_id = _ingest_and_wait(auth_client, persona, _axspa_rich_bundle(persona), lines=2)
    _submit_intake(auth_client, patient_id, _RICH_POSITIVE_ANSWERS)
    _score_sync(auth_client, patient_id, monkeypatch)

    response = client.get(
        f"/patients/{patient_id}/case-summary",
        headers={"Authorization": "INVITE-TOKEN-7010"},
    )

    assert response.status_code in (401, 403), response.text
    body_text = response.text.lower()
    assert "tier" not in body_text
    assert "evidencefor" not in body_text


_MODERATE_FIBRO_INTAKE_ANSWERS = {
    "stiffness": "Yes, worse after rest",
    "nightPain": "No",
    "nsaidResponse": "Yes, improves with NSAIDs",
    "familyHistory": "No",
    "bodyMap": "Lower back marked",
}


def test_tc173_case_summary_returns_evidence_conflicting_label_and_criteria(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "P-7042"
    patient_ref = f"Patient/{persona}-patient"
    bundle = {
        "resourceType": "Bundle",
        "type": "collection",
        "entry": [
            _entry(_patient_resource(persona, birth_date="1978-01-01")),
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
                    "resourceType": "Observation",
                    "id": f"{persona}-crp-1",
                    "status": "final",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "CRP"},
                    "effectiveDateTime": "2022-02-01",
                    "valueQuantity": {"value": 20, "unit": "mg/L"},
                }
            ),
            _entry(
                {
                    "resourceType": "DiagnosticReport",
                    "id": f"{persona}-DR-1",
                    "status": "final",
                    "subject": {"reference": patient_ref},
                    "code": {"text": "MRI sacroiliac joints"},
                    "conclusion": "Sacroiliitis on imaging, bilateral",
                }
            ),
            _entry(
                {
                    "resourceType": "DocumentReference",
                    "id": f"{persona}-DOC-1",
                    "status": "current",
                    "subject": {"reference": patient_ref},
                    "description": "Elevated CRP noted on recent labs; age at onset 45",
                    "content": [{"attachment": {"title": "Clinical note"}}],
                }
            ),
        ],
    }
    mapping = {
        "elevated crp": "Elevated CRP",
        "age at onset 45": "Age at onset 45",
        "sacroiliitis on imaging": "Sacroiliitis on imaging reported",
    }
    patient_id = _ingest_and_wait(auth_client, persona, bundle, lines=3)
    _submit_intake(auth_client, patient_id, _MODERATE_FIBRO_INTAKE_ANSWERS)
    _score_sync(auth_client, patient_id, monkeypatch, mapping=mapping)

    summary = _case_summary(auth_client, patient_id)

    evidence_for_text = " ".join(item["description"] for item in summary["evidenceFor"])
    assert "Elevated CRP" in evidence_for_text, (
        f"expected 'Elevated CRP' in evidence_for, got {summary['evidenceFor']}"
    )

    conflicting = summary["conflictingLabels"]
    fibromyalgia = next((c for c in conflicting if "fibromyalgia" in c["label"].lower()), None)
    assert fibromyalgia is not None, (
        f"expected the conflicting label 'Fibromyalgia', got {conflicting}"
    )
    assert fibromyalgia["explanation"]

    criteria = summary["criteria"]
    met_names = {c["criterion"] for c in criteria if c["met"] is True}
    missing_names = {c["criterion"] for c in criteria if c["met"] is False}
    assert met_names, f"expected at least one criterion met, got {criteria}"
    assert missing_names, f"expected at least one criterion missing, got {criteria}"


def test_tc174_case_summary_for_a_non_existent_patient_is_rejected(
    auth_client: TestClient,
) -> None:
    response = auth_client.get("/patients/P-9999/case-summary")

    assert response.status_code == 404, response.text
    body_text = response.text.lower()
    assert "evidencefor" not in body_text
    assert "criteria" not in body_text


def test_tc159_full_ingest_to_summary_pipeline_completes_under_60_seconds(
    auth_client: TestClient, monkeypatch
) -> None:
    persona = "hero-01"
    bundle = _axspa_rich_bundle(persona)
    claims_content = _claims_csv(persona, lines=2)

    started_at = time.monotonic()

    ingest_response = auth_client.post(
        "/ingest",
        data={"persona": persona},
        files={
            "bundle": ("hero-01-bundle.json", json.dumps(bundle), "application/json"),
            "claims": ("hero-01-claims.json", claims_content, "text/csv"),
        },
    )
    assert ingest_response.status_code == 202, ingest_response.text
    job_id = ingest_response.json()["jobId"]

    _await_ingest(auth_client, job_id)
    patient_id = _patient_id_for(auth_client, persona)
    _submit_intake(auth_client, patient_id, _RICH_POSITIVE_ANSWERS)

    monkeypatch.setenv(_CREDENTIAL_ENV_VAR, "api-key-DEMO-123")
    monkeypatch.setattr("app.services._call_llm", _make_fake_call_llm(_DEFAULT_LLM_MAPPING))
    score_response = auth_client.post(f"/patients/{patient_id}/score")
    assert score_response.status_code == 200, score_response.text

    summary = _case_summary(auth_client, patient_id)
    elapsed = time.monotonic() - started_at
    assert summary["tier"]
    assert summary["topEvidence"]
    assert "evidenceFor" in summary
    assert "evidenceAgainst" in summary
    assert summary["criteria"]
    assert "suggestedWorkup" in summary
    assert elapsed < 60, f"expected the full pipeline to finish under 60 seconds, took {elapsed}"
