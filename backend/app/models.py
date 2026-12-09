"""SQLAlchemy models: one class per entity in the approved data model."""

import datetime as dt

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False)


class UserSession(Base):
    """One row per issued login token, so a logout can revoke it server-side (AC-068)."""

    __tablename__ = "user_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    jti: Mapped[str] = mapped_column(String(36), nullable=False, unique=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    revoked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, nullable=False)
    expires_at: Mapped[dt.datetime] = mapped_column(DateTime, nullable=False)


class Patient(Base):
    """A patient (persona) whose records have been ingested."""

    __tablename__ = "patients"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    # "sufficient" once enough clinical history is on file to score the patient;
    # "insufficient" keeps them out of the risk-sorted worklist groups (AC-067, TC-022).
    history_status: Mapped[str] = mapped_column(String(20), nullable=False, default="sufficient")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, nullable=False)


class TimelineItem(Base):
    """One entry of a patient's merged, date-ordered timeline."""

    __tablename__ = "timeline_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    patient_id: Mapped[str] = mapped_column(String(36), ForeignKey("patients.id"), nullable=False)
    occurred_at: Mapped[dt.datetime] = mapped_column(DateTime, nullable=False)
    # "patient-reported" for an intake answer, "clinical-record" for anything ingested.
    source: Mapped[str] = mapped_column(String(30), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    question: Mapped[str | None] = mapped_column(Text, nullable=True)
    answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Drives scoring (app/services.py): a red flag on the timeline raises the tier.
    is_red_flag: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class Score(Base):
    """The latest score for a patient; re-scoring replaces this row rather than add one."""

    __tablename__ = "scores"

    patient_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("patients.id"), primary_key=True, nullable=False
    )
    tier: Mapped[str] = mapped_column(String(20), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    top_evidence: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    suggested_workup: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, nullable=False)


class Decision(Base):
    """The latest clinician decision for a patient; a new submission replaces this row."""

    __tablename__ = "decisions"

    patient_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("patients.id"), primary_key=True, nullable=False
    )
    decision: Mapped[str] = mapped_column(String(30), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, nullable=False)
