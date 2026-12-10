"""The backing services this application is configured to reach, and the database-backed
business logic for ingestion, timeline, scoring, worklist, case summary and decisions
(US-029). Routers stay thin HTTP wrappers; the rules tested in tests/unit live here.
"""

import base64
import csv
import io
import json
import os
import time
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import anthropic
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app import scoring
from app.conditions.active_pack import resolve_override_pack
from app.conditions.loader import evaluate_criteria as evaluate_pack_criteria
from app.errors import (
    fhir_resource_not_found,
    ingest_job_not_found,
    invalid_claims_format,
    invalid_ingest_format,
    invalid_invite_link,
    invite_token_not_authorized_for_patient,
    llm_credential_missing,
    patient_not_flagged,
    patient_not_found,
    reason_required,
    share_token_not_found,
    unsupported_resource_type,
    visit_prep_not_ready,
)
from app.models import (
    CriteriaResult,
    Decision,
    ExtractedSignal,
    FhirResource,
    IngestJob,
    IntakeResponse,
    InviteLink,
    Patient,
    Persona,
    PipelineJob,
    Score,
    ShareLink,
    TimelineItem,
    WorkupOutcome,
)

SERVICES = {
    "redis": "REDIS_URL",
    "redis-queue": "REDIS_URL",
}


def configured_services() -> dict[str, bool]:
    """Each service mapped to whether its connection variable is set."""
    return {name: bool(os.getenv(var)) for name, var in SERVICES.items()}


# The suggested workup items shown for a flagged (High or Moderate) tier (AC-056):
# the same candidate items apply at either tier, since both warrant the clinician's
# attention. "Insufficient history" instead gets its own "what we need" list, built
# per patient by _missing_data_needs from the ASAS/SPARTAN criteria left unmet.
_FLAGGED_TIER_WORKUP: list[dict[str, str]] = [
    {"item": "CRP", "reason": "An elevated level corroborates an inflammatory process."},
    {"item": "ESR", "reason": "A second, complementary marker of systemic inflammation."},
    {
        "item": "HLA-B27",
        "reason": "Supports classification when inflammatory markers and history align.",
    },
    {
        "item": "SI-joint MRI",
        "reason": "Confirms or rules out imaging evidence of sacroiliitis.",
    },
    {
        "item": "Rheumatology referral",
        "reason": "A specialist assessment is warranted given the suspicion of axSpA.",
    },
]

_WORKUP_BY_TIER: dict[str, list[dict[str, str]]] = {
    "High": _FLAGGED_TIER_WORKUP,
    "Moderate": _FLAGGED_TIER_WORKUP,
    "Low": [],
    "Insufficient history": [],
}

# Named missing data behind each unmet ASAS/SPARTAN criterion (AC-042): shown as the
# "what we need" list on an Insufficient history result, naming the specific data the
# engine still needs rather than leaving the clinician with an empty workup list.
_NEEDED_DATA_BY_CRITERION: dict[str, dict[str, str]] = {
    "Inflammatory back pain": {
        "item": "Symptom intake on stiffness and night pain",
        "reason": "Neither intake question has been answered, so inflammatory back pain cannot be assessed.",
    },
    "Positive NSAID response": {
        "item": "Symptom intake on NSAID response",
        "reason": "The intake question on NSAID response is unanswered.",
    },
    "Family history of axSpA": {
        "item": "Symptom intake on family history",
        "reason": "The intake question on family history is unanswered.",
    },
    "Elevated inflammatory markers (CRP)": {
        "item": "A CRP lab result",
        "reason": "No CRP result is reachable on this patient's record.",
    },
    "Imaging or clinical evidence of sacroiliitis": {
        "item": "A sacroiliac or lumbar imaging report",
        "reason": "No imaging report or clinical finding of sacroiliitis is reachable.",
    },
    "Peripheral or extra-articular manifestation": {
        "item": "Symptom intake body map",
        "reason": "No body region has been marked on the intake body map.",
    },
}


def _missing_data_needs(criteria_met: dict[str, bool]) -> list[dict[str, str]]:
    """The "what we need" list for an Insufficient history result (AC-042): the named
    missing data behind each ASAS/SPARTAN criterion the patient does not yet meet.
    """
    return [
        _NEEDED_DATA_BY_CRITERION[name]
        for name in scoring.CRITERIA
        if not criteria_met.get(name, False)
    ]


def _has_sacroiliitis_evidence(
    red_flags: list[TimelineItem], extracted_signals: list[ExtractedSignal]
) -> bool:
    """Imaging or clinical evidence of sacroiliitis already found on the patient's
    record (one of the ASAS/SPARTAN criteria, AC-035): a red-flag timeline finding, or
    an LLM-extracted signal naming sacroiliitis.
    """
    if red_flags:
        return True
    return any("sacroiliitis" in signal.description.lower() for signal in extracted_signals)


# A keyword in a red-flag timeline finding's own wording to the other ASAS/SPARTAN
# criterion it already evidences (AC-035): a patient whose history was entered
# directly as red-flag clinical findings (never through intake, for example a patient
# seeded with an existing merged clinical timeline) still has the criteria that
# wording supports counted, the same way an intake answer or extracted signal does.
_RED_FLAG_CRITERION_KEYWORDS: dict[str, tuple[str, ...]] = {
    "Inflammatory back pain": ("back pain", "stiffness"),
    "Positive NSAID response": ("nsaid",),
    "Family history of axSpA": ("family history",),
    "Elevated inflammatory markers (CRP)": ("crp",),
    "Peripheral or extra-articular manifestation": ("peripheral", "extra-articular"),
}


def _red_flag_criteria_met(red_flags: list[TimelineItem]) -> dict[str, bool]:
    """Which of the non-sacroiliitis ASAS/SPARTAN criteria a patient's red-flag
    timeline findings already evidence by their own wording (AC-035)."""
    summaries = [item.summary.lower() for item in red_flags]
    return {
        criterion: any(keyword in summary for summary in summaries for keyword in keywords)
        for criterion, keywords in _RED_FLAG_CRITERION_KEYWORDS.items()
    }


def _latest_intake(db: Session, patient_id: str) -> IntakeResponse | None:
    return db.scalars(
        select(IntakeResponse)
        .where(IntakeResponse.patient_id == patient_id)
        .order_by(IntakeResponse.created_at.desc())
    ).first()


def get_patient_or_404(db: Session, patient_id: str) -> Patient:
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise patient_not_found()
    return patient


# The environment variable the configured LLM API credential is read from (US-025,
# AC-062), documented in .env.example. The underlying call is to the Anthropic SDK
# (`anthropic`, already in requirements.txt), but the credential itself is named after
# the role it plays here (the LLM used for signal extraction), not the vendor.
LLM_CREDENTIAL_ENV_VAR = "LLM_API_KEY"

# Only these resource types' free text ever reaches extraction (AC-060); a report's
# imaging pixels are never processed (AC-061, NFR-017).
SIGNAL_SOURCE_RESOURCE_TYPES = ("DiagnosticReport", "DocumentReference")

_SIGNAL_EXTRACTION_MODEL = "claude-3-5-haiku-latest"

_SIGNAL_EXTRACTION_PROMPT = (
    "You are a clinical assistant extracting axSpA-relevant signals (for example "
    "sacroiliitis wording or inflammatory back pain) from the report or note text "
    "below. Reply with a JSON array of short signal descriptions found in the text, "
    "or an empty array when none are relevant. Reply with only the JSON array.\n\n"
    "Text:\n{text}"
)


def _resource_report_text(resource: FhirResource) -> str:
    """The free text of a DiagnosticReport/DocumentReference resource.

    Reads only text fields and text-typed attachments, so an image attachment's
    binary content is never decoded or inspected, however it is corrupted (AC-061,
    NFR-017): only this function, never the attachment's bytes, decides what is
    "read" from a report.
    """
    data = resource.data if isinstance(resource.data, dict) else {}
    parts: list[str] = []
    for field in ("conclusion", "description"):
        value = data.get(field)
        if isinstance(value, str) and value.strip():
            parts.append(value)
    narrative = data.get("text")
    if isinstance(narrative, dict):
        div = narrative.get("div")
        if isinstance(div, str) and div.strip():
            parts.append(div)
    for list_field in ("presentedForm", "content"):
        for entry in data.get(list_field) or []:
            attachment = entry.get("attachment") if isinstance(entry, dict) else None
            if not isinstance(attachment, dict):
                continue
            content_type = attachment.get("contentType") or ""
            if content_type and not content_type.startswith("text/"):
                # Never an image (or any other binary) attachment: its data is never
                # read, decoded or otherwise processed (AC-061, NFR-017).
                continue
            title = attachment.get("title")
            if isinstance(title, str) and title.strip():
                parts.append(title)
            encoded = attachment.get("data")
            if isinstance(encoded, str) and encoded:
                try:
                    parts.append(base64.b64decode(encoded).decode("utf-8"))
                except (ValueError, UnicodeDecodeError):
                    continue
    return "\n".join(parts)


