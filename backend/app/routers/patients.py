"""Patient-scoped clinician endpoints: intake, timeline, scoring, case summary, decision.

Built on `protected_router` (app/routers/__init__.py), so every route here requires a
signed-in clinician (AC-068, NFR-007). The logic lives in app/services.py; these routes
only translate HTTP in and out of it (AC-067).
"""

from datetime import datetime
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.api_model import ApiModel
from app.database import get_db
from app.routers import protected_router
from app.schemas import (
    CaseSummaryResponse,
    ConflictingLabelOut,
    ConnectedFactOut,
    CriteriaResultOut,
    DecisionRequest,
    DecisionResponse,
    EvidenceItemOut,
    FhirResourceOut,
    IntakeSubmitRequest,
    IntakeSubmitResponse,
    OdysseyReplayResponse,
    OdysseyStepOut,
    ScoreTriggerResponse,
    StubResponse,
    TimelineGapOut,
    WorkupItemOut,
    WorkupOutcomeRequest,
)
from app.services import (
    compute_timeline_gaps,
    delete_patient,
    get_case_summary,
    get_criteria_results,
    get_decision,
    get_fhir_resource,
    get_odyssey_replay,
    get_timeline,
    get_visit_prep,
    list_patients,
    record_decision,
    record_intake_submission,
    record_workup_outcome,
    source_label,
    trigger_score,
)

router = protected_router(prefix="/patients", tags=["Patients"])


# Extends the approved TimelineItemOut/TimelineResponse (app/schemas.py) with the
# resource_type/resource_id a canonical FHIR resource carries on the timeline (AC-013,
# AC-067); both new fields are optional, so a session-based timeline item that has
# neither still serializes exactly as the approved schema describes.
class TimelineItemOut(ApiModel):
    date: datetime
    source: str
    summary: str
    question: str | None = None
    answer: str | None = None
    resource_type: str | None = None
    resource_id: str | None = None


class TimelineResponse(ApiModel):
    timeline: list[TimelineItemOut]
    # The visibly indicated gaps or missing stretches in reachable history (AC-020);
    # empty for a patient whose timeline has no such gap.
    gaps: list[TimelineGapOut] = []


class PatientOut(ApiModel):
    id: str
    persona_id: str | None = None
    # The supplied label ("positive"/"negative") for a labeled metrics cohort patient
    # (AC-011); null for a patient ingested outside the cohort.
    label: str | None = None


class PatientsResponse(ApiModel):
    patients: list[PatientOut]


# The visit-prep sheet: plain-language only, never the scoring engine's own tier,
# score or named likely disease (AC-027, NFR-009).
class VisitPrepTimelineItemOut(ApiModel):
    date: datetime
    description: str


class VisitPrepResponse(ApiModel):
    timeline: list[VisitPrepTimelineItemOut]
    patterns: list[str]
    questions: list[str]
    # The reassuring, plain-language update shown once a negative workup outcome has
    # lowered the patient's tier internally; never a risk score, tier or disease name
    # (AC-027, AC-032). Optional because not every patient has had a workup outcome.
    post_workup_update: str | None = None


class WorkupOutcomeResponse(ApiModel):
    tier_lowered: bool = True


@router.get("")
def list_patients_endpoint(db: Annotated[Session, Depends(get_db)]) -> PatientsResponse:
    patients = list_patients(db)
    return PatientsResponse(
        patients=[
            PatientOut(id=patient.id, persona_id=patient.persona_id, label=patient.label)
            for patient in patients
        ]
    )


@router.post(
    "/{patient_id}/score",
    responses={404: {"description": "No patient was found with that id."}},
)
def score_patient(patient_id: str, db: Annotated[Session, Depends(get_db)]) -> ScoreTriggerResponse:
    score = trigger_score(db, patient_id)
    criteria = get_criteria_results(db, patient_id)
    return ScoreTriggerResponse(
        tier=score.tier,
        criteria=[
            CriteriaResultOut(criterion=row.criterion, met=row.met, source_id=row.source_id)
            for row in criteria
        ],
        evidence_for=[EvidenceItemOut(**item) for item in score.evidence_for],
        evidence_against=[EvidenceItemOut(**item) for item in score.evidence_against],
        conflicting_labels=[ConflictingLabelOut(**item) for item in score.conflicting_labels],
    )


@router.get(
    "/{patient_id}/case-summary",
    responses={404: {"description": "No patient was found with that id."}},
)
def case_summary(patient_id: str, db: Annotated[Session, Depends(get_db)]) -> CaseSummaryResponse:
    score = get_case_summary(db, patient_id)
    if score is None:
        return CaseSummaryResponse()
    criteria = get_criteria_results(db, patient_id)
    return CaseSummaryResponse(
        tier=score.tier,
        reason=score.reason,
        criteria=[
            CriteriaResultOut(criterion=row.criterion, met=row.met, source_id=row.source_id)
            for row in criteria
        ],
        top_evidence=[EvidenceItemOut(**item) for item in score.top_evidence],
        evidence_for=[EvidenceItemOut(**item) for item in score.evidence_for],
        evidence_against=[EvidenceItemOut(**item) for item in score.evidence_against],
        conflicting_labels=[ConflictingLabelOut(**item) for item in score.conflicting_labels],
        suggested_workup=[WorkupItemOut(**item) for item in score.suggested_workup],
    )


