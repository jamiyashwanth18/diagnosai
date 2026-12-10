"""Unit tests for the ASAS/SPARTAN rules-plus-model scoring engine (app/scoring.py), and
for the evidence-for/against and conflicting-label logic trigger_score builds on top of
it (US-015, app/services.py).
"""

from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app import scoring
from app.conditions.packs.axspa import PACK
from app.database import Base
from app.models import IntakeResponse, Patient, TimelineItem
from app.services import get_criteria_results, store_fhir_resource, trigger_score


def test_ac048_criteria_and_tiers_are_sourced_from_the_axspa_condition_pack() -> None:
    assert scoring.CRITERIA == PACK.criteria
    assert "Inflammatory back pain" in scoring.CRITERIA


def test_ac033_tier_is_always_one_of_the_four_allowed_values() -> None:
    criteria = scoring.evaluate_criteria(
        stiffness="Yes, worse after rest",
        night_pain="No",
        nsaid_response="Yes, improves with NSAIDs",
        family_history="Yes, father diagnosed",
        body_map="Lower back marked",
        has_sacroiliitis_evidence=True,
        has_elevated_crp=True,
    )

    tier, _reason = scoring.score_tier(criteria)

    assert tier in scoring.TIERS


def test_ac033_no_criterion_met_scores_insufficient_history() -> None:
    criteria = scoring.evaluate_criteria(
        stiffness="No",
        night_pain="No",
        nsaid_response="Don't know",
        family_history="Don't know",
        body_map="No region selected",
        has_sacroiliitis_evidence=False,
        has_elevated_crp=False,
    )

    tier, _reason = scoring.score_tier(criteria)

    assert tier == "Insufficient history"


def test_ac033_rich_evidence_scores_high() -> None:
    criteria = scoring.evaluate_criteria(
        stiffness="Yes, worse after rest",
        night_pain="Yes, wakes me at night",
        nsaid_response="Yes, improves with NSAIDs",
        family_history="Yes, father diagnosed",
        body_map="Lower back and hips marked",
        has_sacroiliitis_evidence=True,
        has_elevated_crp=True,
    )

    tier, _reason = scoring.score_tier(criteria)

    assert tier == "High"


def test_ac033_sparse_positive_evidence_scores_low() -> None:
    criteria = scoring.evaluate_criteria(
        stiffness="No",
        night_pain="No",
        nsaid_response="Don't know",
        family_history="Don't know",
        body_map="Lower back marked",
        has_sacroiliitis_evidence=False,
        has_elevated_crp=False,
    )

    tier, _reason = scoring.score_tier(criteria)

    assert tier == "Low"


def test_ac034_model_artifact_is_loaded_once_and_never_mutated_by_scoring() -> None:
    criteria = scoring.evaluate_criteria(
        stiffness="Yes",
        night_pain="No",
        nsaid_response="No",
        family_history="No",
        body_map="No region selected",
        has_sacroiliitis_evidence=False,
        has_elevated_crp=False,
    )
    before = dict(scoring.MODEL_ARTIFACT)

    scoring.score_tier(criteria)
    scoring.score_tier(criteria)

    assert scoring.MODEL_ARTIFACT == before


def test_ac034_rescoring_unchanged_criteria_gives_the_identical_tier_and_reason() -> None:
    criteria = scoring.evaluate_criteria(
        stiffness="Yes, worse after rest",
        night_pain="No",
        nsaid_response="Yes, improves with NSAIDs",
        family_history="No",
        body_map="No region selected",
        has_sacroiliitis_evidence=False,
        has_elevated_crp=False,
    )

    first = scoring.score_tier(criteria)
    second = scoring.score_tier(criteria)

    assert first == second


def test_ac035_every_criterion_is_reported_met_or_missing() -> None:
    criteria = scoring.evaluate_criteria(
        stiffness="Yes, worse after rest",
        night_pain="No",
        nsaid_response="No",
        family_history="No",
        body_map="No region selected",
        has_sacroiliitis_evidence=False,
        has_elevated_crp=False,
    )

    assert set(criteria) == set(scoring.CRITERIA)
    assert criteria["Inflammatory back pain"] is True
    assert criteria["Positive NSAID response"] is False


def test_ac035_dont_know_answers_do_not_meet_their_criterion() -> None:
    criteria = scoring.evaluate_criteria(
        stiffness="Don't know",
        night_pain="Don't know",
        nsaid_response="Don't know",
        family_history="Don't know",
        body_map="No region selected",
        has_sacroiliitis_evidence=False,
        has_elevated_crp=False,
    )

    assert criteria["Inflammatory back pain"] is False
    assert criteria["Positive NSAID response"] is False
    assert criteria["Family history of axSpA"] is False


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


