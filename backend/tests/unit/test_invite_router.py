"""Unit tests for the invite link / persona listing logic (app/services.py)."""

from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import Base
from app.models import InviteLink, Patient, Persona
from app.services import list_invite_personas


@pytest.fixture
def db() -> Iterator[Session]:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    with Session(engine, autoflush=False, expire_on_commit=False) as session:
        yield session
    engine.dispose()


def _seed_invite_with_personas(db: Session) -> None:
    db.add(InviteLink(token="INVITE-VALID-001", created_at=datetime.now(UTC)))
    db.add(Patient(id="PAT-1001", history_status="sufficient", created_at=datetime.now(UTC)))
    db.add(Patient(id="PAT-1002", history_status="sufficient", created_at=datetime.now(UTC)))
    db.add(
        Persona(
            id="PERSONA-001",
            invite_token="INVITE-VALID-001",
            label="Ana Martins",
            patient_id="PAT-1001",
        )
    )
    db.add(
        Persona(
            id="PERSONA-002",
            invite_token="INVITE-VALID-001",
            label="Brian Chen",
            patient_id="PAT-1002",
        )
    )
    db.flush()


def test_ac007_valid_invite_token_lists_its_personas(db: Session) -> None:
    _seed_invite_with_personas(db)

    personas = list_invite_personas(db, "INVITE-VALID-001")

    labels = {persona.label for persona in personas}
    assert labels == {"Ana Martins", "Brian Chen"}


def test_ac009_unknown_invite_token_is_rejected(db: Session) -> None:
    _seed_invite_with_personas(db)

    with pytest.raises(HTTPException) as exc_info:
        list_invite_personas(db, "INVITE-EXPIRED-999")

    assert exc_info.value.status_code == 404


def test_ac009_empty_invite_token_is_rejected(db: Session) -> None:
    _seed_invite_with_personas(db)

    with pytest.raises(HTTPException) as exc_info:
        list_invite_personas(db, "")

    assert exc_info.value.status_code == 404