def _call_llm(text: str) -> list[str]:
    """Ask the configured LLM for the axSpA-relevant signals in `text`.

    Raises llm_credential_missing() when no LLM API credential is configured, so a
    caller is told clearly rather than the extraction failing silently (AC-062,
    NFR-016).
    """
    api_key = os.getenv(LLM_CREDENTIAL_ENV_VAR)
    if not api_key:
        raise llm_credential_missing()
    client = anthropic.Anthropic(api_key=api_key)
    response = client.messages.create(
        model=_SIGNAL_EXTRACTION_MODEL,
        max_tokens=512,
        messages=[{"role": "user", "content": _SIGNAL_EXTRACTION_PROMPT.format(text=text)}],
    )
    reply = "".join(
        block.text for block in response.content if getattr(block, "type", None) == "text"
    )
    try:
        signals = json.loads(reply)
    except (json.JSONDecodeError, TypeError):
        return []
    if not isinstance(signals, list):
        return []
    return [signal.strip() for signal in signals if isinstance(signal, str) and signal.strip()]


def extract_signals(db: Session, patient_id: str) -> list[ExtractedSignal]:
    """Extract axSpA-relevant signals from a patient's report/note free text,
    linked back to the FhirResource they came from (AC-060).

    Only DiagnosticReport/DocumentReference resources are considered, and only
    their text (AC-061, NFR-017). A patient with none of that text is never sent to
    the LLM and never requires a credential. When such text exists, a missing LLM
    credential is raised clearly before anything is read or written (AC-062,
    NFR-016), rather than extraction silently returning nothing.
    """
    candidates = [
        (resource, _resource_report_text(resource))
        for resource in list_fhir_resources(db, patient_id)
        if resource.resource_type in SIGNAL_SOURCE_RESOURCE_TYPES
    ]
    sources = [(resource, text) for resource, text in candidates if text.strip()]
    if not sources:
        return []
    if not os.getenv(LLM_CREDENTIAL_ENV_VAR):
        raise llm_credential_missing()

    db.execute(delete(ExtractedSignal).where(ExtractedSignal.patient_id == patient_id))
    signals: list[ExtractedSignal] = []
    for resource, text in sources:
        for description in _call_llm(text):
            signal = ExtractedSignal(
                id=str(uuid4()),
                patient_id=patient_id,
                fhir_resource_id=resource.id,
                description=description,
                created_at=datetime.now(UTC),
            )
            db.add(signal)
            signals.append(signal)
    db.flush()
    return signals


# Look-alike conditions that can present like axSpA (AC-037): keyword to look for
# (case-insensitively) in a stored Condition resource's code text, and the fixed
# explanation of why that label may not fully explain axSpA-supporting findings.
_CONFLICTING_LABEL_EXPLANATIONS: dict[str, str] = {
    "fibromyalgia": (
        "Fibromyalgia can cause widespread pain and stiffness that overlaps with "
        "axSpA symptoms, but it does not explain sacroiliitis or elevated "
        "inflammatory markers."
    ),
    "anxiety": (
        "Anxiety can heighten pain perception and sleep disruption in ways that "
        "resemble axSpA symptoms, but it does not explain objective inflammatory "
        "or imaging findings."
    ),
    "osteitis condensans ilii": (
        "Osteitis condensans ilii can show sclerosis on sacroiliac imaging that "
        "looks like sacroiliitis, but it is a degenerative, non-inflammatory "
        "finding and does not explain elevated inflammatory markers or a positive "
        "NSAID response."
    ),
}


def _conflicting_labels(resources: list[FhirResource]) -> list[dict]:
    """Conflicting labels found on the patient's record (e.g. fibromyalgia, anxiety)
    that may look like axSpA, each named alongside why it may not fully explain the
    findings, and linked to the specific source record it came from (AC-037, AC-038).
    """
    labels: list[dict] = []
    for resource in resources:
        if resource.resource_type != "Condition":
            continue
        data = resource.data if isinstance(resource.data, dict) else {}
        code = data.get("code")
        text = code.get("text") if isinstance(code, dict) else None
        if not isinstance(text, str) or not text.strip():
            continue
        normalized = text.strip().lower()
        for keyword, explanation in _CONFLICTING_LABEL_EXPLANATIONS.items():
            if keyword in normalized:
                labels.append(
                    {"label": text.strip(), "explanation": explanation, "source_id": resource.id}
                )
                break
    return labels


def _evidence_against(conflicting_labels: list[dict]) -> list[dict]:
    """Evidence against the axSpA flag (AC-036): one item per conflicting label found
    on the record, naming why it may not fully explain the findings, linked to the
    same source record as the label (AC-038).
    """
    return [
        {
            "description": (
                f"{item['label']} is recorded and may not fully explain these "
                f"findings: {item['explanation']}"
            ),
            "source_id": item["source_id"],
        }
        for item in conflicting_labels
    ]


# A keyword in a DiagnosticReport/DocumentReference's own free text to the ASAS/SPARTAN
# criterion it would otherwise support (AC-036): when one of these appears negated
# (preceded by a negation marker such as "no " or "not "), the finding counts as
# evidence against the axSpA flag rather than for it, linked to the record it came
# from (AC-038).
_COUNTER_EVIDENCE_CRITERION_KEYWORDS: dict[str, tuple[str, ...]] = {
    "Inflammatory back pain": ("back pain", "stiffness", "worse after rest"),
    "Positive NSAID response": ("nsaid",),
    "Family history of axSpA": ("family history",),
    "Elevated inflammatory markers (CRP)": ("crp",),
    "Peripheral or extra-articular manifestation": ("peripheral", "extra-articular"),
}

# Words that negate a nearby criterion keyword (AC-036): found within a short window
# immediately before the keyword, so "no morning stiffness" counts against the
# "Inflammatory back pain" criterion but "stiffness" alone does not.
_NEGATION_MARKERS = ("no ", "not ", "denies", "without", "negative for", "ruled out", "resolved")

# How many characters before a matched keyword are checked for a negation marker.
_NEGATION_WINDOW = 20


def _counter_evidence(resources: list[FhirResource]) -> list[dict]:
    """Evidence against the axSpA flag found directly in a report or note's own free
    text (AC-036): a criterion-supporting phrase that is explicitly negated nearby
    (e.g. "no morning stiffness", "symptoms not worse after rest") counts as evidence
    against that finding, linked to the specific source record it came from (AC-038),
    independent of (and additional to) any conflicting label found on the record.
    """
    items: list[dict] = []
    for resource in resources:
        if resource.resource_type not in SIGNAL_SOURCE_RESOURCE_TYPES:
            continue
        text = _resource_report_text(resource)
        if not text.strip():
            continue
        lowered = text.lower()
        for criterion, keywords in _COUNTER_EVIDENCE_CRITERION_KEYWORDS.items():
            for keyword in keywords:
                index = lowered.find(keyword)
                if index == -1:
                    continue
                window = lowered[max(0, index - _NEGATION_WINDOW) : index]
                if any(marker in window for marker in _NEGATION_MARKERS):
                    items.append(
                        {
                            "description": (
                                f"No {criterion.lower()} evidence found ('{keyword}' "
                                f"negated): {text.strip()}"
                            ),
                            "source_id": resource.id,
                        }
                    )
    return items


