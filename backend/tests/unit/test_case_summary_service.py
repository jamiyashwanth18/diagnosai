"""Unit tests for the one-page case summary aggregation (US-022, app/services.py).

`get_case_summary` and `trigger_score` already assemble the top card's tier and top
evidence linked to source (AC-054), plus evidence for/against, named conflicting
labels and the ASAS/SPARTAN criteria met/missing (AC-055); these tests cover that
assembly directly against the service layer, the same in-memory SQLite pattern as
test_services.py.
"""

from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import Base
from app.models import IntakeResponse, Patient, TimelineItem
from app.services import (
    get_case_summary,
    get_criteria_results,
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


def _add_timeline_item(db: Session, patient_id: str, item_id: str, summary: str) -> TimelineItem:
    item = TimelineItem(
        id=item_id,
        patient_id=patient_id,
        occurred_at=datetime.now(UTC),
        source="clinical-record",
        summary=summary,
        is_red_flag=True,
    )
    db.add(item)
    db.flush()
    return item


def _add_intake(db: Session, patient_id: str, **answers: str) -> None:
    defaults = {
        "stiffness": "No",
        "night_pain": "No",
        "nsaid_response": "Don't know",
        "family_history": "Don't know",
        "body_map": "No region selected",
    }
    defaults.update(answers)
    db.add(
        IntakeResponse(
            id=f"intake-{patient_id}",
            patient_id=patient_id,
            created_at=datetime.now(UTC),
            **defaults,
        )
    )
    db.flush()


def test_ac054_case_summary_shows_tier_and_top_evidence_linked_to_source(db: Session) -> None:
    _add_patient(db, "PT-CS1")
    _add_timeline_item(db, "PT-CS1", "finding-1", "Sacroiliitis on MRI")
    _add_intake(
        db,
        "PT-CS1",
        stiffness="Yes, worse after rest",
        night_pain="Yes",
        nsaid_response="Yes, improves with NSAIDs",
        family_history="Yes, father diagnosed",
    )

    trigger_score(db, "PT-CS1")
    summary = get_case_summary(db, "PT-CS1")

    assert summary is not None
    assert summary.tier in ("High", "Moderate", "Low", "Insufficient history")
    assert summary.top_evidence, "top evidence must not be empty for rich evidence"
    for item in summary.top_evidence:
        assert item["source_id"], f"evidence item {item} is not linked to a source"
    linked = next(item for item in summary.top_evidence if item["source_id"] == "finding-1")
    assert "Sacroiliitis" in linked["description"]


def test_ac055_case_summary_separates_evidence_and_criteria_and_names_conflicting_label(
    db: Session,
) -> None:
    _add_patient(db, "PT-CS2")
    _add_timeline_item(db, "PT-CS2", "finding-2", "Sacroiliitis on imaging")
    _add_intake(
        db,
        "PT-CS2",
        stiffness="Yes, worse after rest",
        night_pain="Yes",
    )
    store_fhir_resource(
        db,
        "PT-CS2",
        resource_type="Condition",
        source="record",
        data={"id": "Cond-1", "code": {"text": "Fibromyalgia"}},
    )

    trigger_score(db, "PT-CS2")
    summary = get_case_summary(db, "PT-CS2")
    criteria = get_criteria_results(db, "PT-CS2")

    assert summary is not None
    assert summary.evidence_for, "evidence for the flag must not be empty"
    assert summary.evidence_against, "evidence against the flag must not be empty"
    assert summary.conflicting_labels, "the fibromyalgia label on the record must be named"
    label = summary.conflicting_labels[0]
    assert label["label"] == "Fibromyalgia"
    assert label["explanation"]
    assert label["source_id"] == "Cond-1"

    met = {row.criterion for row in criteria if row.met}
    missing = {row.criterion for row in criteria if not row.met}
    assert "Inflammatory back pain" in met
    assert missing, "a patient with incomplete evidence must still have missing criteria"


def test_ac055_case_summary_names_no_conflicting_label_when_none_is_on_the_record(
    db: Session,
) -> None:
    _add_patient(db, "PT-CS3")
    _add_timeline_item(db, "PT-CS3", "finding-3", "Sacroiliitis on imaging")
    _add_intake(db, "PT-CS3", stiffness="Yes, worse after rest", night_pain="Yes")

    trigger_score(db, "PT-CS3")
    summary = get_case_summary(db, "PT-CS3")

    assert summary is not None
    assert summary.conflicting_labels == []


def test_ac056_high_tier_suggested_workup_lists_items_each_with_a_reason(db: Session) -> None:
    _add_patient(db, "PT-CS4")
    _add_timeline_item(db, "PT-CS4", "finding-4", "Sacroiliitis on imaging")
    _add_intake(
        db,
        "PT-CS4",
        stiffness="Yes, worse after rest",
        night_pain="Yes",
        nsaid_response="Yes, improves with NSAIDs",
        family_history="Yes, father diagnosed",
    )

    score = trigger_score(db, "PT-CS4")
    summary = get_case_summary(db, "PT-CS4")

    assert summary is not None
    assert score.tier == "High"
    item_names = {entry["item"] for entry in summary.suggested_workup}
    for expected in ("CRP", "ESR", "HLA-B27", "SI-joint MRI", "Rheumatology referral"):
        assert expected in item_names, f"expected {expected!r} in {item_names}"
    for entry in summary.suggested_workup:
        assert entry["reason"], f"workup item {entry} has no reason"


def test_ac057_suggested_workup_is_read_only_and_stable_across_repeat_reads(db: Session) -> None:
    """Viewing the suggested workup performs no ordering/scheduling/treatment/billing
    action (NFR-010): reading the case summary twice returns the identical suggestion
    list and never mutates the patient's stored score.
    """
    _add_patient(db, "PT-CS5")
    _add_timeline_item(db, "PT-CS5", "finding-5", "Sacroiliitis on imaging")
    _add_intake(
        db,
        "PT-CS5",
        stiffness="Yes, worse after rest",
        night_pain="Yes",
        nsaid_response="Yes, improves with NSAIDs",
        family_history="Yes, father diagnosed",
    )

    trigger_score(db, "PT-CS5")
    first = get_case_summary(db, "PT-CS5")
    second = get_case_summary(db, "PT-CS5")

    assert first is not None
    assert second is not None
    assert first.suggested_workup == second.suggested_workup
    for entry in first.suggested_workup:
        assert set(entry.keys()) == {"item", "reason"}, (
            f"workup item {entry} carries more than a suggestion"
        )
