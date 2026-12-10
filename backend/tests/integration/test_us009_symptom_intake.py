"""Integration coverage for US-009: one-question-per-screen symptom intake.

Ingests a patient persona, then submits the intake's five required topics through
POST /patients/{id}/intake, checking that the answers are stored as patient-reported
data tagged 'You told us' and added to the timeline (AC-023, AC-024, AC-025, AC-026).
"""

import json

from fastapi.testclient import TestClient

_FULL_ANSWERS = {
    "stiffness": "Yes, worse after rest",
    "nightPain": "Wakes me at night",
    "nsaidResponse": "Improves with NSAIDs",
    "familyHistory": "Father diagnosed with ankylosing spondylitis",
    "bodyMap": "Lower back and hips marked",
}


def _patient_resource(persona: str) -> dict:
    return {
        "resourceType": "Patient",
        "id": f"{persona}-patient",
        "identifier": [{"system": "urn:persona", "value": persona}],
    }


def _bundle(persona: str) -> dict:
    return {
        "resourceType": "Bundle",
        "type": "collection",
        "entry": [{"resource": _patient_resource(persona)}],
    }


def _claims_csv(persona: str) -> str:
    header = "claim_id,service_date,code,amount\n"
    return header + f"{persona}-claim-1,2022-01-01,R51,100.00\n"


def _ingest_patient(auth_client: TestClient, persona: str) -> str:
    """Ingests a minimal persona bundle and returns the resulting patient id."""
    ingest_response = auth_client.post(
        "/ingest",
        data={"persona": persona},
        files={
            "bundle": (f"persona-{persona}.json", json.dumps(_bundle(persona)), "application/json"),
            "claims": (f"claims-{persona}.csv", _claims_csv(persona), "text/csv"),
        },
    )
    assert ingest_response.status_code == 202, ingest_response.text
    job_id = ingest_response.json()["jobId"]

    status_response = auth_client.get(f"/ingest/{job_id}")
    assert status_response.status_code == 200, status_response.text
    assert status_response.json()["status"] == "completed"

    patients_response = auth_client.get("/patients")
    assert patients_response.status_code == 200, patients_response.text
    patient = next(p for p in patients_response.json()["patients"] if p.get("personaId") == persona)
    return patient["id"]


def test_tc087_submit_intake_answers_covering_all_five_required_topics(
    auth_client: TestClient,
) -> None:
    patient_id = _ingest_patient(auth_client, "P-7824")

    intake_response = auth_client.post(
        f"/patients/{patient_id}/intake",
        json=_FULL_ANSWERS,
    )
    assert intake_response.status_code == 200, intake_response.text
    assert intake_response.json()["saved"] is True

    timeline_response = auth_client.get(f"/patients/{patient_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    intake_item = next(
        item for item in timeline_response.json()["timeline"] if item["source"] == "You told us"
    )

    resource_response = auth_client.get(
        f"/patients/{patient_id}/resources/{intake_item['resourceId']}"
    )
    assert resource_response.status_code == 200, resource_response.text
    data = resource_response.json()["data"]
    for key, value in _FULL_ANSWERS.items():
        assert data.get(key) == value


def test_tc089_intake_submission_missing_a_required_topic_is_rejected(
    auth_client: TestClient,
) -> None:
    patient_id = _ingest_patient(auth_client, "P-7824")

    incomplete_answers = {k: v for k, v in _FULL_ANSWERS.items() if k != "bodyMap"}

    intake_response = auth_client.post(
        f"/patients/{patient_id}/intake",
        json=incomplete_answers,
    )
    assert intake_response.status_code == 422, intake_response.text
    detail = str(intake_response.json())
    assert "bodyMap" in detail or "bodymap" in detail.lower()

    timeline_response = auth_client.get(f"/patients/{patient_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    assert all(item["source"] != "You told us" for item in timeline_response.json()["timeline"])


def test_tc090_why_we_ask_explanation_text_is_not_persisted_with_stored_answers(
    auth_client: TestClient,
) -> None:
    patient_id = _ingest_patient(auth_client, "P-7824")

    answers_with_explanations = dict(_FULL_ANSWERS)
    answers_with_explanations["stiffnessWhyWeAsk"] = (
        "We ask about stiffness to check for inflammatory patterns"
    )
    answers_with_explanations["nightPainWhyWeAsk"] = (
        "We ask about night pain because it can signal inflammation"
    )

    intake_response = auth_client.post(
        f"/patients/{patient_id}/intake",
        json=answers_with_explanations,
    )
    assert intake_response.status_code == 200, intake_response.text
    assert intake_response.json()["saved"] is True

    timeline_response = auth_client.get(f"/patients/{patient_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    intake_item = next(
        item for item in timeline_response.json()["timeline"] if item["source"] == "You told us"
    )

    resource_response = auth_client.get(
        f"/patients/{patient_id}/resources/{intake_item['resourceId']}"
    )
    assert resource_response.status_code == 200, resource_response.text
    data = resource_response.json()["data"]
    for key, value in _FULL_ANSWERS.items():
        assert data.get(key) == value
    assert "stiffnessWhyWeAsk" not in data
    assert "nightPainWhyWeAsk" not in data
    assert len(data) == len(_FULL_ANSWERS)


def test_tc092_all_accumulated_answers_are_retrievable_intact_after_final_submission(
    auth_client: TestClient,
) -> None:
    patient_id = _ingest_patient(auth_client, "P-7824")

    answers = {
        "stiffness": "Worse in the mornings, improves after moving",
        "nightPain": "Occasionally wakes me after 2am",
        "nsaidResponse": "Pain clears within an hour of ibuprofen",
        "familyHistory": "Aunt has psoriatic arthritis",
        "bodyMap": "Lower back, both hips and left knee marked",
    }

    intake_response = auth_client.post(
        f"/patients/{patient_id}/intake",
        json=answers,
    )
    assert intake_response.status_code == 200, intake_response.text
    assert intake_response.json()["saved"] is True

    timeline_response = auth_client.get(f"/patients/{patient_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    intake_item = next(
        item for item in timeline_response.json()["timeline"] if item["source"] == "You told us"
    )

    resource_response = auth_client.get(
        f"/patients/{patient_id}/resources/{intake_item['resourceId']}"
    )
    assert resource_response.status_code == 200, resource_response.text
    data = resource_response.json()["data"]
    for key, value in answers.items():
        assert data.get(key) == value


def test_tc095_completed_intake_is_tagged_you_told_us_and_added_to_the_timeline(
    auth_client: TestClient,
) -> None:
    patient_id = _ingest_patient(auth_client, "P-7824")

    intake_response = auth_client.post(
        f"/patients/{patient_id}/intake",
        json=_FULL_ANSWERS,
    )
    assert intake_response.status_code == 200, intake_response.text
    assert intake_response.json()["saved"] is True

    timeline_response = auth_client.get(f"/patients/{patient_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    timeline = timeline_response.json()["timeline"]

    intake_item = next(item for item in timeline if item["source"] == "You told us")
    assert intake_item is not None

    dates = [item["date"] for item in timeline]
    assert dates == sorted(dates)


def test_tc096_intake_submission_for_a_non_existent_patient_is_rejected_and_timeline_unaffected(
    auth_client: TestClient,
) -> None:
    intake_response = auth_client.post(
        "/patients/P-9999/intake",
        json=_FULL_ANSWERS,
    )
    assert intake_response.status_code == 404, intake_response.text

    timeline_response = auth_client.get("/patients/P-9999/timeline")
    assert timeline_response.status_code == 404, timeline_response.text
