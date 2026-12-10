"""SQLAlchemy models: one class per entity in the approved data model."""

import datetime as dt

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False)
    # False once an administrator deactivates the account: an existing session for it is
    # then rejected on its next use, however long is left on the session itself (AC-006).
    # Column name stays "active" (set by the already-applied 0004 migration); the
    # attribute is "is_active" to match how the rest of the codebase and its tests read it.
    is_active: Mapped[bool] = mapped_column("active", Boolean, nullable=False, default=True)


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
    # The persona identifier an ingested bundle was uploaded under (AC-013); null for a
    # patient seeded outside the ingestion pipeline.
    persona_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # The supplied label for an ingested patient: "positive"/"negative" for a labeled
    # metrics cohort patient (AC-011), or a descriptive persona label shown in patient
    # management (AC-015); null for a patient ingested outside the cohort or with none
    # supplied.
    label: Mapped[str | None] = mapped_column(String(255), nullable=True)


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
    # Evidence for and evidence against the axSpA flag (US-015, AC-036), each item
    # linked to its specific source record (AC-038, NFR-012).
    evidence_for: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    evidence_against: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    # Conflicting labels found on the patient's record (e.g. fibromyalgia, anxiety)
    # that may look like axSpA, each named with why it may not fully explain the
    # findings and linked to its source record (US-015, AC-037, AC-038).
    conflicting_labels: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, nullable=False)
    # Set once a clinician has recorded a negative workup outcome for this patient
    # (US-018, AC-043): the tier above has already been lowered accordingly, and the
    # visit-prep sheet shows a non-alarming post-workup update (AC-027, AC-032).
    lowered_by_workup: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class CriteriaResult(Base):
    """One ASAS/SPARTAN criterion the rules-plus-model engine evaluated for a patient's
    latest score, met or missing (US-014, AC-035). Replaced in full each time the
    patient is (re)scored, the same way `Score` holds only the latest score.
    """

    __tablename__ = "criteria_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    patient_id: Mapped[str] = mapped_column(String(36), ForeignKey("patients.id"), nullable=False)
    criterion: Mapped[str] = mapped_column(String(255), nullable=False)
    met: Mapped[bool] = mapped_column(Boolean, nullable=False)
    # The specific source record this criterion's result came from, for 100% of flags
    # (US-015, AC-038, NFR-012); null when the criterion is not met and so has no
    # evidencing record.
    source_id: Mapped[str | None] = mapped_column(String(36), nullable=True)


class FhirResource(Base):
    """A single canonical FHIR R4 resource held for a patient (US-005, NFR-014).

    `resource_type` is always one of the FHIR R4 resource types this platform ingests
    (AC-013). `source` records where the resource came from so a read-back can tag it
    as Record, Insurance claim or You told us (AC-014); see `source_label` in
    app/services.py for the display tag.
    """

    __tablename__ = "fhir_resources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    patient_id: Mapped[str] = mapped_column(String(36), ForeignKey("patients.id"), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(40), nullable=False)
    # "record" (clinical bundle), "insurance_claim" or "patient_reported" (intake answer).
    source: Mapped[str] = mapped_column(String(30), nullable=False)
    data: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, nullable=False)


class IngestJob(Base):
    """One row per /ingest call, so a later GET /ingest/{job_id} can report its status.

    Processing runs synchronously inside the request, so a job is always written as
    already "completed"; the row exists so a job id names something real to poll.
    """

    __tablename__ = "ingest_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    persona_id: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="completed")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, nullable=False)


class WorkupOutcome(Base):
    """A negative workup outcome (HLA-B27, CRP, MRI) a clinician recorded for a
    previously flagged patient (US-018, AC-043); the tier was lowered when this was
    recorded, and the visit-prep sheet shows a non-alarming post-workup update.
    """

    __tablename__ = "workup_outcomes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    patient_id: Mapped[str] = mapped_column(String(36), ForeignKey("patients.id"), nullable=False)
    hla_b27: Mapped[str] = mapped_column(String(50), nullable=False)
    crp: Mapped[str] = mapped_column(String(50), nullable=False)
    mri: Mapped[str] = mapped_column(String(50), nullable=False)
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


class ExtractedSignal(Base):
    """One axSpA-relevant signal the LLM extraction service pulled from a report or
    note's free text (US-025), linked back to the FhirResource it came from so the
    case summary can show it tied to its source (AC-060).
    """

    __tablename__ = "extracted_signals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    patient_id: Mapped[str] = mapped_column(String(36), ForeignKey("patients.id"), nullable=False)
    fhir_resource_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("fhir_resources.id"), nullable=False
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, nullable=False)


class InviteLink(Base):
    """A patient's invite link (US-003): its token names the personas it offers."""

    __tablename__ = "invite_links"

    token: Mapped[str] = mapped_column(String(100), primary_key=True, nullable=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, nullable=False)


class IntakeResponse(Base):
    """One patient's completed one-question-per-screen symptom intake (US-009, AC-026).

    Every submission carries all five required topics; `record_intake_submission`
    (app/services.py) also mirrors this into a FhirResource so it reads back tagged
    "You told us" and appears on the timeline alongside everything else.
    """

    __tablename__ = "intake_responses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    patient_id: Mapped[str] = mapped_column(String(36), ForeignKey("patients.id"), nullable=False)
    stiffness: Mapped[str] = mapped_column(Text, nullable=False)
    night_pain: Mapped[str] = mapped_column(Text, nullable=False)
    nsaid_response: Mapped[str] = mapped_column(Text, nullable=False)
    family_history: Mapped[str] = mapped_column(Text, nullable=False)
    body_map: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, nullable=False)


class ShareLink(Base):
    """A shareable link/QR token for a persona's case (US-012, AC-030).

    Issued only once the persona's own invite token has been shown to own that
    persona (AC-030, TC-141) and its visit-prep sheet is ready (AC-030, TC-142);
    resolving the token reaches the persona's case summary for an authenticated
    clinician (AC-031).
    """

    __tablename__ = "share_links"

    token: Mapped[str] = mapped_column(String(100), primary_key=True, nullable=False)
    patient_id: Mapped[str] = mapped_column(String(36), ForeignKey("patients.id"), nullable=False)
    invite_token: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, nullable=False)


class PipelineJob(Base):
    """One row per ingest-to-summary demo run for a single persona (US-027, AC-065):
    records how long the full path (ingest, score, case summary) took end to end, in
    milliseconds, so the under-60-seconds demo requirement (NFR-001) can be checked
    rather than assumed. Distinct from `IngestJob`, which tracks only the ingest step.
    """

    __tablename__ = "pipeline_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    persona_id: Mapped[str] = mapped_column(String(100), nullable=False)
    patient_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("patients.id"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="completed")
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, nullable=False)


class Persona(Base):
    """A synthetic persona an invite link offers for selection (AC-007, AC-008).

    Selecting a persona leads into `patient_id`'s own patient experience, and only its
    data (NFR-008); nothing here is shared across personas.
    """

    __tablename__ = "personas"

    id: Mapped[str] = mapped_column(String(100), primary_key=True, nullable=False)
    invite_token: Mapped[str] = mapped_column(
        String(100), ForeignKey("invite_links.token"), nullable=False
    )
    label: Mapped[str] = mapped_column(String(255), nullable=False)
    patient_id: Mapped[str] = mapped_column(String(36), ForeignKey("patients.id"), nullable=False)
