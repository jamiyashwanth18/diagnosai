"""Unit tests for the visit-prep sheet logic (app/services.py, US-011).

A SQLite database built with `Base.metadata.create_all`, like test_timeline_service.py:
these tests prove the plain-language content and risk/disease exclusion rules (AC-028,
AC-029), not the production schema's exact column types.
"""

from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import Base
from app.models import Patient, TimelineItem
from app.services import (
    get_visit_prep,
    record_intake_submission,
    record_workup_outcome,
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


def _submit_intake(db: Session, patient_id: str) -> None:
    record_intake_submission(
        db,
        patient_id,
        stiffness="more than 30 minutes in the morning",
        night_pain="yes wakes at night",
        nsaid_response="improves with NSAIDs",
        family_history="father has ankylosing spondylitis",
        body_map="lower back and hips marked",
    )


def test_ac028_visit_prep_shows_plain_language_timeline_patterns_and_questions(
    db: Session,
) -> None:
    _add_patient(db, "P-3101")
    _submit_intake(db, "P-3101")

    content = get_visit_prep(db, "P-3101")

    assert content["timeline"]
    assert any("stiffness" in pattern.lower() for pattern in content["patterns"])
    assert content["questions"]


def test_ac028_patterns_and_questions_are_empty_before_intake_is_complete(db: Session) -> None:
    _add_patient(db, "P-3102")

    content = get_visit_prep(db, "P-3102")

    assert content["patterns"] == []
    assert content["questions"] == []


def test_ac028_visit_prep_for_an_unknown_patient_is_rejected(db: Session) -> None:
    with pytest.raises(HTTPException) as excinfo:
        get_visit_prep(db, "P-9999")
    assert excinfo.value.status_code == 404


def test_ac029_visit_prep_never_includes_a_risk_score_tier_or_disease_name(db: Session) -> None:
    _add_patient(db, "P-3103")
    _submit_intake(db, "P-3103")
    trigger_score(db, "P-3103")

    content = get_visit_prep(db, "P-3103")
    rendered = str(content).lower()

    assert "tier" not in rendered
    assert "score" not in rendered
    assert "high" not in rendered
    assert "medium" not in rendered
    assert "low" not in rendered
    assert "ankylosing spondylitis" not in rendered


def test_ac029_post_workup_update_is_non_alarming_and_free_of_risk_or_disease(
    db: Session,
) -> None:
    _add_patient(db, "P-3104")
    # A workup outcome can only be recorded for a currently flagged (High-tier)
    # patient (AC-043), so give this patient enough positive answers and red-flag
    # evidence to reach High before recording the outcome.
    record_intake_submission(
        db,
        "P-3104",
        stiffness="Yes, worse after rest",
        night_pain="Yes, wakes me at night",
        nsaid_response="Yes, improves with NSAIDs",
        family_history="Yes, father diagnosed",
        body_map="Lower back and hips marked",
    )
    for index in range(3):
        db.add(
            TimelineItem(
                id=f"item-P-3104-{index}",
                patient_id="P-3104",
                occurred_at=datetime.now(UTC),
                source="clinical-record",
                summary="A clinical finding.",
                is_red_flag=True,
            )
        )
    db.flush()
    score = trigger_score(db, "P-3104")
    assert score.tier == "High"

    record_workup_outcome(
        db, "P-3104", {"hla_b27": "negative", "crp": "negative", "mri": "negative"}
    )
    content = get_visit_prep(db, "P-3104")

    assert content["post_workup_update"]
    rendered = content["post_workup_update"].lower()
    assert "tier" not in rendered
    assert "score" not in rendered
    assert "ankylosing spondylitis" not in rendered


def test_ac029_no_post_workup_update_before_a_workup_outcome_is_recorded(db: Session) -> None:
    _add_patient(db, "P-3105")
    _submit_intake(db, "P-3105")
    trigger_score(db, "P-3105")

    content = get_visit_prep(db, "P-3105")

    assert content["post_workup_update"] is None
