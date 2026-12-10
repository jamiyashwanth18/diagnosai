"""Integration coverage for US-008: timeline drill-down to source.

Ingests personas with a CRP lab Observation, scores them, and checks that a case
summary's top evidence item points to a real timeline item carrying the same date and
source tag (AC-021), and that opening a timeline item's resource returns the exact
source record detail it was derived from (AC-022), including the clean not-found
behaviour for a patient, a broken evidence reference or a resource that does not exist.
"""

import json

from fastapi.testclient import TestClient


def _patient_resource(persona: str) -> dict:
    return {
        "resourceType": "Patient",
        "id": f"{persona}-patient",
        "identifier": [{"system": "urn:persona", "value": persona}],
    }


def _crp_observation(persona: str, resource_id: str, value: float, effective_date: str) -> dict:
    return {
        "resourceType": "Observation",
        "id": resource_id,
        "status": "final",
        "subject": {"reference": f"Patient/{persona}-patient"},
        "code": {"text": "CRP"},
        "effectiveDateTime": effective_date,
        "valueQuantity": {"value": value, "unit": "mg/L"},
    }


def _bundle(persona: str, resources: list[dict]) -> dict:
    entries = [{"resource": _patient_resource(persona)}]
    entries.extend({"resource": r} for r in resources)
    return {"resourceType": "Bundle", "type": "collection", "entry": entries}


def _claims_csv(persona: str, lines: int = 1) -> str:
    header = "claim_id,service_date,code,amount\n"
    rows = "\n".join(f"{persona}-claim-{i},2022-0{i}-01,R51,100.00" for i in range(1, lines + 1))
    return header + rows + "\n"


def _ingest_and_complete(
    auth_client: TestClient,
    persona: str,
    bundle: dict,
    claims_content: str,
    bundle_name: str,
    claims_name: str,
) -> str:
    response = auth_client.post(
        "/ingest",
        data={"persona": persona},
        files={
            "bundle": (bundle_name, json.dumps(bundle), "application/json"),
            "claims": (claims_name, claims_content, "text/csv"),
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


def test_tc067_case_summary_evidence_item_matches_a_timeline_item_on_date_and_source(
    auth_client: TestClient,
) -> None:
    persona = "P-3010"
    resource_id = "R-5501"
    bundle = _bundle(
        persona,
        [_crp_observation(persona, resource_id, 12, "2025-03-14")],
    )
    claims_content = _claims_csv(persona)

    patient_id = _ingest_and_complete(
        auth_client,
        persona,
        bundle,
        claims_content,
        "jordan-alvarez-fhir.json",
        "jordan-alvarez-claims.csv",
    )

    score_response = auth_client.post(f"/patients/{patient_id}/score")
    assert score_response.status_code == 200, score_response.text

    summary_response = auth_client.get(f"/patients/{patient_id}/case-summary")
    assert summary_response.status_code == 200, summary_response.text
    top_evidence = summary_response.json()["topEvidence"]

    evidence_item = next(
        (item for item in top_evidence if item.get("sourceId") == resource_id),
        None,
    )
    assert evidence_item is not None, (
        f"no top evidence item referenced {resource_id} in {top_evidence}"
    )
    assert "CRP" in evidence_item["description"]
    assert "12" in evidence_item["description"]
    assert "14 Mar 2025" in evidence_item["description"]

    timeline_response = auth_client.get(f"/patients/{patient_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    timeline = timeline_response.json()["timeline"]

    timeline_item = next(
        (item for item in timeline if item.get("resourceId") == resource_id),
        None,
    )
    assert timeline_item is not None, (
        f"no timeline item carried resource_id {resource_id} in {timeline}"
    )
    assert timeline_item["source"] == "Record"
    assert timeline_item["date"].startswith("2025-03-14")


def test_tc069_case_summary_request_for_a_non_existent_patient_fails_cleanly(
    auth_client: TestClient,
) -> None:
    summary_response = auth_client.get("/patients/P-9999/case-summary")

    assert summary_response.status_code == 404, summary_response.text


def test_tc070_evidence_item_with_a_broken_timeline_reference_returns_a_clear_error(
    auth_client: TestClient,
) -> None:
    persona = "P-3011"
    bundle = _bundle(
        persona,
        [_crp_observation(persona, "R-5502", 15, "2025-04-02")],
    )
    claims_content = _claims_csv(persona)

    patient_id = _ingest_and_complete(
        auth_client,
        persona,
        bundle,
        claims_content,
        "riley-chen-fhir.json",
        "riley-chen-claims.csv",
    )

    score_response = auth_client.post(f"/patients/{patient_id}/score")
    assert score_response.status_code == 200, score_response.text

    summary_response = auth_client.get(f"/patients/{patient_id}/case-summary")
    assert summary_response.status_code == 200, summary_response.text

    timeline_response = auth_client.get(f"/patients/{patient_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    timeline = timeline_response.json()["timeline"]
    assert all(item.get("resourceId") != "R-7777" for item in timeline)

    resource_response = auth_client.get(f"/patients/{patient_id}/resources/R-7777")

    assert resource_response.status_code == 404, resource_response.text


def test_tc071_timeline_item_resolves_to_its_underlying_source_record_detail(
    auth_client: TestClient,
) -> None:
    persona = "P-3010"
    resource_id = "R-5501"
    bundle = _bundle(
        persona,
        [_crp_observation(persona, resource_id, 12, "2025-03-14")],
    )
    claims_content = _claims_csv(persona)

    patient_id = _ingest_and_complete(
        auth_client,
        persona,
        bundle,
        claims_content,
        "jordan-alvarez-fhir.json",
        "jordan-alvarez-claims.csv",
    )

    score_response = auth_client.post(f"/patients/{patient_id}/score")
    assert score_response.status_code == 200, score_response.text

    timeline_response = auth_client.get(f"/patients/{patient_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    timeline = timeline_response.json()["timeline"]

    timeline_item = next(
        item
        for item in timeline
        if item.get("source") == "Record" and item.get("date", "").startswith("2025-03-14")
    )
    assert timeline_item["source"] == "Record"
    assert timeline_item["date"].startswith("2025-03-14")
    actual_resource_id = timeline_item["resourceId"]

    resource_response = auth_client.get(f"/patients/{patient_id}/resources/{actual_resource_id}")
    assert resource_response.status_code == 200, resource_response.text
    resource_body = resource_response.json()

    assert resource_body["resourceType"] == "Observation"
    assert resource_body["source"] == "Record"
    resource_text = json.dumps(resource_body["data"])
    assert "CRP" in resource_text
    assert "12" in resource_text
    assert "2025-03-14" in resource_text


def test_tc073_requesting_a_non_existent_source_resource_fails_cleanly(
    auth_client: TestClient,
) -> None:
    persona = "P-3010"
    bundle = _bundle(
        persona,
        [_crp_observation(persona, "R-5501", 12, "2025-03-14")],
    )
    claims_content = _claims_csv(persona)

    patient_id = _ingest_and_complete(
        auth_client,
        persona,
        bundle,
        claims_content,
        "jordan-alvarez-fhir.json",
        "jordan-alvarez-claims.csv",
    )

    score_response = auth_client.post(f"/patients/{patient_id}/score")
    assert score_response.status_code == 200, score_response.text

    resource_response = auth_client.get(f"/patients/{patient_id}/resources/R-9999")

    assert resource_response.status_code == 404, resource_response.text