def _criterion_source_ids(
    *,
    criteria_met: dict[str, bool],
    intake: IntakeResponse | None,
    red_flags: list[TimelineItem],
    resource_evidence: list[dict],
    extracted_signals: list[ExtractedSignal],
) -> dict[str, str | None]:
    """The specific source record each met ASAS/SPARTAN criterion came from, for
    100% of flags (AC-038, NFR-012); None for a criterion that is not met, since it
    then has no evidencing record to link to.
    """
    sources: dict[str, str | None] = dict.fromkeys(scoring.CRITERIA)
    if criteria_met.get("Elevated inflammatory markers (CRP)") and resource_evidence:
        sources["Elevated inflammatory markers (CRP)"] = resource_evidence[0]["source_id"]
    sacroiliitis = "Imaging or clinical evidence of sacroiliitis"
    if criteria_met.get(sacroiliitis):
        if red_flags:
            sources[sacroiliitis] = red_flags[0].id
        else:
            matched_signal = next(
                (
                    signal
                    for signal in extracted_signals
                    if "sacroiliitis" in signal.description.lower()
                ),
                None,
            )
            if matched_signal is not None:
                sources[sacroiliitis] = matched_signal.fhir_resource_id
    for criterion, keywords in _RED_FLAG_CRITERION_KEYWORDS.items():
        if not criteria_met.get(criterion) or sources.get(criterion):
            continue
        matched_flag = next(
            (
                flag
                for flag in red_flags
                if any(keyword in flag.summary.lower() for keyword in keywords)
            ),
            None,
        )
        if matched_flag is not None:
            sources[criterion] = matched_flag.id
        elif intake is not None:
            sources[criterion] = intake.id
    return sources


def _score_with_pack(pack, criteria_met: dict[str, bool]) -> tuple[str, str]:
    """The tier and one-line reason for a newly supplied condition pack (AC-049): the
    same minimum-criteria-met and threshold rule app/scoring.py applies for axSpA, but
    driven entirely by this pack's own weights and thresholds, so a brand-new
    condition scores correctly from its own configuration alone, with no change to
    app/scoring.py itself.
    """
    met_count = sum(1 for met in criteria_met.values() if met)
    if met_count < pack.min_criteria_met_to_score:
        return (
            "Insufficient history",
            f"No {pack.name} criterion is supported by the reachable history on file.",
        )
    total_weight = sum(pack.weights.values()) or 1.0
    weighted_score = (
        sum(pack.weights.get(name, 0.0) for name, met in criteria_met.items() if met) / total_weight
    )
    if weighted_score >= pack.high_threshold:
        tier = "High"
    elif weighted_score >= pack.moderate_threshold:
        tier = "Moderate"
    else:
        tier = "Low"
    reason = (
        f"{met_count} of {len(pack.criteria)} {pack.name} criteria met supports a "
        f"{tier.lower()} tier."
    )
    return tier, reason


def trigger_score(db: Session, patient_id: str, *, extract_signals_enabled: bool = True) -> Score:
    """(Re)score a patient with the rules-plus-model engine (US-014): the ASAS/SPARTAN
    criteria rules are evaluated from the patient's intake answers and the clinical
    evidence already found on their record (red-flag timeline findings, an elevated
    CRP lab result, and any signal the LLM extraction service pulls from their
    report/note text, US-025, AC-060), then combined with the static pre-trained model
    artifact for inference only (AC-034) to produce a single tier (AC-033).

    Re-scoring unchanged data always reproduces the identical tier and criteria
    (AC-034): nothing here fits or updates the model, and the criteria rules are pure
    functions of the patient's current intake answers and evidence.

    `extract_signals_enabled` is False only for the ingest-to-summary demo path
    (US-027, AC-065): that path must land in under 60 seconds and without depending on
    an LLM credential being configured (NFR-001, NFR-016), so it skips the
    network-bound signal extraction step rather than risk its latency or a missing
    credential.
    """
    patient = get_patient_or_404(db, patient_id)
    red_flags = list(
        db.scalars(
            select(TimelineItem).where(
                TimelineItem.patient_id == patient.id, TimelineItem.is_red_flag.is_(True)
            )
        ).all()
    )
    extracted_signals = extract_signals(db, patient.id) if extract_signals_enabled else []
    resources = list_fhir_resources(db, patient.id)
    resource_evidence = _elevated_lab_evidence(resources)
    intake = _latest_intake(db, patient.id)

    # A newly supplied condition pack configuration takes over scoring entirely
    # (AC-049): nothing axSpA-specific below (its criterion-keyword sourcing, its
    # model-artifact weighting, its named-alternative capping) applies to a condition
    # it never described, so a supplied pack is read purely through the generic
    # loader and scored from its own configured weights and thresholds instead.
    override_pack = resolve_override_pack()
    pack_inputs = {
        "stiffness": intake.stiffness if intake else None,
        "night_pain": intake.night_pain if intake else None,
        "nsaid_response": intake.nsaid_response if intake else None,
        "family_history": intake.family_history if intake else None,
        "body_map": intake.body_map if intake else None,
        "has_sacroiliitis_evidence": _has_sacroiliitis_evidence(red_flags, extracted_signals),
        "has_elevated_crp": bool(resource_evidence),
    }
    conflicting_labels = _conflicting_labels(resources)
    if override_pack is not None:
        pack_criteria = override_pack.criteria
        criteria_met = evaluate_pack_criteria(override_pack, pack_inputs)
        tier, reason = _score_with_pack(override_pack, criteria_met)
    else:
        pack_criteria = scoring.CRITERIA
        criteria_met = scoring.evaluate_criteria(**pack_inputs)
        for criterion, met in _red_flag_criteria_met(red_flags).items():
            criteria_met[criterion] = criteria_met[criterion] or met
        tier, reason = scoring.score_tier(
            criteria_met, has_named_alternative=bool(conflicting_labels)
        )

    priority_evidence = _priority_evidence(resources)
    top_evidence = list(priority_evidence)
    top_evidence.extend({"description": item.summary, "source_id": item.id} for item in red_flags)
    top_evidence.extend(resource_evidence)
    top_evidence.extend(
        {"description": signal.description, "source_id": signal.fhir_resource_id}
        for signal in extracted_signals
    )
    criterion_sources = (
        {}
        if override_pack is not None
        else _criterion_source_ids(
            criteria_met=criteria_met,
            intake=intake,
            red_flags=red_flags,
            resource_evidence=resource_evidence,
            extracted_signals=extracted_signals,
        )
    )
    score = db.get(Score, patient.id)
    if score is None:
        score = Score(patient_id=patient.id, created_at=datetime.now(UTC))
        db.add(score)
    score.tier = tier
    score.reason = reason
    score.top_evidence = top_evidence
    score.evidence_for = top_evidence
    score.evidence_against = _evidence_against(conflicting_labels) + _counter_evidence(resources)
    score.conflicting_labels = conflicting_labels
    score.suggested_workup = (
        []
        if override_pack is not None
        else (
            _missing_data_needs(criteria_met)
            if tier == "Insufficient history"
            else _WORKUP_BY_TIER[tier]
        )
    )
    score.created_at = datetime.now(UTC)
    db.flush()

    db.execute(delete(CriteriaResult).where(CriteriaResult.patient_id == patient.id))
    for criterion in pack_criteria:
        db.add(
            CriteriaResult(
                id=str(uuid4()),
                patient_id=patient.id,
                criterion=criterion,
                met=criteria_met[criterion],
                source_id=criterion_sources.get(criterion),
            )
        )
    db.flush()
    db.commit()
    return score


def get_criteria_results(db: Session, patient_id: str) -> list[CriteriaResult]:
    """The ASAS/SPARTAN criteria met and missing for a patient's latest score
    (AC-035); empty for a patient who has not yet been scored.
    """
    get_patient_or_404(db, patient_id)
    return list(
        db.scalars(select(CriteriaResult).where(CriteriaResult.patient_id == patient_id)).all()
    )


# A negative workup outcome lowers a patient's tier by one step rather than clearing it
# outright (AC-043): a Low or Insufficient history tier has nowhere lower to go.
_LOWERED_TIER = {
    "High": "Moderate",
    "Moderate": "Low",
    "Low": "Low",
    "Insufficient history": "Insufficient history",
}


# The tier a patient must currently carry for a workup outcome to be recordable at all
# (AC-043): recording one for a patient who is not currently flagged is rejected rather
# than silently accepted (TC-113).
_FLAGGED_TIER = "High"


