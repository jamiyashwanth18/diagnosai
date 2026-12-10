"""Unit tests for the scoring, worklist and decision logic (app/services.py).

A SQLite database built with `Base.metadata.create_all`, not the Alembic migrations: the
rules under test (tier thresholds, grouping, validation) do not depend on the production
schema's exact column types, and keeping these tests off PostgreSQL lets them run without
the integration test database.
"""

from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app import scoring
from app.database import Base
from app.errors import patient_not_flagged, patient_not_found
from app.models import (
    CriteriaResult,
    Decision,
    FhirResource,
    IntakeResponse,
    Patient,
    Score,
    TimelineItem,
    WorkupOutcome,
)
from app.services import (
    delete_patient,
    get_case_summary,
    get_criteria_results,
    get_decision,
    get_fhir_resource,
    get_timeline,
    get_visit_prep,
    get_worklist,
    list_patients,
    record_decision,
    record_intake_answer,
    record_intake_submission,
    record_workup_outcome,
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


def _add_patient(db: Session, patient_id: str, history_status: str = "sufficient") -> Patient:
    patient = Patient(id=patient_id, history_status=history_status, created_at=datetime.now(UTC))
    db.add(patient)
    db.flush()
    return patient


def _add_timeline_item(db: Session, patient_id: str, *, is_red_flag: bool) -> None:
    db.add(
        TimelineItem(
            id=f"item-{patient_id}-{is_red_flag}-{db.query(TimelineItem).count()}",
            patient_id=patient_id,
            occurred_at=datetime.now(UTC),
            source="clinical-record",
            summary="A clinical finding.",
            is_red_flag=is_red_flag,
        )
    )
    db.flush()


def _add_intake(
    db: Session,
    patient_id: str,
    *,
    stiffness: str = "No",
    night_pain: str = "No",
    nsaid_response: str = "Don't know",
    family_history: str = "Don't know",
    body_map: str = "No region selected",
) -> None:
    db.add(
        IntakeResponse(
            id=f"intake-{patient_id}",
            patient_id=patient_id,
            stiffness=stiffness,
            night_pain=night_pain,
            nsaid_response=nsaid_response,
            family_history=family_history,
            body_map=body_map,
            created_at=datetime.now(UTC),
        )
    )
    db.flush()


def test_ac033_patient_with_no_evidence_scores_insufficient_history(db: Session) -> None:
    _add_patient(db, "PT-NONE")
    _add_intake(db, "PT-NONE")

    score = trigger_score(db, "PT-NONE")

    assert score.tier == "Insufficient history"
    criteria = {row.criterion: row.met for row in get_criteria_results(db, "PT-NONE")}
    assert all(met is False for met in criteria.values())


def test_ac033_trigger_score_persists_a_high_tier_from_rich_evidence(db: Session) -> None:
    _add_patient(db, "PT-1")
    for _ in range(3):
        _add_timeline_item(db, "PT-1", is_red_flag=True)
    _add_intake(
        db,
        "PT-1",
        stiffness="Yes, worse after rest",
        nsaid_response="Yes, improves with NSAIDs",
        family_history="Yes, father diagnosed",
    )

    score = trigger_score(db, "PT-1")

    assert score.tier == "High"
    assert score.suggested_workup  # a High tier always carries a suggested workup
    criteria = {row.criterion: row.met for row in get_criteria_results(db, "PT-1")}
    assert criteria["Inflammatory back pain"] is True
    assert criteria["Imaging or clinical evidence of sacroiliitis"] is True


def test_ac035_case_summary_is_empty_before_the_patient_is_scored(db: Session) -> None:
    _add_patient(db, "PT-UNSCORED")
    _add_intake(db, "PT-UNSCORED")

    assert get_case_summary(db, "PT-UNSCORED") is None
    assert get_criteria_results(db, "PT-UNSCORED") == []


def test_ac067_trigger_score_on_an_unknown_patient_is_rejected(db: Session) -> None:
    with pytest.raises(HTTPException) as excinfo:
        trigger_score(db, "does-not-exist")

    assert excinfo.value.status_code == patient_not_found().status_code


def test_ac034_rescoring_unchanged_data_gives_an_identical_tier(db: Session) -> None:
    _add_patient(db, "PT-2")
    _add_timeline_item(db, "PT-2", is_red_flag=True)

    first = trigger_score(db, "PT-2")
    first_tier = first.tier
    second = trigger_score(db, "PT-2")

    assert second.tier == first_tier
    assert db.query(Score).filter(Score.patient_id == "PT-2").count() == 1
    assert db.query(CriteriaResult).filter(CriteriaResult.patient_id == "PT-2").count() == len(
        scoring.CRITERIA
    )


def test_ac067_intake_answer_is_marked_patient_reported(db: Session) -> None:
    _add_patient(db, "PT-3")

    item = record_intake_answer(db, "PT-3", "Any morning stiffness?", "Yes, most days")

    assert item.source == "patient-reported"
    assert item.question == "Any morning stiffness?"


def test_ac026_intake_submission_is_tagged_you_told_us_and_added_to_timeline(
    db: Session,
) -> None:
    _add_patient(db, "PT-9")

    resource = record_intake_submission(
        db,
        "PT-9",
        stiffness="Yes, worse after rest",
        night_pain="Wakes me at night",
        nsaid_response="Improves with NSAIDs",
        family_history="Father diagnosed with ankylosing spondylitis",
        body_map="Lower back and hips marked",
    )

    assert db.query(IntakeResponse).filter(IntakeResponse.patient_id == "PT-9").count() == 1
    stored = get_fhir_resource(db, "PT-9", resource.id)
    assert stored.source == "patient_reported"
    assert stored.data == {
        "stiffness": "Yes, worse after rest",
        "nightPain": "Wakes me at night",
        "nsaidResponse": "Improves with NSAIDs",
        "familyHistory": "Father diagnosed with ankylosing spondylitis",
        "bodyMap": "Lower back and hips marked",
    }

    entries = get_timeline(db, "PT-9")
    assert any(
        entry["source"] == "You told us" and entry["resource_id"] == resource.id
        for entry in entries
    )


def test_ac026_intake_submission_for_an_unknown_patient_is_rejected(db: Session) -> None:
    with pytest.raises(HTTPException) as excinfo:
        record_intake_submission(
            db,
            "does-not-exist",
            stiffness="Yes, worse after rest",
            night_pain="Wakes me at night",
            nsaid_response="Improves with NSAIDs",
            family_history="Father diagnosed with ankylosing spondylitis",
            body_map="Lower back and hips marked",
        )

    assert excinfo.value.status_code == patient_not_found().status_code
    assert db.query(IntakeResponse).count() == 0


def test_ac067_decision_without_a_reason_is_rejected(db: Session) -> None:
    _add_patient(db, "PT-4")

    with pytest.raises(HTTPException) as excinfo:
        record_decision(db, "PT-4", "disagree", "")

    assert excinfo.value.status_code == 400
    assert get_decision(db, "PT-4") is None


def test_ac067_decision_with_a_reason_is_persisted_and_replaces_the_prior_one(
    db: Session,
) -> None:
    _add_patient(db, "PT-5")

    record_decision(db, "PT-5", "agree", "Will order HLA-B27 and CRP.")
    record_decision(db, "PT-5", "disagree", "Changed my mind after the visit.")

    saved = get_decision(db, "PT-5")
    assert saved is not None
    assert saved.decision == "disagree"
    assert saved.reason == "Changed my mind after the visit."


def test_ac067_worklist_is_sorted_high_first_with_insufficient_history_kept_apart(
    db: Session,
) -> None:
    _add_patient(db, "PT-LOW")
    _add_patient(db, "PT-HIGH")
    _add_patient(db, "PT-INSUFFICIENT", history_status="insufficient")
    for _ in range(3):
        _add_timeline_item(db, "PT-HIGH", is_red_flag=True)
    trigger_score(db, "PT-LOW")
    trigger_score(db, "PT-HIGH")

    rows, insufficient_rows, total = get_worklist(db, page=1, page_size=10)

    assert [row["patient_id"] for row in rows] == ["PT-HIGH", "PT-LOW"]
    assert total == 2
    assert [row["patient_id"] for row in insufficient_rows] == ["PT-INSUFFICIENT"]
    assert all(row["patient_id"] != "PT-INSUFFICIENT" for row in rows)


def test_ac051_worklist_row_shows_a_reason_and_how_much_history_is_reachable(
    db: Session,
) -> None:
    _add_patient(db, "PT-REACH")
    for _ in range(3):
        _add_timeline_item(db, "PT-REACH", is_red_flag=True)
    trigger_score(db, "PT-REACH")

    rows, _insufficient_rows, _total = get_worklist(db, page=1, page_size=10)

    row = next(row for row in rows if row["patient_id"] == "PT-REACH")
    assert row["reason"]
    assert row["history_reachable"]


def test_ac051_insufficient_history_row_still_reports_its_reachable_history(
    db: Session,
) -> None:
    _add_patient(db, "PT-NO-HISTORY", history_status="insufficient")

    _rows, insufficient_rows, _total = get_worklist(db, page=1, page_size=10)

    row = next(row for row in insufficient_rows if row["patient_id"] == "PT-NO-HISTORY")
    assert row["reason"]
    assert row["history_reachable"] == "No history reachable"


def test_ac053_worklist_paginates_with_a_fixed_page_size(db: Session) -> None:
    for i in range(55):
        patient_id = f"PT-PAGE-{i:03d}"
        _add_patient(db, patient_id)
        _add_timeline_item(db, patient_id, is_red_flag=True)
        trigger_score(db, patient_id)

    page_one, _insufficient_rows, total = get_worklist(db, page=1, page_size=20)
    page_two, _insufficient_rows, _total = get_worklist(db, page=2, page_size=20)
    page_three, _insufficient_rows, _total = get_worklist(db, page=3, page_size=20)

    assert total == 55
    assert len(page_one) == 20
    assert len(page_two) == 20
    assert len(page_three) == 15
    all_ids = [row["patient_id"] for row in page_one + page_two + page_three]
    assert len(all_ids) == len(set(all_ids)) == 55


def test_ac015_list_patients_shows_persona_identifier_and_label_where_present(
    db: Session,
) -> None:
    db.add(
        Patient(
            id="PT-6",
            persona_id="PERSONA-006",
            label="positive",
            created_at=datetime.now(UTC),
        )
    )
    db.add(Patient(id="PT-7", persona_id="PERSONA-007", created_at=datetime.now(UTC)))
    db.flush()

    patients = {patient.id: patient for patient in list_patients(db)}

    assert patients["PT-6"].persona_id == "PERSONA-006"
    assert patients["PT-6"].label == "positive"
    assert patients["PT-7"].persona_id == "PERSONA-007"
    assert patients["PT-7"].label is None


def test_ac017_deleting_a_patient_removes_the_patient_and_their_records(db: Session) -> None:
    _add_patient(db, "PT-8")
    _add_timeline_item(db, "PT-8", is_red_flag=True)
    store_fhir_resource(db, "PT-8", "Condition", "record", {"resourceType": "Condition"})
    trigger_score(db, "PT-8")
    record_decision(db, "PT-8", "agree", "Will order HLA-B27 and CRP.")

    delete_patient(db, "PT-8")

    assert db.get(Patient, "PT-8") is None
    assert db.query(TimelineItem).filter(TimelineItem.patient_id == "PT-8").count() == 0
    assert db.query(FhirResource).filter(FhirResource.patient_id == "PT-8").count() == 0
    assert db.query(Score).filter(Score.patient_id == "PT-8").count() == 0
    assert db.query(CriteriaResult).filter(CriteriaResult.patient_id == "PT-8").count() == 0
    assert db.query(Decision).filter(Decision.patient_id == "PT-8").count() == 0
    with pytest.raises(HTTPException) as excinfo:
        get_fhir_resource(db, "PT-8", "does-not-exist")
    assert excinfo.value.status_code == patient_not_found().status_code


def test_ac017_deleting_an_unknown_patient_is_rejected(db: Session) -> None:
    with pytest.raises(HTTPException) as excinfo:
        delete_patient(db, "does-not-exist")

    assert excinfo.value.status_code == patient_not_found().status_code


_NEGATIVE_WORKUP = {"hla_b27": "negative", "crp": "negative", "mri": "negative"}


def test_ac043_negative_outcome_lowers_the_tier_and_records_it(db: Session) -> None:
    _add_patient(db, "PT-FLAGGED")
    for _ in range(3):
        _add_timeline_item(db, "PT-FLAGGED", is_red_flag=True)
    _add_intake(
        db,
        "PT-FLAGGED",
        stiffness="Yes, worse after rest",
        nsaid_response="Yes, improves with NSAIDs",
        family_history="Yes, father diagnosed",
    )
    assert trigger_score(db, "PT-FLAGGED").tier == "High"

    score = record_workup_outcome(db, "PT-FLAGGED", _NEGATIVE_WORKUP)

    assert score.tier == "Moderate"
    assert score.lowered_by_workup is True
    stored = db.query(WorkupOutcome).filter(WorkupOutcome.patient_id == "PT-FLAGGED").one()
    assert stored.hla_b27 == "negative"
    assert stored.crp == "negative"
    assert stored.mri == "negative"


def test_ac043_recording_an_outcome_for_an_unflagged_patient_is_rejected(db: Session) -> None:
    _add_patient(db, "PT-LOW")
    _add_intake(db, "PT-LOW")
    assert trigger_score(db, "PT-LOW").tier != "High"

    with pytest.raises(HTTPException) as excinfo:
        record_workup_outcome(db, "PT-LOW", _NEGATIVE_WORKUP)

    assert excinfo.value.status_code == patient_not_flagged().status_code
    assert db.query(WorkupOutcome).filter(WorkupOutcome.patient_id == "PT-LOW").count() == 0
    assert db.get(Score, "PT-LOW").tier != "Moderate"


def test_ac043_recording_an_outcome_for_an_unknown_patient_is_rejected(db: Session) -> None:
    with pytest.raises(HTTPException) as excinfo:
        record_workup_outcome(db, "does-not-exist", _NEGATIVE_WORKUP)

    assert excinfo.value.status_code == patient_not_found().status_code
    assert db.query(WorkupOutcome).count() == 0


def test_ac044_visit_prep_carries_the_ruled_out_message_after_the_outcome_is_captured(
    db: Session,
) -> None:
    _add_patient(db, "PT-RULED-OUT")
    for _ in range(3):
        _add_timeline_item(db, "PT-RULED-OUT", is_red_flag=True)
    _add_intake(
        db,
        "PT-RULED-OUT",
        stiffness="Yes, worse after rest",
        nsaid_response="Yes, improves with NSAIDs",
        family_history="Yes, father diagnosed",
    )
    trigger_score(db, "PT-RULED-OUT")

    before = get_visit_prep(db, "PT-RULED-OUT")
    assert before["post_workup_update"] is None

    record_workup_outcome(db, "PT-RULED-OUT", _NEGATIVE_WORKUP)

    after = get_visit_prep(db, "PT-RULED-OUT")
    assert after["post_workup_update"] is not None
    assert "tier" not in after["post_workup_update"].lower()
