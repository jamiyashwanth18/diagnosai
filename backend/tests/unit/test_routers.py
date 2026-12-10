"""Unit tests for the shared auth dependency every protected router is built with
(app/routers/__init__.py), and for the US-014 score/case-summary route bodies. No
database needed: the dependency it wires, and the scoring service calls, are overridden
or monkeypatched directly, the way a real router's tests would override `current_user`.
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import app.routers.patients as patients_router
from app.auth import current_user
from app.database import get_db
from app.main import app as main_app
from app.routers import protected_router


def _sample_app() -> FastAPI:
    router = protected_router(prefix="/widgets", tags=["Widgets"])

    @router.get("/")
    def list_widgets() -> dict[str, bool]:
        return {"ok": True}

    app = FastAPI()
    app.include_router(router)
    return app


def test_ac068_rejects_an_unauthenticated_request() -> None:
    client = TestClient(_sample_app())

    response = client.get("/widgets/")

    assert response.status_code == 401


def test_ac068_allows_an_authenticated_request() -> None:
    app = _sample_app()
    app.dependency_overrides[current_user] = lambda: object()
    client = TestClient(app)

    response = client.get("/widgets/")

    assert response.status_code == 200
    assert response.json() == {"ok": True}


class _FakeScore:
    def __init__(self, tier: str) -> None:
        self.tier = tier
        self.reason = "A reason."
        self.top_evidence: list[dict] = []
        self.suggested_workup: list[dict] = []
        self.evidence_for: list[dict] = []
        self.evidence_against: list[dict] = []
        self.conflicting_labels: list[dict] = []


class _FakeCriterion:
    def __init__(self, criterion: str, met: bool, source_id: str | None = None) -> None:
        self.criterion = criterion
        self.met = met
        self.source_id = source_id


def _scored_client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    main_app.dependency_overrides[current_user] = lambda: object()
    main_app.dependency_overrides[get_db] = lambda: iter([None])
    monkeypatch.setattr(patients_router, "trigger_score", lambda db, patient_id: _FakeScore("High"))
    monkeypatch.setattr(
        patients_router,
        "get_criteria_results",
        lambda db, patient_id: [_FakeCriterion("Inflammatory back pain", True)],
    )
    return TestClient(main_app)


def test_ac033_score_endpoint_returns_the_tier_and_criteria(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = _scored_client(monkeypatch)
    try:
        response = client.post("/patients/PT-1/score")
    finally:
        main_app.dependency_overrides.clear()

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["tier"] == "High"
    assert body["criteria"] == [
        {"criterion": "Inflammatory back pain", "met": True, "sourceId": None}
    ]


def test_ac035_case_summary_lists_criteria_for_a_scored_patient(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = _scored_client(monkeypatch)
    monkeypatch.setattr(
        patients_router, "get_case_summary", lambda db, patient_id: _FakeScore("High")
    )
    try:
        response = client.get("/patients/PT-1/case-summary")
    finally:
        main_app.dependency_overrides.clear()

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["tier"] == "High"
    assert body["criteria"] == [
        {"criterion": "Inflammatory back pain", "met": True, "sourceId": None}
    ]


def test_ac035_case_summary_has_no_tier_or_criteria_before_scoring(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    main_app.dependency_overrides[current_user] = lambda: object()
    main_app.dependency_overrides[get_db] = lambda: iter([None])
    monkeypatch.setattr(patients_router, "get_case_summary", lambda db, patient_id: None)
    client = TestClient(main_app)
    try:
        response = client.get("/patients/PT-1/case-summary")
    finally:
        main_app.dependency_overrides.clear()

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["tier"] is None
    assert body["criteria"] == []