def record_workup_outcome(db: Session, patient_id: str, outcome: dict) -> Score:
    """Record a negative workup outcome (HLA-B27, CRP, MRI) for a previously flagged
    patient: lowers the tier internally by one step and marks the patient's visit-prep
    sheet to carry a non-alarming post-workup update (US-018, AC-043; US-013, AC-032).

    Rejected with patient_not_flagged() when the patient's current tier is not High
    (never scored, or already Moderate/Low/Insufficient history), so the tier is left
    unchanged and no outcome record is created (TC-113).

    Never exposes the outcome's own clinical detail, the tier, or a disease name to the
    patient side (AC-027, NFR-009): only the `lowered_by_workup` flag is set here, and
    `get_visit_prep` turns that into one fixed, plain-language sentence.
    """
    patient = get_patient_or_404(db, patient_id)
    score = db.get(Score, patient.id)
    if score is None or score.tier != _FLAGGED_TIER:
        raise patient_not_flagged()
    db.add(
        WorkupOutcome(
            id=str(uuid4()),
            patient_id=patient.id,
            hla_b27=outcome["hla_b27"],
            crp=outcome["crp"],
            mri=outcome["mri"],
            created_at=datetime.now(UTC),
        )
    )
    score.tier = _LOWERED_TIER.get(score.tier, score.tier)
    score.lowered_by_workup = True
    score.created_at = datetime.now(UTC)
    db.flush()
    db.commit()
    return score


def get_case_summary(db: Session, patient_id: str) -> Score | None:
    """The patient's latest score, or None when they have not yet been scored
    (AC-035): no tier or criteria list is shown until POST /patients/{id}/score has
    run, rather than scoring the patient as a side effect of merely viewing them.
    """
    get_patient_or_404(db, patient_id)
    return db.get(Score, patient_id)


# Generic, non-diagnostic prompts for the visit-prep sheet: they never name a disease or
# cite the engine's own findings, only invite the patient to describe what they notice
# (AC-027, NFR-009).
_VISIT_PREP_QUESTIONS = (
    "Has anything changed since your last visit?",
    "Are your symptoms better, the same, or worse than before?",
    "Is there anything you would like your clinician to know before your visit?",
)

# The one fixed, non-alarming sentence shown once a negative workup outcome has lowered
# a patient's tier internally (AC-032): plain language only, never the outcome's own
# clinical detail, a risk score, a tier or a disease name (AC-027, NFR-009).
_POST_WORKUP_UPDATE_MESSAGE = (
    "Good news: the findings we were watching have been ruled out. Your recent test "
    "results came back reassuring, and nothing concerning was found. There is nothing "
    "further you need to do right now."
)


def get_visit_prep(db: Session, patient_id: str) -> dict:
    """The patient-facing visit-prep sheet: a plain-language timeline, the patterns in
    what the patient has already told us, and questions to think about before the visit
    (US-013). Built only from the patient's own timeline and intake answers, never from
    the scoring engine, so a risk score, risk tier or named likely disease is never
    included here even once one has been computed for this patient (AC-027, NFR-009).
    """
    get_patient_or_404(db, patient_id)
    entries = get_timeline(db, patient_id)
    timeline = [{"date": entry["date"], "description": entry["summary"]} for entry in entries]
    patterns: list[str] = []
    questions: list[str] = []
    intake = db.scalars(
        select(IntakeResponse)
        .where(IntakeResponse.patient_id == patient_id)
        .order_by(IntakeResponse.created_at.desc())
    ).first()
    # Patterns and questions only make sense once the patient has told us something
    # (AC-028): before intake is complete there is nothing yet worth raising or asking
    # about, so both stay empty rather than show generic content from no data (TC-105).
    if intake is not None:
        patterns.append(f"Morning stiffness: {intake.stiffness}")
        patterns.append(f"Night pain: {intake.night_pain}")
        patterns.append(f"Response to NSAIDs: {intake.nsaid_response}")
        # Never echo the family-history answer verbatim: patients are asked about family
        # history of a named condition, so its free text can itself name a disease
        # (AC-029, NFR-009); only its presence is surfaced as a pattern worth raising.
        patterns.append("A relevant family history was reported.")
        questions = list(_VISIT_PREP_QUESTIONS)
    score = db.get(Score, patient_id)
    post_workup_update = (
        _POST_WORKUP_UPDATE_MESSAGE if score is not None and score.lowered_by_workup else None
    )
    return {
        "timeline": timeline,
        "patterns": patterns,
        "questions": questions,
        "post_workup_update": post_workup_update,
    }


def record_intake_answer(
    db: Session, patient_id: str, question: str, answer: str
) -> TimelineItem | FhirResource:
    """Store a patient-reported intake answer and add it to the timeline (AC-067).

    A patient built from the canonical FHIR ingestion pipeline (US-005) already holds
    its records as FhirResource rows; its intake answer is stored the same way, as an
    Observation tagged patient-reported, so it reads back tagged "You told us" (AC-014)
    alongside the rest of its timeline. A patient with no FhirResource rows yet (the
    pre-existing session-based timeline, AC-067) keeps the plain TimelineItem it always
    used.
    """
    patient = get_patient_or_404(db, patient_id)
    has_fhir_resources = (
        db.scalars(
            select(FhirResource.id).where(FhirResource.patient_id == patient.id).limit(1)
        ).first()
        is not None
    )
    if has_fhir_resources:
        return store_fhir_resource(
            db,
            patient.id,
            "Observation",
            SOURCE_PATIENT_REPORTED,
            {"question": question, "answer": answer},
        )
    item = TimelineItem(
        id=str(uuid4()),
        patient_id=patient.id,
        occurred_at=datetime.now(UTC),
        source="patient-reported",
        summary=f"{question} {answer}",
        question=question,
        answer=answer,
    )
    db.add(item)
    db.flush()
    db.commit()
    return item


def record_intake_submission(
    db: Session,
    patient_id: str,
    *,
    stiffness: str,
    night_pain: str,
    nsaid_response: str,
    family_history: str,
    body_map: str,
) -> FhirResource:
    """Store a completed one-question-per-screen symptom intake (US-009, AC-026).

    All five required topics are persisted on the dedicated IntakeResponse row, and
    mirrored into a FhirResource tagged patient-reported so it reads back tagged "You
    told us" (AC-014) and appears on the timeline alongside the rest of the patient's
    record. Only the five answers are stored: any other field a client sent (such as a
    "why we ask" explanation) never reaches this function, because IntakeSubmitRequest
    (app/schemas.py) only carries these five.
    """
    patient = get_patient_or_404(db, patient_id)
    response = IntakeResponse(
        id=str(uuid4()),
        patient_id=patient.id,
        stiffness=stiffness,
        night_pain=night_pain,
        nsaid_response=nsaid_response,
        family_history=family_history,
        body_map=body_map,
        created_at=datetime.now(UTC),
    )
    db.add(response)
    db.flush()
    return store_fhir_resource(
        db,
        patient.id,
        "Observation",
        SOURCE_PATIENT_REPORTED,
        {
            "stiffness": stiffness,
            "nightPain": night_pain,
            "nsaidResponse": nsaid_response,
            "familyHistory": family_history,
            "bodyMap": body_map,
        },
    )


# A CRP reading at or above this level is read as an elevated, inflammation-supporting
# result (common assay normal range tops out under this), rather than every CRP value
# being cited as top evidence (AC-021).
_CRP_ELEVATED_MG_PER_L = 10.0


def _elevated_lab_evidence(resources: list[FhirResource]) -> list[dict]:
    """Elevated CRP lab results among a patient's stored resources, cited as top
    evidence linked back to the exact resource they came from (AC-021), so opening
    that reference resolves to the same timeline item and source record (AC-022).
    """
    evidence: list[dict] = []
    for resource in resources:
        if resource.resource_type != "Observation":
            continue
        data = resource.data if isinstance(resource.data, dict) else {}
        code = data.get("code")
        label = code.get("text") if isinstance(code, dict) else None
        if not isinstance(label, str) or "crp" not in label.lower():
            continue
        quantity = data.get("valueQuantity")
        value = quantity.get("value") if isinstance(quantity, dict) else None
        if not isinstance(value, int | float) or value < _CRP_ELEVATED_MG_PER_L:
            continue
        unit = quantity.get("unit") if isinstance(quantity, dict) else None
        date = _resource_clinical_date(resource) or resource.created_at
        value_text = f"{value:g}"
        date_text = f"{date.day} {date.strftime('%b %Y')}"
        description = f"Elevated {label} ({value_text} {unit}) on {date_text}".strip()
        evidence.append({"description": description, "source_id": resource.id})
    return evidence


