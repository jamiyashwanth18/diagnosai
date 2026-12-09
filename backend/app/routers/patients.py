"""Patient-scoped clinician endpoints: intake, timeline, scoring, case summary, decision.

Built on `protected_router` (app/routers/__init__.py), so every route here requires a
signed-in clinician (AC-068, NFR-007). The logic lives in app/services.py; these routes
only translate HTTP in and out of it (AC-067).
"""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.routers import protected_router
from app.schemas import (
    CaseSummaryResponse,
    DecisionRequest,
    DecisionResponse,
    EvidenceItemOut,
    IntakeAnswerRequest,
    IntakeAnswerResponse,
    ScoreTriggerResponse,
    TimelineItemOut,
    TimelineResponse,
    WorkupItemOut,
)
from app.services import (
    get_case_summary,
    get_decision,
    get_timeline,
    record_decision,
    record_intake_answer,
    trigger_score,
)

router = protected_router(prefix="/patients", tags=["Patients"])


@router.post("/{patient_id}/score")
def score_patient(patient_id: str, db: Annotated[Session, Depends(get_db)]) -> ScoreTriggerResponse:
    score = trigger_score(db, patient_id)
    return ScoreTriggerResponse(tier=score.tier)


@router.get("/{patient_id}/case-summary")
def case_summary(patient_id: str, db: Annotated[Session, Depends(get_db)]) -> CaseSummaryResponse:
    score = get_case_summary(db, patient_id)
    return CaseSummaryResponse(
        tier=score.tier,
        reason=score.reason,
        top_evidence=[EvidenceItemOut(**item) for item in score.top_evidence],
        suggested_workup=[WorkupItemOut(**item) for item in score.suggested_workup],
    )


@router.post("/{patient_id}/intake")
def submit_intake_answer(
    patient_id: str, body: IntakeAnswerRequest, db: Annotated[Session, Depends(get_db)]
) -> IntakeAnswerResponse:
    record_intake_answer(db, patient_id, body.question, body.answer)
    return IntakeAnswerResponse()


@router.get("/{patient_id}/timeline")
def timeline(patient_id: str, db: Annotated[Session, Depends(get_db)]) -> TimelineResponse:
    items = get_timeline(db, patient_id)
    return TimelineResponse(
        timeline=[
            TimelineItemOut(
                date=item.occurred_at,
                source=item.source,
                summary=item.summary,
                question=item.question,
                answer=item.answer,
            )
            for item in items
        ]
    )


@router.post("/{patient_id}/decision")
def submit_decision(
    patient_id: str, body: DecisionRequest, db: Annotated[Session, Depends(get_db)]
) -> DecisionResponse:
    row = record_decision(db, patient_id, body.decision, body.reason)
    return DecisionResponse(decision=row.decision, reason=row.reason, created_at=row.created_at)


@router.get("/{patient_id}/decision")
def read_decision(patient_id: str, db: Annotated[Session, Depends(get_db)]) -> DecisionResponse:
    row = get_decision(db, patient_id)
    if row is None:
        return DecisionResponse()
    return DecisionResponse(decision=row.decision, reason=row.reason, created_at=row.created_at)
