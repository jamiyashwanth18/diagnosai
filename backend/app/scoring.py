"""ASAS/SPARTAN rules-plus-model risk tier engine (US-014), driven by the axSpA
condition pack (US-020, AC-048): the detection signals, criteria and the rule
mapping each criterion to its signals all come from
app/conditions/packs/axspa.json, loaded through app/conditions/loader.py. This
module adds only the rules-plus-model combination and the static, pre-trained model
artifact used for inference only (AC-034): `MODEL_ARTIFACT` is loaded once, at
import time, as a read-only mapping of criterion name to weight, from the JSON file
alongside this module. Nothing here fits, trains or updates that mapping; scoring a
patient only ever reads it, so re-scoring unchanged data always reproduces the
identical result.

A second condition is a new pack configuration (AC-049): nothing in this module
names axSpA-specific signals or rules, so it needs no change to load one.

Pure functions only: no database access. `app/services.py` gathers a patient's intake
answers and clinical evidence and calls into this module to turn them into a tier and
set of ASAS/SPARTAN criteria results (AC-033, AC-035).
"""

import json
from pathlib import Path

from app.conditions.loader import evaluate_criteria as _evaluate_pack_criteria
from app.conditions.packs.axspa import PACK

_ARTIFACT_PATH = Path(__file__).parent / "model_artifact.json"

# The ASAS/SPARTAN criteria this engine evaluates, in the fixed order they are always
# reported (AC-035): every criterion not met for a patient is reported as missing,
# never omitted. Sourced from the axSpA condition pack (AC-048).
CRITERIA: tuple[str, ...] = PACK.criteria

# The one tier produced per patient is always exactly one of these four (AC-033).
TIERS: tuple[str, ...] = ("High", "Moderate", "Low", "Insufficient history")


def _load_model_artifact() -> dict[str, float]:
    """The static, pre-trained weight for each criterion (AC-034): read once from the
    artifact file on disk. Never written back to, and never recomputed from patient
    data: this is inference-only use of a fixed, already-trained artifact.
    """
    with _ARTIFACT_PATH.open() as artifact_file:
        return json.load(artifact_file)


MODEL_ARTIFACT: dict[str, float] = _load_model_artifact()
_TOTAL_WEIGHT = sum(MODEL_ARTIFACT.values()) or 1.0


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
    entry of CRITERIA, met or missing. The signals each criterion reads, and how they
    combine, are the axSpA condition pack's rules (AC-048), not this function's.
    """
    return _evaluate_pack_criteria(
        PACK,
        {
            "stiffness": stiffness,
            "night_pain": night_pain,
            "nsaid_response": nsaid_response,
            "family_history": family_history,
            "body_map": body_map,
            "has_sacroiliitis_evidence": has_sacroiliitis_evidence,
            "has_elevated_crp": has_elevated_crp,
        },
    )


def score_tier(
    criteria_met: dict[str, bool], *, has_named_alternative: bool = False
) -> tuple[str, str]:
    """The single risk tier the rules-plus-model engine produces for a patient
    (AC-033), and the one-line reason behind it. `criteria_met` must already carry
    every entry of CRITERIA (evaluate_criteria always does).

    The static model artifact is used for inference only here: its fixed weights are
    summed for the criteria met, never updated, so scoring is deterministic and
    re-scoring unchanged data always reproduces the identical tier (AC-034). The
    thresholds and minimum-criteria rule that turn that weighted score into a tier
    come from the axSpA condition pack (AC-048).

    `has_named_alternative` is True when a look-alike condition with counter-evidence
    was found on the patient's record (US-016): a named alternative explanation for
    axSpA-supporting findings means the engine never reports High confidence for
    that patient, since a credible competing explanation is on file (AC-039, AC-040).
    """
    met_count = sum(1 for met in criteria_met.values() if met)
    if met_count < PACK.min_criteria_met_to_score:
        return (
            "Insufficient history",
            "No ASAS/SPARTAN criterion is supported by the reachable history on file.",
        )
    model_score = (
        sum(MODEL_ARTIFACT.get(name, 0.0) for name, met in criteria_met.items() if met)
        / _TOTAL_WEIGHT
    )
    if model_score >= PACK.high_threshold:
        tier = "High"
    elif model_score >= PACK.moderate_threshold:
        tier = "Moderate"
    else:
        tier = "Low"
    if has_named_alternative and tier == "High":
        tier = "Moderate"
        reason = (
            "A named alternative condition with counter-evidence is on file, so this "
            "looks like it, isn't: capped at a moderate tier rather than high."
        )
        return tier, reason
    reason = (
        f"{met_count} of {len(CRITERIA)} ASAS/SPARTAN criteria met supports a {tier.lower()} tier."
    )
    return tier, reason