# A named, recognized finding on the patient's record that is more specific than any
# lab value or red-flag summary alone (US-019, AC-047): keyword (matched
# case-insensitively, anywhere in the resource's own coded label or free text) to the
# fixed, one-line description cited for it. Ranked ahead of every other evidence item
# in top_evidence, so a side-door presentation (reached through a seemingly unrelated
# finding rather than the classic back-pain path) still surfaces its strongest,
# most specific evidence first.
_PRIORITY_EVIDENCE_KEYWORDS: dict[str, str] = {
    "uveitis": (
        "Uveitis is recorded: a recognized extra-articular manifestation of axSpA, "
        "and the strongest, most specific evidence on this patient's record."
    ),
}


def _resource_label_text(resource: FhirResource) -> str:
    """All of a resource's own free text worth searching for a named finding (AC-047):
    its coded label (e.g. a Condition or Observation's code.text), alongside any
    report/note text it carries.
    """
    data = resource.data if isinstance(resource.data, dict) else {}
    code = data.get("code")
    label = code.get("text") if isinstance(code, dict) else None
    parts = [label] if isinstance(label, str) else []
    report_text = _resource_report_text(resource)
    if report_text:
        parts.append(report_text)
    return "\n".join(parts)


def _priority_evidence(resources: list[FhirResource]) -> list[dict]:
    """The patient's strongest, most specific evidence (AC-047): a finding naming one
    of _PRIORITY_EVIDENCE_KEYWORDS anywhere on the record, linked to the exact source
    record it came from (AC-038). Ranked first in top_evidence ahead of every other
    evidence item, since a named, recognized manifestation like uveitis is more
    specific than a lab value or a red-flag summary alone.
    """
    evidence: list[dict] = []
    for resource in resources:
        text = _resource_label_text(resource).lower()
        for keyword, description in _PRIORITY_EVIDENCE_KEYWORDS.items():
            if keyword in text:
                evidence.append({"description": description, "source_id": resource.id})
                break
    return evidence


def _fhir_resource_summary(resource: FhirResource) -> str:
    """A short display summary for a FHIR resource shown on the timeline."""
    data = resource.data if isinstance(resource.data, dict) else {}
    for field in ("code", "medicationCodeableConcept"):
        value = data.get(field)
        if isinstance(value, dict) and value.get("text"):
            return value["text"]
    content = data.get("content")
    if isinstance(content, list) and content:
        attachment = content[0].get("attachment") if isinstance(content[0], dict) else None
        if isinstance(attachment, dict) and attachment.get("title"):
            return attachment["title"]
    return f"{resource.resource_type} record"


# The fields a FHIR R4 resource (or a stored claims row) carries its own clinical event
# date under, tried in order. A resource with none of these (for example, a bare
# demographic Patient resource) falls back to its ingestion timestamp instead of being
# excluded, so it still merges onto the timeline rather than vanishing silently.
_CLINICAL_DATE_FIELDS = (
    "recordedDate",
    "effectiveDateTime",
    "authoredOn",
    "onsetDateTime",
    "performedDateTime",
    "issued",
    "service_date",
    "date",
)


def _parse_clinical_date(value: object) -> datetime | None:
    """Parse a FHIR/claims date or date-time string, or return None.

    Returned naive (no tzinfo), the same shape `created_at`/`occurred_at` come back as
    from the database, so sorting and comparing never mixes aware and naive values.
    """
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        try:
            parsed = datetime.strptime(text, "%Y-%m-%d")
        except ValueError:
            return None
    return parsed.replace(tzinfo=None)


def _resource_clinical_date(resource: FhirResource) -> datetime | None:
    """The clinical event date a stored resource carries in its own data, if any."""
    data = resource.data if isinstance(resource.data, dict) else {}
    for field in _CLINICAL_DATE_FIELDS:
        parsed = _parse_clinical_date(data.get(field))
        if parsed is not None:
            return parsed
    period = data.get("period")
    if isinstance(period, dict):
        parsed = _parse_clinical_date(period.get("start"))
        if parsed is not None:
            return parsed
    return None


def _ensure_utc(value: datetime) -> datetime:
    """A stored timestamp back as UTC-aware, however it round-tripped through the
    database (a timezone-naive column loses its offset on read): every stored
    timestamp is written with datetime.now(UTC), so a naive value read back is always
    UTC, never local time. Without this, a client reading the date back gets no
    offset and cannot compare it against its own UTC clock (AC-019, TC-083).
    """
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


def get_timeline(db: Session, patient_id: str) -> list[dict]:
    """The merged, date-ordered timeline: session-based TimelineItem rows alongside
    canonical FhirResource rows, each tagged with its source origin (AC-013, AC-067).

    Each record/claim is dated by its own clinical event date when its data carries one
    (AC-018, AC-019), falling back to its ingestion timestamp otherwise; a patient-reported
    item is always dated by when it was submitted, never a date parsed from its answer
    text (AC-019). Every FHIR R4 resource type a persona is ingested with, including its
    Patient resource, is represented and retrievable (AC-013).
    """
    get_patient_or_404(db, patient_id)
    entries: list[dict] = []
    for item in db.scalars(select(TimelineItem).where(TimelineItem.patient_id == patient_id)).all():
        entries.append(
            {
                "date": _ensure_utc(item.occurred_at),
                "source": item.source,
                "summary": item.summary,
                "question": item.question,
                "answer": item.answer,
                "resource_type": None,
                "resource_id": None,
            }
        )
    for resource in db.scalars(
        select(FhirResource).where(FhirResource.patient_id == patient_id)
    ).all():
        if resource.source == SOURCE_PATIENT_REPORTED:
            date = resource.created_at
        else:
            date = _resource_clinical_date(resource) or resource.created_at
        entries.append(
            {
                "date": _ensure_utc(date),
                "source": source_label(resource.source),
                "summary": _fhir_resource_summary(resource),
                "question": None,
                "answer": None,
                "resource_type": resource.resource_type,
                "resource_id": resource.id,
            }
        )
    entries.sort(key=lambda entry: entry["date"])
    return entries


# A stretch this wide between two consecutive timeline dates is shown as a gap rather
# than hidden (AC-020); shorter stretches are ordinary spacing between routine visits.
TIMELINE_GAP_THRESHOLD = timedelta(days=180)


def compute_timeline_gaps(entries: list[dict]) -> list[dict]:
    """The visible gaps in reachable history: stretches between consecutive timeline
    items wider than TIMELINE_GAP_THRESHOLD (AC-020). `entries` must already be sorted
    by date, as get_timeline returns them.
    """
    gaps: list[dict] = []
    for previous, current in zip(entries, entries[1:], strict=False):
        if current["date"] - previous["date"] > TIMELINE_GAP_THRESHOLD:
            gaps.append({"start": previous["date"], "end": current["date"]})
    return gaps


_TIER_RANK = {"High": 0, "Moderate": 1, "Low": 2}


def _history_reachable(entries: list[dict]) -> str:
    """How much history is reachable for a patient (AC-051): the span between the
    earliest and latest timeline entry, plus how many distinct sources back it, e.g.
    "9 years, 4 sources". Empty reachable history reads as its own, honest value.
    """
    if not entries:
        return "No history reachable"
    span_days = (entries[-1]["date"] - entries[0]["date"]).days
    sources = {entry["source"] for entry in entries}
    source_word = "source" if len(sources) == 1 else "sources"
    years = span_days / 365.25
    if years >= 1:
        return f"{years:.0f} years, {len(sources)} {source_word}"
    months = max(1, round(span_days / 30))
    month_word = "month" if months == 1 else "months"
    return f"{months} {month_word}, {len(sources)} {source_word}"


