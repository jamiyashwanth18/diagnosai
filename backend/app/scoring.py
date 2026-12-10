"""ASAS/SPARTAN rules-plus-model risk tier engine (US-014).

Combines fixed ASAS/SPARTAN criteria rules with a static, pre-trained model artifact
used for inference only (AC-034): `MODEL_ARTIFACT` is loaded once, at import time, as a
read-only mapping of criterion name to weight, from the JSON file alongside this
module. Nothing here fits, trains or updates that mapping; scoring a patient only ever
reads it, so re-scoring unchanged data always reproduces the identical result.

Pure functions only: no database access. `app/services.py` gathers a patient's intake
answers and clinical evidence and calls into this module to turn them into a tier and
set of ASAS/SPARTAN criteria results (AC-033, AC-035).
"""

import json
from pathlib import Path

_ARTIFACT_PATH = Path(__file__).parent / "model_artifact.json"

# The ASAS/SPARTAN criteria this engine evaluates, in the fixed order they are always
# reported (AC-035): every criterion not met for a patient is reported as missing,
# never omitted.
CRITERIA: tuple[str, ...] = (
    "Inflammatory back pain",
    "Positive NSAID response",
    "Family history of axSpA",
    "Elevated inflammatory markers (CRP)",
    "Imaging or clinical evidence of sacroiliitis",
    "Peripheral or extra-articular manifestation",
)

# The one tier produced per patient is always exactly one of these four (AC-033).
TIERS: tuple[str, ...] = ("High", "Moderate", "Low", "Insufficient history")

# Meeting no ASAS/SPARTAN criterion at all means there is not enough reachable history
# to judge the patient (AC-033): the engine reports "Insufficient history" rather than
# guessing a tier from no supporting evidence.
_MIN_CRITERIA_MET_TO_SCORE = 1

# The model's weighted score (0..1) at or above which the engine reports each tier.
_HIGH_THRESHOLD = 0.66
_MODERATE_THRESHOLD = 0.33


def _load_model_artifact() -> dict[str, float]:
    """The static, pre-trained weight for each criterion (AC-034): read once from the
    artifact file on disk. Never written back to, and never recomputed from patient
    data: this is inference-only use of a fixed, already-trained artifact.
    """
    with _ARTIFACT_PATH.open() as artifact_file:
        return json.load(artifact_file)


MODEL_ARTIFACT: dict[str, float] = _load_model_artifact()
_TOTAL_WEIGHT = sum(MODEL_ARTIFACT.values()) or 1.0


def _is_positive_answer(value: str | None) -> bool:
    """An intake answer reads as positive when it starts with "Yes" (AC-035); "No" and
    "Don't know" are both treated as not meeting the criterion they back.
    """
    return bool(value) and value.strip().lower().startswith("yes")


def _has_body_map_region(value: str | None) -> bool:
    """Whether the intake body map marks a region, rather than no region selected."""
    if not value:
        return False
    normalized = value.strip().lower()
    return normalized not in ("", "no region selected", "none")


def evaluate_criteria(
    *,
    stiffness: str | None,
    night_pain: str | None,
    nsaid_response: str | None,
    family_history: str | None,
    body_map: str | None,
    has_sacroiliitis_evidence: bool,
    has_elevated_crp: bool,
) -> dict[str, bool]:
    """Which ASAS/SPARTAN criteria a patient meets, from their intake answers and the
    clinical evidence already found on their record (AC-035). Always returns every
    entry of CRITERIA, met or missing.
    """
    return {
        "Inflammatory back pain": (
            _is_positive_answer(stiffness) or _is_positive_answer(night_pain)
        ),
        "Positive NSAID response": _is_positive_answer(nsaid_response),
        "Family history of axSpA": _is_positive_answer(family_history),
        "Elevated inflammatory markers (CRP)": has_elevated_crp,
        "Imaging or clinical evidence of sacroiliitis": has_sacroiliitis_evidence,
        "Peripheral or extra-articular manifestation": _has_body_map_region(body_map),
    }


def score_tier(criteria_met: dict[str, bool]) -> tuple[str, str]:
    """The single risk tier the rules-plus-model engine produces for a patient
    (AC-033), and the one-line reason behind it. `criteria_met` must already carry
    every entry of CRITERIA (evaluate_criteria always does).

    The static model artifact is used for inference only here: its fixed weights are
    summed for the criteria met, never updated, so scoring is deterministic and
    re-scoring unchanged data always reproduces the identical tier (AC-034).
    """
    met_count = sum(1 for met in criteria_met.values() if met)
    if met_count < _MIN_CRITERIA_MET_TO_SCORE:
        return (
            "Insufficient history",
            "No ASAS/SPARTAN criterion is supported by the reachable history on file.",
        )
    model_score = (
        sum(MODEL_ARTIFACT.get(name, 0.0) for name, met in criteria_met.items() if met)
        / _TOTAL_WEIGHT
    )
    if model_score >= _HIGH_THRESHOLD:
        tier = "High"
    elif model_score >= _MODERATE_THRESHOLD:
        tier = "Moderate"
    else:
        tier = "Low"
    reason = (
        f"{met_count} of {len(CRITERIA)} ASAS/SPARTAN criteria met supports a {tier.lower()} tier."
    )
    return tier, reason
