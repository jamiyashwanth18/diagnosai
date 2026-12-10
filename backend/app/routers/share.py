"""Share a persona's case via link or QR code (US-012).

POST /patients/{id}/share is called by the patient's own invite-token session, not a
signed-in clinician (AC-030), so it sits on a plain `APIRouter`. GET /shared/{token}
is reached by a signed-in clinician (AC-031), so it is built on `protected_router`.
The logic lives in app/services.py; these routes only translate HTTP in and out of it.
"""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.routers import protected_router
from app.schemas import (
    CriteriaResultOut,
    EvidenceItemOut,
    SharedCaseResponse,
    ShareRequest,
    ShareResponse,
    WorkupItemOut,
)
from app.services import (
    create_share_link,
    get_case_summary,
    get_criteria_results,
    resolve_share_token,
)

router = APIRouter(prefix="/patients", tags=["Share"])
shared_router = protected_router(prefix="/shared", tags=["Share"])


@router.post(
    "/{patient_id}/share",
    responses={
        403: {"description": "That invite token is not authorized to share this patient's case."},
        404: {"description": "No patient was found with that id."},
        409: {"description": "The visit-prep sheet is not ready yet."},
    },
)
def create_share(
    patient_id: str, body: ShareRequest, db: Annotated[Session, Depends(get_db)]
) -> ShareResponse:
    link = create_share_link(db, patient_id, body.invite_token)
    share_url = f"/shared/{link.token}"
    return ShareResponse(share_url=share_url, qr_payload=share_url)


@shared_router.get(
    "/{token}",
    responses={404: {"description": "No share link was found with that token."}},
)
def resolve_shared_case(token: str, db: Annotated[Session, Depends(get_db)]) -> SharedCaseResponse:
    link = resolve_share_token(db, token)
    score = get_case_summary(db, link.patient_id)
    if score is None:
        return SharedCaseResponse(persona_id=link.patient_id)
    criteria = get_criteria_results(db, link.patient_id)
    return SharedCaseResponse(
        persona_id=link.patient_id,
        tier=score.tier,
        reason=score.reason,
        criteria=[CriteriaResultOut(criterion=row.criterion, met=row.met) for row in criteria],
        top_evidence=[EvidenceItemOut(**item) for item in score.top_evidence],
        suggested_workup=[WorkupItemOut(**item) for item in score.suggested_workup],
    )
