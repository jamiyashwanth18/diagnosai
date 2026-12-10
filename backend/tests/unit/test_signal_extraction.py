"""Unit tests for the LLM signal-extraction service (app/services.py, US-025)."""

from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import Base
from app.models import ExtractedSignal, Patient
from app.services import (
    LLM_CREDENTIAL_ENV_VAR,
    _resource_report_text,
    extract_signals,
    store_fhir_resource,
    trigger_score,
)


@pytest.fixture
def db() -> Iterator[Session]:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    with Session(engine, autoflush=False, expire_on_commit=False) as session:
        yield session
    engine.dispose()


def _add_patient(db: Session, patient_id: str) -> Patient:
    patient = Patient(id=patient_id, history_status="sufficient", created_at=datetime.now(UTC))
    db.add(patient)
    db.flush()
    return patient


def test_ac060_extracts_signals_from_report_text_linked_to_their_source(
    db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(LLM_CREDENTIAL_ENV_VAR, "api-key-DEMO-123")
    _add_patient(db, "PT-SIG-1")
    report = store_fhir_resource(
        db,
        "PT-SIG-1",
        "DiagnosticReport",
        "record",
        {
            "resourceType": "DiagnosticReport",
            "conclusion": "Bilateral sacroiliitis consistent with inflammatory back pain",
        },
    )
    note = store_fhir_resource(
        db,
        "PT-SIG-1",
        "DocumentReference",
        "record",
        {
            "resourceType": "DocumentReference",
            "description": "Patient reports inflammatory back pain for 4 months",
        },
    )

    def fake_call_llm(text: str) -> list[str]:
        if "sacroiliitis" in text:
            return ["Sacroiliitis wording noted"]
        return ["Inflammatory back pain reported"]

    monkeypatch.setattr("app.services._call_llm", fake_call_llm)

    signals = extract_signals(db, "PT-SIG-1")

    assert len(signals) == 2
    by_source = {signal.fhir_resource_id: signal.description for signal in signals}
    assert by_source[report.id] == "Sacroiliitis wording noted"
    assert by_source[note.id] == "Inflammatory back pain reported"
    assert db.query(ExtractedSignal).filter(ExtractedSignal.patient_id == "PT-SIG-1").count() == 2


def test_ac060_trigger_score_includes_extracted_signals_as_top_evidence(
    db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(LLM_CREDENTIAL_ENV_VAR, "api-key-DEMO-123")
    _add_patient(db, "PT-SIG-2")
    report = store_fhir_resource(
        db,
        "PT-SIG-2",
        "DiagnosticReport",
        "record",
        {"resourceType": "DiagnosticReport", "conclusion": "Sacroiliitis noted on imaging report"},
    )
    monkeypatch.setattr("app.services._call_llm", lambda text: ["Sacroiliitis noted"])

    score = trigger_score(db, "PT-SIG-2")

    assert {"description": "Sacroiliitis noted", "source_id": report.id} in score.top_evidence


def test_ac061_only_report_text_is_read_never_an_image_attachments_data() -> None:
    resource = type(
        "R",
        (),
        {
            "data": {
                "resourceType": "DiagnosticReport",
                "conclusion": "Sacroiliitis noted on imaging report",
                "presentedForm": [
                    {
                        "attachment": {
                            "contentType": "image/png",
                            "data": "not-valid-base64-image-bytes!!!",
                        }
                    }
                ],
            }
        },
    )()

    text = _resource_report_text(resource)

    assert text == "Sacroiliitis noted on imaging report"
    assert "not-valid-base64-image-bytes" not in text


def test_ac061_corrupted_image_attachment_never_raises_while_extracting_text() -> None:
    resource = type(
        "R",
        (),
        {
            "data": {
                "resourceType": "DiagnosticReport",
                "conclusion": "Sacroiliitis noted on imaging report",
                "presentedForm": [
                    {"attachment": {"contentType": "image/png", "data": "%%%not-decodable%%%"}}
                ],
            }
        },
    )()

    # Must not raise, and must not touch the attachment's data at all.
    assert _resource_report_text(resource) == "Sacroiliitis noted on imaging report"


def test_ac062_missing_credential_is_reported_clearly_when_extraction_is_attempted(
    db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(LLM_CREDENTIAL_ENV_VAR, raising=False)
    _add_patient(db, "PT-SIG-3")
    store_fhir_resource(
        db,
        "PT-SIG-3",
        "DiagnosticReport",
        "record",
        {"resourceType": "DiagnosticReport", "conclusion": "Sacroiliitis noted."},
    )

    with pytest.raises(HTTPException) as excinfo:
        extract_signals(db, "PT-SIG-3")

    assert excinfo.value.status_code == 503
    assert "credential" in excinfo.value.detail.lower()
    assert db.query(ExtractedSignal).filter(ExtractedSignal.patient_id == "PT-SIG-3").count() == 0


def test_ac062_trigger_score_surfaces_the_missing_credential_error(
    db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(LLM_CREDENTIAL_ENV_VAR, raising=False)
    _add_patient(db, "PT-SIG-4")
    store_fhir_resource(
        db,
        "PT-SIG-4",
        "DocumentReference",
        "record",
        {"resourceType": "DocumentReference", "description": "Inflammatory back pain reported."},
    )

    with pytest.raises(HTTPException) as excinfo:
        trigger_score(db, "PT-SIG-4")

    assert excinfo.value.status_code == 503


def test_ac062_no_qualifying_report_text_never_requires_a_credential(
    db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(LLM_CREDENTIAL_ENV_VAR, raising=False)
    _add_patient(db, "PT-SIG-5")
    store_fhir_resource(
        db, "PT-SIG-5", "Condition", "record", {"resourceType": "Condition", "code": {}}
    )

    signals = extract_signals(db, "PT-SIG-5")

    assert signals == []
