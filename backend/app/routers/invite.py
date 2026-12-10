"""Invite link: validates a patient's invite token and lists its synthetic personas.

Unauthenticated: a patient opens this link instead of signing in (US-003). The
validation and lookup logic lives in app/services.py; this route only translates HTTP
in and out of it.
"""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import InvitePersonasResponse, PersonaOut
from app.services import list_invite_personas as list_invite_personas_service

router = APIRouter(prefix="/invite", tags=["Invite"])


@router.get(
    "/{token}/personas",
    responses={404: {"description": "The invite link is not valid."}},
)
def list_invite_personas(
    token: str, db: Annotated[Session, Depends(get_db)]
) -> InvitePersonasResponse:
    personas = list_invite_personas_service(db, token)
    return InvitePersonasResponse(
        personas=[
            PersonaOut(persona_id=persona.id, label=persona.label, patient_id=persona.patient_id)
            for persona in personas
        ]
    )