def get_worklist(
    db: Session, page: int, page_size: int
) -> tuple[list[dict[str, str]], list[dict[str, str]], int]:
    """The risk-sorted worklist rows and the insufficient-history rows, kept apart."""
    sufficient_rows: list[dict[str, str]] = []
    insufficient_rows: list[dict[str, str]] = []
    for patient in db.scalars(select(Patient)).all():
        row = {
            "patient_id": patient.id,
            "history_link": f"/patients/{patient.id}/timeline",
            "history_reachable": _history_reachable(get_timeline(db, patient.id)),
        }
        score = db.get(Score, patient.id)
        # A patient belongs under Insufficient history either from the static
        # history_status flag (a seeded demo patient) or because the rules-plus-model
        # engine itself scored them Insufficient history (AC-041): either way they are
        # never shown under a ranked tier, and never under Low.
        if patient.history_status == "insufficient" or (
            score is not None and score.tier == "Insufficient history"
        ):
            row["tier"] = "Insufficient history"
            row["reason"] = (
                score.reason
                if score is not None and score.tier == "Insufficient history"
                else "Not enough clinical history is on file to score this patient yet."
            )
            insufficient_rows.append(row)
            continue
        if score is None:
            continue
        row["tier"] = score.tier
        row["reason"] = score.reason
        sufficient_rows.append(row)
    sufficient_rows.sort(key=lambda row: _TIER_RANK.get(row["tier"], 99))
    total = len(sufficient_rows)
    start = (page - 1) * page_size
    return sufficient_rows[start : start + page_size], insufficient_rows, total


def record_decision(db: Session, patient_id: str, decision: str, reason: str) -> Decision:
    patient = get_patient_or_404(db, patient_id)
    if not reason.strip():
        raise reason_required()
    row = db.get(Decision, patient.id)
    if row is None:
        row = Decision(patient_id=patient.id, created_at=datetime.now(UTC))
        db.add(row)
    row.decision = decision
    row.reason = reason
    row.created_at = datetime.now(UTC)
    db.flush()
    db.commit()
    return row


def get_decision(db: Session, patient_id: str) -> Decision | None:
    get_patient_or_404(db, patient_id)
    return db.get(Decision, patient_id)


# The canonical FHIR R4 resource types this platform's data model holds (AC-013).
SUPPORTED_RESOURCE_TYPES = (
    "Patient",
    "Encounter",
    "Condition",
    "Observation",
    "MedicationRequest",
    "Procedure",
    "DiagnosticReport",
    "DocumentReference",
)

# Internal source values a FhirResource is stored with, and the tag it reads back as
# (AC-014): bundle-derived data is a Record, claims data is an Insurance claim, and an
# intake answer is You told us.
SOURCE_RECORD = "record"
SOURCE_INSURANCE_CLAIM = "insurance_claim"
SOURCE_PATIENT_REPORTED = "patient_reported"

_SOURCE_LABELS = {
    SOURCE_RECORD: "Record",
    SOURCE_INSURANCE_CLAIM: "Insurance claim",
    SOURCE_PATIENT_REPORTED: "You told us",
}


def source_label(source: str) -> str:
    """The display tag a stored resource's source origin reads back as (AC-014)."""
    return _SOURCE_LABELS.get(source, source)


def store_fhir_resource(
    db: Session,
    patient_id: str,
    resource_type: str,
    source: str,
    data: dict,
) -> FhirResource:
    """Persist one canonical FHIR R4 resource, tagged with where it came from.

    Rejects any resource type outside the supported FHIR R4 set so the stored model
    never drifts from AC-013; never stores a partial record on a rejected type.
    """
    get_patient_or_404(db, patient_id)
    if resource_type not in SUPPORTED_RESOURCE_TYPES:
        raise unsupported_resource_type()
    # A resource ingested from a FHIR bundle keeps its own FHIR `id` so a timeline item
    # derived from it, and the evidence that cites it, resolve back to the exact same
    # record (AC-021, AC-022); anything without one (a claims row, an intake answer)
    # gets a generated id instead.
    own_id = data.get("id") if isinstance(data, dict) else None
    resource = FhirResource(
        id=own_id if isinstance(own_id, str) and own_id else str(uuid4()),
        patient_id=patient_id,
        resource_type=resource_type,
        source=source,
        data=data,
        created_at=datetime.now(UTC),
    )
    db.add(resource)
    db.flush()
    db.commit()
    return resource


def get_fhir_resource(db: Session, patient_id: str, resource_id: str) -> FhirResource:
    """Read back one stored resource, with its source origin intact (AC-014)."""
    get_patient_or_404(db, patient_id)
    resource = db.get(FhirResource, resource_id)
    if resource is None or resource.patient_id != patient_id:
        raise fhir_resource_not_found()
    return resource


def list_fhir_resources(db: Session, patient_id: str) -> list[FhirResource]:
    get_patient_or_404(db, patient_id)
    return list(
        db.scalars(
            select(FhirResource)
            .where(FhirResource.patient_id == patient_id)
            .order_by(FhirResource.created_at)
        ).all()
    )


def list_patients(db: Session) -> list[Patient]:
    """Patients ingested through the pipeline (AC-015): every ingested patient carries the
    persona identifier it was uploaded under, so a patient seeded outside ingestion (a
    persona-select demo patient, or a stub scoring fixture) never appears here.
    """
    return list(db.scalars(select(Patient).where(Patient.persona_id.is_not(None))).all())


def delete_patient(db: Session, patient_id: str) -> None:
    """Remove a patient and every record associated with them (AC-017), so they no
    longer appear in the patient list, the worklist, or their own timeline.
    """
    patient = get_patient_or_404(db, patient_id)
    db.execute(delete(FhirResource).where(FhirResource.patient_id == patient.id))
    db.execute(delete(TimelineItem).where(TimelineItem.patient_id == patient.id))
    db.execute(delete(Score).where(Score.patient_id == patient.id))
    db.execute(delete(CriteriaResult).where(CriteriaResult.patient_id == patient.id))
    db.execute(delete(Decision).where(Decision.patient_id == patient.id))
    db.delete(patient)
    db.flush()
    db.commit()


# Reference-only FHIR R4 resource types a bundle may carry purely to supply the
# "display" name another resource's serviceProvider/performer/author reference already
# carries inline (AC-064): never stored as a canonical resource of their own (the
# approved, fixed set in SUPPORTED_RESOURCE_TYPES is unchanged), so a bundle that
# includes one is never rejected on their account either.
_REFERENCE_ONLY_RESOURCE_TYPES = ("Organization",)


def _parse_bundle_resources(bundle_text: str) -> list[tuple[str, dict]]:
    """The (resource_type, resource) pairs of a FHIR bundle, or raise invalid_ingest_format().

    Never stores a partial record: every resource type is checked against the supported
    FHIR R4 set before anything is written to the database (AC-013, TC-002), except a
    reference-only type (_REFERENCE_ONLY_RESOURCE_TYPES), which is skipped rather than
    stored or rejected.
    """
    try:
        bundle = json.loads(bundle_text)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise invalid_ingest_format() from None
    if not isinstance(bundle, dict) or bundle.get("resourceType") != "Bundle":
        raise invalid_ingest_format()
    resources: list[tuple[str, dict]] = []
    for entry in bundle.get("entry", []):
        if not isinstance(entry, dict):
            raise invalid_ingest_format()
        resource = entry.get("resource")
        resource_type = resource.get("resourceType") if isinstance(resource, dict) else None
        if resource_type in _REFERENCE_ONLY_RESOURCE_TYPES:
            continue
        if resource_type not in SUPPORTED_RESOURCE_TYPES:
            raise invalid_ingest_format()
        resources.append((resource_type, resource))
    return resources


# Required columns of a persona's claims CSV. A cohort's claims file shares the same
# columns; each row's persona is read from its claim_id, which is formatted as
# "{persona_id}-claim-{n}" (the same convention a single-persona claims file uses).
_CLAIM_COLUMNS = {"claim_id", "service_date", "code", "amount"}
_CLAIM_ID_PERSONA_SEPARATOR = "-claim-"

# Where a cohort bundle's Patient resource carries its persona identifier (the same
# identifier-system convention a single-persona bundle already tags its patient with,
# urn:persona) and its supplied label, carried as a FHIR extension: a metrics label
# ("positive"/"negative", AC-011) or a descriptive persona label shown in patient
# management (AC-015). Either way it is free text supplied with the bundle, not a fixed
# set this pipeline enforces.
_PERSONA_IDENTIFIER_SYSTEM = "urn:persona"
_COHORT_LABEL_URL_FRAGMENT = "cohort-label"


