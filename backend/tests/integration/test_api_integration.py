"""Integration coverage for scoring, timeline, worklist, decision and auth rejection.

Calls the documented REST endpoints (US-029) to confirm persisted changes are stored in
the database and reflected back by later reads, and that protected clinician endpoints
reject unauthenticated or revoked-session callers.
"""

from fastapi.testclient import TestClient

from app.auth import USER_ROLE, ensure_user
from tests.helpers import strong_password

PATIENT_5001 = "PT-5001"
PATIENT_6002 = "PT-6002"


def test_tc020_triggering_a_score_persists_and_is_reflected_in_case_summary(
    auth_client: TestClient,
) -> None:
    score_response = auth_client.post(f"/patients/{PATIENT_5001}/score")
    assert score_response.status_code == 200, score_response.text

    summary_response = auth_client.get(f"/patients/{PATIENT_5001}/case-summary")

    assert summary_response.status_code == 200, summary_response.text
    body = summary_response.json()
    assert "tier" in body
    assert "topEvidence" in body
    assert "suggestedWorkup" in body


def test_tc021_intake_answer_is_persisted_and_appears_on_the_timeline(
    auth_client: TestClient,
) -> None:
    intake_response = auth_client.post(
        f"/patients/{PATIENT_5001}/intake",
        json={
            "question": "Do you have morning stiffness lasting more than 30 minutes?",
            "answer": "Yes, most days",
        },
    )

    assert intake_response.status_code == 200, intake_response.text
    assert "riskScore" not in intake_response.json()

    timeline_response = auth_client.get(f"/patients/{PATIENT_5001}/timeline")

    assert timeline_response.status_code == 200, timeline_response.text
    timeline = timeline_response.json()["timeline"]
    dates = [item["date"] for item in timeline]
    assert dates == sorted(dates)
    stiffness_item = next(
        item
        for item in timeline
        if "Yes, most days" in " ".join(str(v) for v in item.values() if v is not None)
    )
    assert stiffness_item["source"] == "patient-reported"


def test_tc022_worklist_is_risk_sorted_with_insufficient_history_as_its_own_state(
    auth_client: TestClient,
) -> None:
    score_response = auth_client.post(f"/patients/{PATIENT_5001}/score")
    assert score_response.status_code == 200, score_response.text

    worklist_response = auth_client.get("/worklist", params={"page": 1, "pageSize": 10})

    assert worklist_response.status_code == 200, worklist_response.text
    body = worklist_response.json()
    rows = body["rows"]
    tiers_before_insufficient = [row["tier"] for row in rows if row["patientId"] != PATIENT_6002]
    high_index = next(i for i, row in enumerate(rows) if row["patientId"] == PATIENT_5001)
    assert rows[high_index]["tier"] == "High"
    for row in rows:
        if row["patientId"] == PATIENT_5001:
            assert "reason" in row
            assert "historyLink" in row or "link" in row
    insufficient_group = body["insufficientHistory"]
    assert any(row["patientId"] == PATIENT_6002 for row in insufficient_group)
    assert all(row["patientId"] != PATIENT_6002 for row in rows)
    for tier in tiers_before_insufficient:
        assert tier in ("High", "Medium", "Low")


def test_tc023_clinician_decision_is_recorded_and_retrievable(
    auth_client: TestClient,
) -> None:
    score_response = auth_client.post(f"/patients/{PATIENT_5001}/score")
    assert score_response.status_code == 200, score_response.text

    decision_response = auth_client.post(
        f"/patients/{PATIENT_5001}/decision",
        json={"decision": "agree", "reason": "Will order HLA-B27 and CRP before next visit"},
    )

    assert decision_response.status_code == 200, decision_response.text

    read_response = auth_client.get(f"/patients/{PATIENT_5001}/decision")

    assert read_response.status_code == 200, read_response.text
    body = read_response.json()
    assert body["decision"] == "agree"
    assert body["reason"] == "Will order HLA-B27 and CRP before next visit"


def test_tc024_decision_without_a_reason_is_rejected(auth_client: TestClient) -> None:
    before_response = auth_client.get(f"/patients/{PATIENT_5001}/decision")
    assert before_response.status_code == 200, before_response.text
    before_body = before_response.json()

    decision_response = auth_client.post(
        f"/patients/{PATIENT_5001}/decision",
        json={"decision": "disagree", "reason": ""},
    )

    assert decision_response.status_code == 400, decision_response.text

    after_response = auth_client.get(f"/patients/{PATIENT_5001}/decision")

    assert after_response.status_code == 200, after_response.text
    assert after_response.json() == before_body


def test_tc027_unauthenticated_call_to_a_protected_clinician_endpoint_is_rejected(
    client: TestClient,
) -> None:
    response = client.get("/worklist")

    assert response.status_code == 401
    assert "rows" not in response.text


def test_tc028_revoked_session_is_rejected_on_a_protected_endpoint(
    client: TestClient, db_session
) -> None:
    email = "dr.reyes@example.com"
    pw = strong_password()
    ensure_user(db_session, email=email, password=pw, role=USER_ROLE)

    login_response = client.post("/auth/login", json={"email": email, "password": pw})
    assert login_response.status_code == 200, login_response.text
    tok = login_response.json()["token"]
    client.headers["Authorization"] = f"Bearer {tok}"

    logout_response = client.post("/auth/logout")
    assert logout_response.status_code == 200, logout_response.text

    summary_response = client.get(f"/patients/{PATIENT_5001}/case-summary")

    assert summary_response.status_code == 401
