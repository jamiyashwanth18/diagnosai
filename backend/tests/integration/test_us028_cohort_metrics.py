"""US-028: Cohort metrics view (AC-066).

GET /cohort/metrics returns lead-time and flag-traceability metrics computed over the
scored labeled metrics cohort (cohort-labeled-050), once that cohort has been scored.
"""

from fastapi.testclient import TestClient


def test_tc190_fetch_cohort_metrics_after_cohort_is_scored(auth_client: TestClient) -> None:
    response = auth_client.get("/cohort/metrics")
    assert response.status_code == 200, response.text

    body = response.json()
    assert body["cohortId"]

    lead_time = body["leadTime"]
    assert lead_time["cohortSize"] > 0
    assert "averageLeadTimeDays" in lead_time
    assert "medianLeadTimeDays" in lead_time

    flag_traceability = body["flagTraceability"]
    assert "flaggedCount" in flag_traceability
    assert "traceableFlagCount" in flag_traceability
    assert "traceableFlagRate" in flag_traceability


def test_tc191_cohort_metrics_rejected_without_authentication(client: TestClient) -> None:
    response = client.get("/cohort/metrics")
    assert response.status_code == 401, response.text