def _parse_claim_rows(claims_text: str, required_columns: set[str]) -> list[dict]:
    """The claim rows of a claims CSV, or raise invalid_claims_format().

    Checked against `required_columns` before anything is written to the database, so a
    malformed claims file never leaves a partial record (AC-012, NFR-015).
    """
    try:
        reader = csv.DictReader(io.StringIO(claims_text))
        rows = list(reader)
    except csv.Error:
        raise invalid_claims_format() from None
    fieldnames = set(reader.fieldnames or [])
    if not required_columns <= fieldnames:
        raise invalid_claims_format()
    for row in rows:
        if any(value is None for value in row.values()):
            raise invalid_claims_format()
    return rows


def _identifier_value(resource: dict, system: str) -> str | None:
    for identifier in resource.get("identifier") or []:
        if isinstance(identifier, dict) and identifier.get("system") == system:
            value = identifier.get("value")
            if isinstance(value, str) and value:
                return value
    return None


def _extension_value(resource: dict, url_fragment: str) -> str | None:
    for extension in resource.get("extension") or []:
        if not isinstance(extension, dict):
            continue
        if url_fragment in (extension.get("url") or ""):
            value = extension.get("valueCode")
            if isinstance(value, str) and value:
                return value
    return None


def _parse_cohort_bundle(bundle_text: str) -> list[dict]:
    """The per-patient entries of a labeled metrics cohort bundle, or raise
    invalid_ingest_format(). Every Patient resource must carry a persona identifier and,
    when present, a supplied label of "positive" or "negative" (AC-011); every other
    resource must reference one of those patients. Checked in full before anything is
    written, so a malformed cohort bundle never leaves a partial record (NFR-015).
    """
    resources = _parse_bundle_resources(bundle_text)
    patients: dict[str, dict] = {}
    order: list[str] = []
    for resource_type, resource in resources:
        if resource_type != "Patient":
            continue
        persona_id = _identifier_value(resource, _PERSONA_IDENTIFIER_SYSTEM)
        if not persona_id:
            raise invalid_ingest_format()
        label = _extension_value(resource, _COHORT_LABEL_URL_FRAGMENT)
        ref = f"Patient/{resource.get('id')}"
        patients[ref] = {"persona_id": persona_id, "label": label, "resources": []}
        order.append(ref)
    if not patients:
        raise invalid_ingest_format()
    for resource_type, resource in resources:
        if resource_type == "Patient":
            continue
        subject = resource.get("subject")
        ref = subject.get("reference") if isinstance(subject, dict) else None
        entry = patients.get(ref)
        if entry is None:
            raise invalid_ingest_format()
        entry["resources"].append((resource_type, resource))
    return [patients[ref] for ref in order]


def _parse_cohort_claim_rows(claims_text: str, persona_ids: set[str]) -> dict[str, list[dict]]:
    """Cohort claim rows grouped by persona_id, or raise invalid_claims_format() when a
    row's claim_id names a persona outside the bundle (checked before any write,
    NFR-015). Each row's persona is read from its claim_id prefix (persona_id-claim-n),
    the same convention a single-persona claims file uses for its own claim_id values.
    """
    rows = _parse_claim_rows(claims_text, _CLAIM_COLUMNS)
    grouped: dict[str, list[dict]] = {}
    for row in rows:
        claim_id = row.get("claim_id") or ""
        persona_id = claim_id.split(_CLAIM_ID_PERSONA_SEPARATOR)[0]
        if not persona_id or persona_id not in persona_ids:
            raise invalid_claims_format()
        grouped.setdefault(persona_id, []).append(row)
    return grouped


def ingest_persona(
    db: Session, persona_id: str | None, bundle_text: str, claims_text: str
) -> IngestJob:
    """Ingest a persona's FHIR bundle and claims file into the canonical data model
    (US-005), or, when `persona_id` is omitted, a labeled metrics cohort bundle carrying
    several patients of its own (AC-011). Processing runs synchronously, so the returned
    job is already completed. Every file is fully parsed and validated before any row is
    written, so an invalid bundle or claims file leaves no partial record (AC-012,
    NFR-015).
    """
    if persona_id:
        resources = _parse_bundle_resources(bundle_text)
        claim_rows = _parse_claim_rows(claims_text, _CLAIM_COLUMNS)

        patient = Patient(
            id=str(uuid4()),
            persona_id=persona_id,
            history_status="sufficient",
            created_at=datetime.now(UTC),
        )
        db.add(patient)
        db.flush()
        for resource_type, resource in resources:
            store_fhir_resource(db, patient.id, resource_type, SOURCE_RECORD, resource)
        for row in claim_rows:
            store_fhir_resource(db, patient.id, "Procedure", SOURCE_INSURANCE_CLAIM, row)
        job_persona_id = persona_id
    else:
        cohort_entries = _parse_cohort_bundle(bundle_text)
        claims_by_persona = _parse_cohort_claim_rows(
            claims_text, {entry["persona_id"] for entry in cohort_entries}
        )
        for entry in cohort_entries:
            patient = Patient(
                id=str(uuid4()),
                persona_id=entry["persona_id"],
                label=entry["label"],
                history_status="sufficient",
                created_at=datetime.now(UTC),
            )
            db.add(patient)
            db.flush()
            for resource_type, resource in entry["resources"]:
                store_fhir_resource(db, patient.id, resource_type, SOURCE_RECORD, resource)
            for row in claims_by_persona.get(entry["persona_id"], []):
                store_fhir_resource(db, patient.id, "Procedure", SOURCE_INSURANCE_CLAIM, row)
        job_persona_id = ",".join(entry["persona_id"] for entry in cohort_entries)[:100]

    job = IngestJob(
        id=str(uuid4()),
        persona_id=job_persona_id,
        status="completed",
        created_at=datetime.now(UTC),
    )
    db.add(job)
    db.flush()
    db.commit()
    return job


def run_demo_pipeline(
    db: Session, persona_id: str, bundle_text: str, claims_text: str
) -> PipelineJob:
    """Run the ingest-to-summary demo path for one supplied persona, end to end, in a
    single timed call (US-027): ingest its bundle and claims file, score the resulting
    patient, and produce their clinician case summary. Skips the network-bound signal
    extraction step (US-025) so the run never depends on an LLM credential being
    configured and stays inside the demo's 60-second budget (AC-065, NFR-001).

    Records a `PipelineJob` with the run's measured duration in milliseconds so the
    budget can be checked, not assumed.
    """
    started = time.monotonic()
    ingest_job = ingest_persona(db, persona_id, bundle_text, claims_text)
    patient = db.scalars(
        select(Patient)
        .where(Patient.persona_id == ingest_job.persona_id)
        .order_by(Patient.created_at.desc())
    ).first()
    if patient is None:
        raise invalid_ingest_format()
    trigger_score(db, patient.id, extract_signals_enabled=False)
    get_case_summary(db, patient.id)
    duration_ms = int((time.monotonic() - started) * 1000)
    job = PipelineJob(
        id=str(uuid4()),
        persona_id=persona_id,
        patient_id=patient.id,
        status="completed",
        duration_ms=duration_ms,
        created_at=datetime.now(UTC),
    )
    db.add(job)
    db.flush()
    db.commit()
    return job


def get_ingest_job(db: Session, job_id: str) -> IngestJob:
    job = db.get(IngestJob, job_id)
    if job is None:
        raise ingest_job_not_found()
    return job


def list_invite_personas(db: Session, token: str) -> list[Persona]:
    """The synthetic personas a valid invite link offers (AC-007), or raise
    invalid_invite_link() for a missing, empty or unknown token (AC-009). Each persona
    leads into its own patient's data only (AC-008, NFR-008); this never discloses
    which personas exist for an invalid token.
    """
    if not token or db.get(InviteLink, token) is None:
        raise invalid_invite_link()
    return list(db.scalars(select(Persona).where(Persona.invite_token == token)).all())


def _invite_token_owns_patient(db: Session, invite_token: str, patient_id: str) -> bool:
    """Whether `invite_token` names a persona that leads into `patient_id` (AC-030):
    a token is never enough on its own to share any patient's case, only the one its
    own persona is bound to (TC-141).
    """
    return (
        db.scalars(
            select(Persona.id).where(
                Persona.invite_token == invite_token, Persona.patient_id == patient_id
            )
        ).first()
        is not None
    )