@router.post(
    "/{patient_id}/intake",
    responses={404: {"description": "No patient was found with that id."}},
)
def submit_intake_answer(
    patient_id: str, body: IntakeSubmitRequest, db: Annotated[Session, Depends(get_db)]
) -> IntakeSubmitResponse:
    record_intake_submission(
        db,
        patient_id,
        stiffness=body.stiffness,
        night_pain=body.night_pain,
        nsaid_response=body.nsaid_response,
        family_history=body.family_history,
        body_map=body.body_map,
    )
    return IntakeSubmitResponse()


@router.get("/{patient_id}/timeline", response_model_exclude_none=True)
def timeline(patient_id: str, db: Annotated[Session, Depends(get_db)]) -> TimelineResponse:
    items = get_timeline(db, patient_id)
    return TimelineResponse(
        timeline=[
            TimelineItemOut(
                date=entry["date"],
                source=entry["source"],
                summary=entry["summary"],
                question=entry["question"],
                answer=entry["answer"],
                resource_type=entry["resource_type"],
                resource_id=entry["resource_id"],
            )
            for entry in items
        ],
        gaps=[TimelineGapOut(**gap) for gap in compute_timeline_gaps(items)],
    )


@router.get(
    "/{patient_id}/visit-prep",
    responses={404: {"description": "No patient was found with that id."}},
)
def visit_prep(patient_id: str, db: Annotated[Session, Depends(get_db)]) -> VisitPrepResponse:
    content = get_visit_prep(db, patient_id)
    return VisitPrepResponse(
        timeline=[VisitPrepTimelineItemOut(**item) for item in content["timeline"]],
        patterns=content["patterns"],
        questions=content["questions"],
        post_workup_update=content["post_workup_update"],
    )


@router.post(
    "/{patient_id}/workup-outcome",
    responses={
        404: {"description": "No patient was found with that id."},
        409: {"description": "This patient is not currently flagged."},
    },
)
def submit_workup_outcome(
    patient_id: str,
    body: WorkupOutcomeRequest,
    db: Annotated[Session, Depends(get_db)],
) -> WorkupOutcomeResponse:
    record_workup_outcome(db, patient_id, body.model_dump())
    return WorkupOutcomeResponse()


@router.get(
    "/{patient_id}/resources/{resource_id}",
    responses={404: {"description": "No patient or FHIR resource was found with that id."}},
)
def get_resource(
    patient_id: str, resource_id: str, db: Annotated[Session, Depends(get_db)]
) -> FhirResourceOut:
    resource = get_fhir_resource(db, patient_id, resource_id)
    return FhirResourceOut(
        id=resource.id,
        patient_id=resource.patient_id,
        resource_type=resource.resource_type,
        source=source_label(resource.source),
        data=resource.data,
        created_at=resource.created_at,
    )


@router.delete(
    "/{patient_id}",
    responses={404: {"description": "No patient was found with that id."}},
)
def delete_patient_endpoint(
    patient_id: str, db: Annotated[Session, Depends(get_db)]
) -> StubResponse:
    delete_patient(db, patient_id)
    return StubResponse(
        endpoint="DELETE /patients/{patient_id}",
        status="deleted",
        detail="The patient and their associated records were removed.",
    )


@router.post(
    "/{patient_id}/decision",
    responses={
        400: {"description": "A reason is required to record this decision."},
        404: {"description": "No patient was found with that id."},
    },
)
def submit_decision(
    patient_id: str, body: DecisionRequest, db: Annotated[Session, Depends(get_db)]
) -> DecisionResponse:
    row = record_decision(db, patient_id, body.decision, body.reason)
    return DecisionResponse(decision=row.decision, reason=row.reason, created_at=row.created_at)


@router.get(
    "/{patient_id}/decision",
    responses={404: {"description": "No patient was found with that id."}},
)
def read_decision(patient_id: str, db: Annotated[Session, Depends(get_db)]) -> DecisionResponse:
    row = get_decision(db, patient_id)
    if row is None:
        return DecisionResponse()
    return DecisionResponse(decision=row.decision, reason=row.reason, created_at=row.created_at)


@router.get(
    "/{patient_id}/odyssey-replay",
    responses={404: {"description": "No patient was found with that id."}},
)
def odyssey_replay(
    patient_id: str, db: Annotated[Session, Depends(get_db)]
) -> OdysseyReplayResponse:
    replay = get_odyssey_replay(db, patient_id)
    return OdysseyReplayResponse(
        what_happened=[OdysseyStepOut(**step) for step in replay["what_happened"]],
        with_copilot=[OdysseyStepOut(**step) for step in replay["with_copilot"]],
        lead_time=replay["lead_time"],
        connected_facts=[ConnectedFactOut(**fact) for fact in replay["connected_facts"]],
    )
