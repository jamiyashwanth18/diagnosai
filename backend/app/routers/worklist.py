"""Worklist: the risk-sorted, paginated view every clinician dashboard reads from.

Built on `protected_router`, so it requires a signed-in clinician (AC-068).
"""

from typing import Annotated

from fastapi import Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.routers import protected_router
from app.schemas import WorklistResponse, WorklistRow
from app.services import get_worklist

router = protected_router(prefix="/worklist", tags=["Worklist"])


@router.get("")
def worklist(
    db: Annotated[Session, Depends(get_db)],
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
) -> WorklistResponse:
    rows, insufficient_rows, total = get_worklist(db, page, page_size)
    return WorklistResponse(
        rows=[WorklistRow(**row) for row in rows],
        insufficient_history=[WorklistRow(**row) for row in insufficient_rows],
        page=page,
        page_size=page_size,
        total=total,
    )
