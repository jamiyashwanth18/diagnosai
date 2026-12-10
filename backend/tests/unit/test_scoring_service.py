"""Unit tests for the ASAS/SPARTAN rules-plus-model scoring engine (app/scoring.py)."""

from app import scoring
from app.conditions.packs.axspa import PACK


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