def create_share_link(db: Session, patient_id: str, invite_token: str) -> ShareLink:
    """Issue a shareable link/QR token for a persona's case (US-012, AC-030).

    Refuses with invite_token_not_authorized_for_patient() unless `invite_token` names
    a persona bound to this patient (TC-141), and with visit_prep_not_ready() until the
    patient has completed intake, so the visit-prep sheet it is meant to share actually
    exists (TC-142).
    """
    patient = get_patient_or_404(db, patient_id)
    if not invite_token or not _invite_token_owns_patient(db, invite_token, patient.id):
        raise invite_token_not_authorized_for_patient()
    if _latest_intake(db, patient.id) is None:
        raise visit_prep_not_ready()
    link = ShareLink(
        token=uuid4().hex,
        patient_id=patient.id,
        invite_token=invite_token,
        created_at=datetime.now(UTC),
    )
    db.add(link)
    db.flush()
    db.commit()
    return link


def resolve_share_token(db: Session, token: str) -> ShareLink:
    """The ShareLink a share token names, or raise share_token_not_found() for a
    missing or unknown token (AC-031, TC-146).
    """
    link = db.get(ShareLink, token) if token else None
    if link is None:
        raise share_token_not_found()
    return link


# The fields a stored resource names its originating provider under (AC-064): tried in
# order, the same way _CLINICAL_DATE_FIELDS tries a resource's own date fields. Falls
# back to the resource's source tag (Record/Insurance claim/You told us) when a
# resource carries no provider of its own, so a connected fact always names something.
def _resource_provider(resource: FhirResource) -> str:
    data = resource.data if isinstance(resource.data, dict) else {}
    for field in ("serviceProvider", "custodian"):
        value = data.get(field)
        if isinstance(value, dict) and isinstance(value.get("display"), str) and value["display"]:
            return value["display"]
    # "performer" (Observation/DiagnosticReport) and "author" (DocumentReference) are
    # both FHIR R4 lists of references to who recorded the resource; either can carry
    # the provider's display name inline.
    for list_field in ("performer", "author"):
        entries = data.get(list_field)
        if not isinstance(entries, list):
            continue
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            display = entry.get("display")
            if isinstance(display, str) and display:
                return display
            actor = entry.get("actor")
            if (
                isinstance(actor, dict)
                and isinstance(actor.get("display"), str)
                and actor["display"]
            ):
                return actor["display"]
    return source_label(resource.source)


def _format_lead_time(span: timedelta) -> str:
    """The lead time gained by the copilot (AC-063): the real odyssey's own span,
    formatted the same way `_history_reachable` formats a reachable-history span, so a
    few years or a few months both read naturally.
    """
    days = max(span.days, 0)
    if days == 0:
        return "0 days"
    years = days / 365.25
    if years >= 1:
        whole_years = round(years)
        return f"{whole_years} year" + ("" if whole_years == 1 else "s")
    months = max(1, round(days / 30))
    return f"{months} month" + ("" if months == 1 else "s")


def get_odyssey_replay(db: Session, patient_id: str) -> dict:
    """The side-by-side 'what happened' versus 'with the copilot' replay for a patient
    (AC-063), built from their stored FhirResource and Score (score_result) rows.

    'What happened' lays out the patient's own resources on the real dates they
    occurred, however far apart that spread them (AC-063): the actual diagnostic
    odyssey. 'With the copilot' lays out the same facts as the copilot would have, all
    connected the day they were scored, so the two stories sit side by side over the
    same facts. `lead_time` is the real odyssey's own span: the time the copilot's
    same-day read would have saved (a positive amount whenever the patient's record
    spans more than one day). `connected_facts` are the patient's evidence-for items
    (US-015), each resolved back to the provider that recorded it (AC-064): on their
    own, scattered across separate providers' records, nobody had read them together
    before the copilot did.
    """
    get_patient_or_404(db, patient_id)
    resources = list_fhir_resources(db, patient_id)
    resources_by_id = {resource.id: resource for resource in resources}
    dated_resources = sorted(
        (
            (_resource_clinical_date(resource) or resource.created_at, resource)
            for resource in resources
        ),
        key=lambda pair: pair[0],
    )
    score = db.get(Score, patient_id)
    copilot_date = (
        score.created_at
        if score is not None
        else (dated_resources[0][0] if dated_resources else None)
    )

    what_happened = [
        {
            "date": _ensure_utc(date),
            "description": _fhir_resource_summary(resource),
            "source": _resource_provider(resource),
        }
        for date, resource in dated_resources
    ]
    with_copilot = [
        {
            "date": _ensure_utc(copilot_date) if copilot_date is not None else None,
            "description": _fhir_resource_summary(resource),
            "source": _resource_provider(resource),
        }
        for _, resource in dated_resources
    ]

    if len(dated_resources) >= 2:
        span = dated_resources[-1][0] - dated_resources[0][0]
    else:
        span = timedelta(0)
    lead_time = _format_lead_time(span)

    connected_facts = []
    if score is not None:
        for item in score.evidence_for:
            source_id = item.get("source_id") if isinstance(item, dict) else None
            resource = resources_by_id.get(source_id) if source_id else None
            connected_facts.append(
                {
                    "description": item.get("description", "") if isinstance(item, dict) else "",
                    "provider": _resource_provider(resource) if resource is not None else "Unknown",
                    "source_id": source_id,
                }
            )

    return {
        "what_happened": what_happened,
        "with_copilot": with_copilot,
        "lead_time": lead_time,
        "connected_facts": connected_facts,
    }


# The labeled metrics cohort has no separate cohort table of its own: it is simply
# every patient ingested with a supplied label (AC-011), so this names the view over
# that set rather than a row anywhere.
LABELED_METRICS_COHORT_ID = "labeled-metrics-cohort"


def _patient_lead_time_days(db: Session, patient: Patient, score: Score) -> float | None:
    """How many days the score's supporting evidence predates this patient's latest
    reachable clinical record (AC-066): a proxy, over synthetic data, for how far ahead
    of a historical diagnosis date the flag would have landed. None when there is no
    reachable record to measure from, or none of the flag's evidence traces to one.
    """
    resources = list(db.scalars(select(FhirResource).where(FhirResource.patient_id == patient.id)))
    if not resources:
        return None
    resource_dates = {
        resource.id: _ensure_utc(_resource_clinical_date(resource) or resource.created_at)
        for resource in resources
    }
    latest_date = max(resource_dates.values())
    evidence_dates = [
        resource_dates[item["source_id"]]
        for item in score.evidence_for
        if item.get("source_id") in resource_dates
    ]
    if not evidence_dates:
        return None
    return (latest_date - min(evidence_dates)).total_seconds() / 86400


def get_cohort_metrics(db: Session) -> dict:
    """Lead-time and flag-traceability metrics computed over the scored labeled
    metrics cohort (AC-066): how far ahead of a historical diagnosis date a correctly
    flagged true-positive case is caught, and how many raised flags trace back to a
    specific source record (AC-038, NFR-012).
    """
    cohort_patients = list(db.scalars(select(Patient).where(Patient.label.isnot(None))).all())
    scores_by_patient = {
        score.patient_id: score
        for score in db.scalars(
            select(Score).where(Score.patient_id.in_([patient.id for patient in cohort_patients]))
        ).all()
    }

    lead_times: list[float] = []
    flagged_count = 0
    traceable_flag_count = 0
    for patient in cohort_patients:
        score = scores_by_patient.get(patient.id)
        if score is None:
            continue
        for item in score.evidence_for + score.evidence_against:
            flagged_count += 1
            if item.get("source_id"):
                traceable_flag_count += 1
        if patient.label == "positive" and score.tier in ("High", "Moderate"):
            lead_time = _patient_lead_time_days(db, patient, score)
            if lead_time is not None:
                lead_times.append(lead_time)

    lead_times.sort()
    average_lead_time = sum(lead_times) / len(lead_times) if lead_times else 0.0
    if lead_times:
        mid = len(lead_times) // 2
        median_lead_time = (
            lead_times[mid] if len(lead_times) % 2 else (lead_times[mid - 1] + lead_times[mid]) / 2
        )
    else:
        median_lead_time = 0.0

    return {
        "cohort_id": LABELED_METRICS_COHORT_ID,
        "lead_time": {
            "cohort_size": len(cohort_patients),
            "average_lead_time_days": average_lead_time,
            "median_lead_time_days": median_lead_time,
        },
        "flag_traceability": {
            "flagged_count": flagged_count,
            "traceable_flag_count": traceable_flag_count,
            "traceable_flag_rate": (traceable_flag_count / flagged_count if flagged_count else 0.0),
        },
    }