def _add_red_flag(db: Session, patient_id: str, summary: str) -> None:
    db.add(
        TimelineItem(
            id=f"item-{patient_id}-{db.query(TimelineItem).count()}",
            patient_id=patient_id,
            occurred_at=datetime.now(UTC),
            source="clinical-record",
            summary=summary,
            is_red_flag=True,
        )
    )
    db.flush()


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


def test_ac036_score_lists_evidence_for_and_evidence_against_separately(db: Session) -> None:
    _add_patient(db, "PT-EV")
    _add_red_flag(db, "PT-EV", "Imaging shows sacroiliitis.")
    store_fhir_resource(
        db,
        "PT-EV",
        "Condition",
        "record",
        {"resourceType": "Condition", "code": {"text": "Fibromyalgia"}},
    )

    score = trigger_score(db, "PT-EV")

    assert len(score.evidence_for) >= 1
    assert all(item.get("source_id") for item in score.evidence_for)
    assert len(score.evidence_against) == 1
    assert score.evidence_against[0]["source_id"] == score.conflicting_labels[0]["source_id"]


def test_ac037_conflicting_label_is_named_with_an_explanation_and_a_source_link(
    db: Session,
) -> None:
    _add_patient(db, "PT-CONFLICT")
    resource = store_fhir_resource(
        db,
        "PT-CONFLICT",
        "Condition",
        "record",
        {"resourceType": "Condition", "code": {"text": "Anxiety disorder"}},
    )

    score = trigger_score(db, "PT-CONFLICT")

    assert len(score.conflicting_labels) == 1
    label = score.conflicting_labels[0]
    assert label["label"] == "Anxiety disorder"
    assert label["explanation"]
    assert label["source_id"] == resource.id


def test_ac037_record_with_no_conflicting_label_has_no_conflicting_labels(
    db: Session,
) -> None:
    _add_patient(db, "PT-NOCONFLICT")
    store_fhir_resource(
        db,
        "PT-NOCONFLICT",
        "Condition",
        "record",
        {"resourceType": "Condition", "code": {"text": "Ankylosing spondylitis"}},
    )

    score = trigger_score(db, "PT-NOCONFLICT")

    assert score.conflicting_labels == []
    assert score.evidence_against == []


def test_ac038_every_met_criterion_links_to_its_source_record(db: Session) -> None:
    _add_patient(db, "PT-SRC")
    _add_red_flag(db, "PT-SRC", "Imaging shows sacroiliitis.")
    _add_intake(
        db,
        "PT-SRC",
        stiffness="Yes, worse after rest",
        nsaid_response="Yes, improves with NSAIDs",
        family_history="Yes, father diagnosed",
    )

    trigger_score(db, "PT-SRC")

    criteria = get_criteria_results(db, "PT-SRC")
    met = [row for row in criteria if row.met]
    assert met  # the patient has evidence met for this test to be meaningful
    assert all(row.source_id for row in met)


def test_ac038_an_unmet_criterion_has_no_source_record(db: Session) -> None:
    _add_patient(db, "PT-UNMET")
    _add_intake(db, "PT-UNMET")

    trigger_score(db, "PT-UNMET")

    criteria = get_criteria_results(db, "PT-UNMET")
    unmet = [row for row in criteria if not row.met]
    assert unmet
    assert all(row.source_id is None for row in unmet)


def test_ac039_a_named_alternative_never_lets_score_tier_report_high() -> None:
    criteria = scoring.evaluate_criteria(
        stiffness="Yes, worse after rest",
        night_pain="Yes, wakes me at night",
        nsaid_response="Yes, improves with NSAIDs",
        family_history="Yes, father diagnosed",
        body_map="Lower back and hips marked",
        has_sacroiliitis_evidence=True,
        has_elevated_crp=True,
    )

    without_alternative, _ = scoring.score_tier(criteria)
    with_alternative, reason = scoring.score_tier(criteria, has_named_alternative=True)

    assert without_alternative == "High"
    assert with_alternative == "Moderate"
    assert reason


def test_ac039_osteitis_condensans_ilii_look_alike_scores_moderate_with_counter_evidence(
    db: Session,
) -> None:
    _add_patient(db, "PT-OCI")
    _add_red_flag(db, "PT-OCI", "Imaging shows sacroiliitis.")
    _add_intake(
        db,
        "PT-OCI",
        stiffness="Yes, worse after rest",
        night_pain="Yes, wakes me at night",
        nsaid_response="Yes, improves with NSAIDs",
        family_history="Yes, father diagnosed",
        body_map="Lower back and hips marked",
    )
    resource = store_fhir_resource(
        db,
        "PT-OCI",
        "Condition",
        "record",
        {"resourceType": "Condition", "code": {"text": "Osteitis condensans ilii"}},
    )

    score = trigger_score(db, "PT-OCI")

    assert score.tier in ("Moderate", "Low")
    assert score.evidence_against
    assert score.conflicting_labels[0]["label"] == "Osteitis condensans ilii"
    assert score.conflicting_labels[0]["source_id"] == resource.id


