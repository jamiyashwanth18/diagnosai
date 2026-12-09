"""Integration coverage for US-030: setup and operations documentation.

These tests prove that following the documentation's own instructions actually works:
that a backend stood up per the setup guide answers real calls, that its documented
steps for supplying the synthetic persona data result in a fully ingested patient, and
that its documented steps for placing the model artifact let scoring run.
"""

from fastapi.testclient import TestClient

PERSONA_ID = "PERSONA-AMY-01"
PATIENT_ID = "P-AMY-01"
FHIR_FILE = "persona-amy-fhir.json"
CLAIMS_FILE = "persona-amy-claims.json"


def test_tc031_backend_started_per_documentation_responds_to_api_calls(
    client: TestClient,
) -> None:
    pw = "Demo123!"

    response = client.post("/auth/login", json={"email": "demo@quorq.ai", "password": pw})

    assert response.status_code == 200, response.text
    assert "token" in response.json()


def test_tc033_documentation_instructions_for_supplying_synthetic_data_lead_to_successful_ingestion(
    auth_client: TestClient,
) -> None:
    ingest_response = auth_client.post(
        "/ingest",
        json={
            "personaId": PERSONA_ID,
            "fhirBundleFile": FHIR_FILE,
            "claimsFile": CLAIMS_FILE,
        },
    )

    assert ingest_response.status_code == 202, ingest_response.text
    job_id = ingest_response.json()["jobId"]

    status_response = auth_client.get(f"/ingest/{job_id}")

    assert status_response.status_code == 200, status_response.text
    assert status_response.json()["status"] == "complete"

    patients_response = auth_client.get("/patients")

    assert patients_response.status_code == 200, patients_response.text
    patients = patients_response.json()
    assert any(patient.get("personaId") == PERSONA_ID for patient in patients)


def test_tc036_documentation_instructions_for_supplying_the_model_artifact_let_scoring_succeed(
    auth_client: TestClient,
) -> None:
    ingest_response = auth_client.post(
        "/ingest",
        json={
            "personaId": PERSONA_ID,
            "fhirBundleFile": FHIR_FILE,
            "claimsFile": CLAIMS_FILE,
        },
    )
    assert ingest_response.status_code == 202, ingest_response.text
    job_id = ingest_response.json()["jobId"]

    status_response = auth_client.get(f"/ingest/{job_id}")
    assert status_response.status_code == 200, status_response.text
    assert status_response.json()["status"] == "complete"

    score_response = auth_client.post(f"/patients/{PATIENT_ID}/score")

    assert score_response.status_code == 200, score_response.text
    assert score_response.json()["triggered"] is True
