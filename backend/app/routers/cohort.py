"""Cohort metrics: lead-time and flag-traceability metrics over the scored labeled
metrics cohort (US-028, AC-066).

Built on `protected_router`, so it requires a signed-in clinician.
"""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.routers import protected_router
from app.schemas import CohortMetricsResponse
from app.services import get_cohort_metrics

router = protected_router(prefix="/cohort", tags=["Cohort"])


@router.get("/metrics")
def cohort_metrics(db: Annotated[Session, Depends(get_db)]) -> CohortMetricsResponse:
    return CohortMetricsResponse(**get_cohort_metrics(db))
