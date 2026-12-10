"""Persona ingestion: upload a FHIR bundle and a claims file, poll until it completes.

Built on `protected_router` (app/routers/__init__.py), so a signed-in clinician is
required (AC-068). The parsing and storage rules live in app/services.py (US-005,
AC-013); this module only translates HTTP in and out of it.
"""

from typing import Annotated

from fastapi import Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.api_model import ApiModel
from app.database import get_db
from app.routers import protected_router
from app.services import get_ingest_job, ingest_persona

router = protected_router(prefix="/ingest", tags=["Ingestion"])


class IngestResponse(ApiModel):
    job_id: str


class IngestJobStatusResponse(ApiModel):
    status: str
    # The pipeline's current step (e.g. "parsing", "storing", "completed"), for progress
    # display while polling (AC-010); optional because not every job tracks one.
    step: str | None = None


@router.post(
    "",
    status_code=202,
    responses={400: {"description": "Invalid FHIR R4 bundle or claims file format."}},
)
async def ingest(
    db: Annotated[Session, Depends(get_db)],
    bundle: Annotated[UploadFile, File()],
    claims: Annotated[UploadFile, File()],
    # Omitted for a labeled metrics cohort file, which carries several personas of its
    # own (AC-011); required in practice for a single-persona bundle (AC-010).
    persona: Annotated[str | None, Form()] = None,
) -> IngestResponse:
    bundle_text = (await bundle.read()).decode("utf-8", errors="replace")
    claims_text = (await claims.read()).decode("utf-8", errors="replace")
    job = ingest_persona(db, persona, bundle_text, claims_text)
    return IngestResponse(job_id=job.id)


@router.get(
    "/{job_id}",
    responses={404: {"description": "No ingest job was found with that id."}},
)
def ingest_status(job_id: str, db: Annotated[Session, Depends(get_db)]) -> IngestJobStatusResponse:
    job = get_ingest_job(db, job_id)
    return IngestJobStatusResponse(status=job.status, step=getattr(job, "step", None))
