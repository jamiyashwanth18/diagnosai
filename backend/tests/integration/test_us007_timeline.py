"""Integration coverage for US-007: merged chronological timeline.

Ingests personas with records and claims across multiple providers, then checks the
timeline endpoint's merge into one date-ordered list (AC-018), the date and source tag
on each item - Record, Insurance claim or You told us (AC-019), and the visible marking
of a gap in sparse reachable history (AC-020).
"""

import json
from datetime import UTC, datetime

from fastapi.testclient import TestClient


def _patient_resource(persona: str) -> dict:
    return {
        "resourceType": "Patient",
        "id": f"{persona}-patient",
        "identifier": [{"system": "urn:persona", "value": persona}],
    }


def _condition(persona: str, suffix: str, recorded_date: str, provider: str) -> dict:
    patient_ref = f"Patient/{persona}-patient"
    return {
        "resourceType": "Condition",
        "id": f"{persona}-condition-{suffix}",
        "subject": {"reference": patient_ref},
        "recordedDate": recorded_date,
        "recorder": {"display": provider},
        "code": {"text": "Ankylosing spondylitis"},
    }


def _bundle(persona: str, conditions: list[dict]) -> dict:
    entries = [{"resource": _patient_resource(persona)}]
    entries.extend({"resource": c} for c in conditions)
    return {"resourceType": "Bundle", "type": "collection", "entry": entries}


def _claims_csv(rows: list[tuple[str, str]]) -> str:
    """rows: list of (claim_id, service_date) pairs."""
    header = "claim_id,service_date,code,amount\n"
    body = "\n".join(f"{claim_id},{service_date},R51,100.00" for claim_id, service_date in rows)
    return header + (body + "\n" if body else "")


def _ingest(
    auth_client: TestClient,
    persona: str,
    bundle: dict,
    claims_content: str,
    bundle_name: str,
    claims_name: str,
):
    return auth_client.post(
        "/ingest",
        data={"persona": persona},
        files={
            "bundle": (bundle_name, json.dumps(bundle), "application/json"),
            "claims": (claims_name, claims_content, "text/csv"),
        },
    )


def _ingest_and_complete(
    auth_client: TestClient,
    persona: str,
    bundle: dict,
    claims_content: str,
    bundle_name: str,
    claims_name: str,
) -> str:
    response = _ingest(auth_client, persona, bundle, claims_content, bundle_name, claims_name)
    assert response.status_code == 202, response.text
    job_id = response.json()["jobId"]
    status_response = auth_client.get(f"/ingest/{job_id}")
    assert status_response.status_code == 200, status_response.text
    assert status_response.json()["status"] == "completed"

    patients_response = auth_client.get("/patients")
    assert patients_response.status_code == 200, patients_response.text
    patient = next(p for p in patients_response.json()["patients"] if p.get("personaId") == persona)
    return patient["id"]


def _parse_date(value: str):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def test_tc080_merged_timeline_returned_in_chronological_order_across_providers(
    auth_client: TestClient,
) -> None:
    persona = "P-3001"
    bundle = _bundle(
        persona,
        [
            _condition(persona, "a", "2021-05-10", "Provider A"),
            _condition(persona, "b", "2022-02-14", "Provider B"),
        ],
    )
    claims_content = _claims_csv([(f"{persona}-claim-1", "2021-11-01")])

    patient_id = _ingest_and_complete(
        auth_client,
        persona,
        bundle,
        claims_content,
        "maria-fhir.json",
        "maria-claims.csv",
    )

    timeline_response = auth_client.get(f"/patients/{patient_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    timeline = timeline_response.json()["timeline"]
    assert len(timeline) >= 3

    dates = [_parse_date(item["date"]) for item in timeline]
    assert dates == sorted(dates)

    expected_order = [
        datetime(2021, 5, 10, tzinfo=UTC),
        datetime(2021, 11, 1, tzinfo=UTC),
        datetime(2022, 2, 14, tzinfo=UTC),
    ]
    actual_relevant = [d for d in dates if d.date() in {e.date() for e in expected_order}]
    assert [d.date() for d in actual_relevant] == [e.date() for e in expected_order]


def test_tc081_timeline_request_for_unknown_patient_is_rejected(
    auth_client: TestClient,
) -> None:
    timeline_response = auth_client.get("/patients/P-9999/timeline")

    assert timeline_response.status_code == 404, timeline_response.text


def test_tc083_each_timeline_item_carries_a_date_and_correct_source_tag(
    auth_client: TestClient,
) -> None:
    persona = "P-3001"
    bundle = _bundle(
        persona,
        [_condition(persona, "a", "2021-05-10", "Provider A")],
    )
    claims_content = _claims_csv([(f"{persona}-claim-1", "2021-11-01")])

    patient_id = _ingest_and_complete(
        auth_client,
        persona,
        bundle,
        claims_content,
        "maria-fhir.json",
        "maria-claims.csv",
    )

    # The endpoint's approved contract (IntakeSubmitRequest, from US-009/AC-023)
    # requires the five structured intake topics, not a free-form question/answer
    # pair. The joint-pain answer from the case is carried in one of those topics
    # so the test still proves the point the case cares about: the timeline date
    # for the intake item comes from the submission time, not a date mentioned in
    # the answer text ("since March 2022").
    intake_answers = {
        "stiffness": "Yes, since March 2022",
        "nightPain": "No",
        "nsaidResponse": "Not tried",
        "familyHistory": "None reported",
        "bodyMap": "Joints marked",
    }

    before_submit = datetime.now(UTC)
    intake_response = auth_client.post(
        f"/patients/{patient_id}/intake",
        json=intake_answers,
    )
    assert intake_response.status_code == 200, intake_response.text
    assert intake_response.json()["saved"] is True
    after_submit = datetime.now(UTC)

    timeline_response = auth_client.get(f"/patients/{patient_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    timeline = timeline_response.json()["timeline"]

    record_item = next(item for item in timeline if item["source"] == "Record")
    claim_item = next(item for item in timeline if item["source"] == "Insurance claim")
    intake_item = next(item for item in timeline if item["source"] == "You told us")

    assert _parse_date(record_item["date"]).date() == datetime(2021, 5, 10).date()
    assert _parse_date(claim_item["date"]).date() == datetime(2021, 11, 1).date()

    intake_date = _parse_date(intake_item["date"])
    assert before_submit <= intake_date <= after_submit
    # Not a date extracted from the answer text ("March 2022").
    assert intake_date.date() != datetime(2022, 3, 1).date()


def test_tc085_timeline_marks_a_large_gap_in_sparse_reachable_history(
    auth_client: TestClient,
) -> None:
    persona = "P-3002"
    bundle = _bundle(
        persona,
        [
            _condition(persona, "a", "2015-03-01", "Provider A"),
            _condition(persona, "b", "2023-07-15", "Provider A"),
        ],
    )
    claims_content = _claims_csv([])

    patient_id = _ingest_and_complete(
        auth_client,
        persona,
        bundle,
        claims_content,
        "luis-fhir.json",
        "luis-claims.csv",
    )

    timeline_response = auth_client.get(f"/patients/{patient_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    body = timeline_response.json()
    timeline = body["timeline"]
    assert len(timeline) == 2

    gaps = body.get("gaps", [])
    assert gaps, "expected the sparse stretch between the two records to be marked as a gap"
    matching_gap = next(
        (
            gap
            for gap in gaps
            if _parse_date(gap["start"]).date() == datetime(2015, 3, 1).date()
            and _parse_date(gap["end"]).date() == datetime(2023, 7, 15).date()
        ),
        None,
    )
    assert matching_gap is not None, gaps