def test_ac040_fibromyalgia_look_alike_scores_no_higher_than_moderate_with_counter_evidence(
    db: Session,
) -> None:
    _add_patient(db, "PT-FIBRO")
    _add_red_flag(db, "PT-FIBRO", "Imaging shows sacroiliitis.")
    _add_intake(
        db,
        "PT-FIBRO",
        stiffness="Yes, worse after rest",
        night_pain="Yes, wakes me at night",
        nsaid_response="Yes, improves with NSAIDs",
        family_history="Yes, father diagnosed",
        body_map="Lower back and hips marked",
    )
    store_fhir_resource(
        db,
        "PT-FIBRO",
        "Condition",
        "record",
        {"resourceType": "Condition", "code": {"text": "Fibromyalgia"}},
    )

    score = trigger_score(db, "PT-FIBRO")

    assert score.tier != "High"
    assert score.evidence_against
    assert score.conflicting_labels[0]["label"] == "Fibromyalgia"


def test_ac045_strong_signal_persona_scores_high_tier(db: Session) -> None:
    """hero-01-like strong-signal persona: every criterion richly supported."""
    _add_patient(db, "PT-HERO01")
    _add_red_flag(db, "PT-HERO01", "Imaging shows sacroiliitis.")
    _add_intake(
        db,
        "PT-HERO01",
        stiffness="Yes, worse after rest",
        night_pain="Yes, wakes me at night",
        nsaid_response="Yes, improves with NSAIDs",
        family_history="Yes, father diagnosed",
        body_map="Lower back and hips marked",
    )
    store_fhir_resource(
        db,
        "PT-HERO01",
        "Observation",
        "record",
        {
            "resourceType": "Observation",
            "code": {"text": "CRP"},
            "valueQuantity": {"value": 18, "unit": "mg/L"},
        },
    )

    score = trigger_score(db, "PT-HERO01")

    assert score.tier == "High"


def test_ac046_weak_signal_persona_scores_moderate_or_high_with_misleading_labels_named(
    db: Session,
) -> None:
    """hero-02-like weak/atypical persona: sparse but present evidence, alongside
    misleading fibromyalgia and anxiety labels that must still be named (AC-046).
    """
    _add_patient(db, "PT-HERO02")
    _add_intake(
        db,
        "PT-HERO02",
        stiffness="Yes, worse after rest",
        nsaid_response="Yes, improves with NSAIDs",
        family_history="Yes, father diagnosed",
    )
    store_fhir_resource(
        db,
        "PT-HERO02",
        "Condition",
        "record",
        {"resourceType": "Condition", "code": {"text": "Fibromyalgia"}},
    )
    store_fhir_resource(
        db,
        "PT-HERO02",
        "Condition",
        "record",
        {"resourceType": "Condition", "code": {"text": "Anxiety disorder"}},
    )

    score = trigger_score(db, "PT-HERO02")

    assert score.tier in ("Moderate", "High")
    named_labels = {item["label"] for item in score.conflicting_labels}
    assert named_labels == {"Fibromyalgia", "Anxiety disorder"}


def test_ac047_uveitis_finding_is_cited_as_top_evidence_linked_to_its_source(
    db: Session,
) -> None:
    """hero-04-like side-door persona: a uveitis finding on the record outranks a
    red-flag summary and is cited first in top_evidence, linked to its own source
    record (AC-038, AC-047).
    """
    _add_patient(db, "PT-HERO04")
    _add_red_flag(db, "PT-HERO04", "Imaging shows sacroiliitis.")
    uveitis_resource = store_fhir_resource(
        db,
        "PT-HERO04",
        "Condition",
        "record",
        {"resourceType": "Condition", "code": {"text": "Acute anterior uveitis"}},
    )
    _add_intake(
        db,
        "PT-HERO04",
        stiffness="Yes, morning stiffness lasting more than 30 minutes",
        night_pain="Yes, wakes me up after 2am",
        nsaid_response="Yes, pain improves significantly with ibuprofen",
        family_history="Yes, my father has ankylosing spondylitis",
        body_map="Lower back and sacroiliac area selected",
    )

    score = trigger_score(db, "PT-HERO04")

    assert score.tier not in ("Insufficient history", "Low")
    assert score.top_evidence
    assert "uveitis" in score.top_evidence[0]["description"].lower()
    assert score.top_evidence[0]["source_id"] == uveitis_resource.id
