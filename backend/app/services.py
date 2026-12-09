"""The backing services this application is configured to reach, and the database-backed
business logic for ingestion, timeline, scoring, worklist, case summary and decisions
(US-029). Routers stay thin HTTP wrappers; the rules tested in tests/unit live here.
"""

import os
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import (
    fhir_resource_not_found,
    patient_not_found,
    reason_required,
    unsupported_resource_type,
)
from app.models import Decision, FhirResource, Patient, Score, TimelineItem

SERVICES = {
    "redis": "REDIS_URL",
    "redis-queue": "REDIS_URL",
}


def configured_services() -> dict[str, bool]:
    """Each service mapped to whether its connection variable is set."""
    return {name: bool(os.getenv(var)) for name, var in SERVICES.items()}


# Tiers, from the fewest red flags on a patient's timeline to the most. A tier is never
# chosen from a patient's id: it always comes from what is actually on their timeline.
_TIER_THRESHOLDS = (
    (3, "High"),
    (1, "Medium"),
)

_WORKUP_BY_TIER: dict[str, list[dict[str, str]]] = {
    "High": [
        {
            "item": "HLA-B27",
            "reason": "Supports classification when inflammatory markers and history align.",
        },
        {"item": "CRP", "reason": "An elevated level corroborates an inflammatory process."},
    ],
    "Medium": [
        {"item": "CRP", "reason": "Clarifies whether an inflammatory process is present."},
    ],
    "Low": [],
}


def _tier_for(red_flag_count: int) -> str:
    for threshold, tier in _TIER_THRESHOLDS:
        if red_flag_count >= threshold:
            return tier
    return "Low"


def get_patient_or_404(db: Session, patient_id: str) -> Patient:
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise patient_not_found()
    return patient


def trigger_score(db: Session, patient_id: str) -> Score:
    """(Re)score a patient from the red flags already recorded on their timeline."""
    patient = get_patient_or_404(db, patient_id)
    red_flags = db.scalars(
        select(TimelineItem).where(
            TimelineItem.patient_id == patient.id, TimelineItem.is_red_flag.is_(True)
        )
    ).all()
    tier = _tier_for(len(red_flags))
    reason = (
        f"{len(red_flags)} red-flag finding(s) on the timeline support a {tier.lower()} tier."
        if red_flags
        else "No red-flag findings were found on the timeline."
    )
    top_evidence = [{"description": item.summary, "source_id": item.id} for item in red_flags]
    score = db.get(Score, patient.id)
    if score is None:
        score = Score(patient_id=patient.id, created_at=datetime.now(UTC))
        db.add(score)
    score.tier = tier
    score.reason = reason
    score.top_evidence = top_evidence
    score.suggested_workup = _WORKUP_BY_TIER[tier]
    score.created_at = datetime.now(UTC)
    db.flush()
    db.commit()
    return score


def get_case_summary(db: Session, patient_id: str) -> Score:
    get_patient_or_404(db, patient_id)
    score = db.get(Score, patient_id)
    if score is None:
        score = trigger_score(db, patient_id)
    return score


def record_intake_answer(db: Session, patient_id: str, question: str, answer: str) -> TimelineItem:
    """Store a patient-reported intake answer and add it to the timeline (AC-067)."""
    patient = get_patient_or_404(db, patient_id)
    item = TimelineItem(
        id=str(uuid4()),
        patient_id=patient.id,
        occurred_at=datetime.now(UTC),
        source="patient-reported",
        summary=f"{question} {answer}",
        question=question,
        answer=answer,
    )
    db.add(item)
    db.flush()
    db.commit()
    return item


def get_timeline(db: Session, patient_id: str) -> list[TimelineItem]:
    get_patient_or_404(db, patient_id)
    return list(
        db.scalars(
            select(TimelineItem)
            .where(TimelineItem.patient_id == patient_id)
            .order_by(TimelineItem.occurred_at)
        ).all()
    )


_TIER_RANK = {"High": 0, "Medium": 1, "Low": 2}


def get_worklist(
    db: Session, page: int, page_size: int
) -> tuple[list[dict[str, str]], list[dict[str, str]], int]:
    """The risk-sorted worklist rows and the insufficient-history rows, kept apart."""
    sufficient_rows: list[dict[str, str]] = []
    insufficient_rows: list[dict[str, str]] = []
    for patient in db.scalars(select(Patient)).all():
        row = {"patient_id": patient.id, "history_link": f"/patients/{patient.id}/timeline"}
        if patient.history_status == "insufficient":
            row["tier"] = "Insufficient history"
            row["reason"] = "Not enough clinical history is on file to score this patient yet."
            insufficient_rows.append(row)
            continue
        score = db.get(Score, patient.id)
        if score is None:
            continue
        row["tier"] = score.tier
        row["reason"] = score.reason
        sufficient_rows.append(row)
    sufficient_rows.sort(key=lambda row: _TIER_RANK.get(row["tier"], 99))
    total = len(sufficient_rows)
    start = (page - 1) * page_size
    return sufficient_rows[start : start + page_size], insufficient_rows, total


def record_decision(db: Session, patient_id: str, decision: str, reason: str) -> Decision:
    patient = get_patient_or_404(db, patient_id)
    if not reason.strip():
        raise reason_required()
    row = db.get(Decision, patient.id)
    if row is None:
        row = Decision(patient_id=patient.id, created_at=datetime.now(UTC))
        db.add(row)
    row.decision = decision
    row.reason = reason
    row.created_at = datetime.now(UTC)
    db.flush()
    db.commit()
    return row


def get_decision(db: Session, patient_id: str) -> Decision | None:
    get_patient_or_404(db, patient_id)
    return db.get(Decision, patient_id)


# The canonical FHIR R4 resource types this platform's data model holds (AC-013).
SUPPORTED_RESOURCE_TYPES = (
    "Patient",
    "Encounter",
    "Condition",
    "Observation",
    "MedicationRequest",
    "Procedure",
    "DiagnosticReport",
    "DocumentReference",
)

# Internal source values a FhirResource is stored with, and the tag it reads back as
# (AC-014): bundle-derived data is a Record, claims data is an Insurance claim, and an
# intake answer is You told us.
SOURCE_RECORD = "record"
SOURCE_INSURANCE_CLAIM = "insurance_claim"
SOURCE_PATIENT_REPORTED = "patient_reported"

_SOURCE_LABELS = {
    SOURCE_RECORD: "Record",
    SOURCE_INSURANCE_CLAIM: "Insurance claim",
    SOURCE_PATIENT_REPORTED: "You told us",
}


def source_label(source: str) -> str:
    """The display tag a stored resource's source origin reads back as (AC-014)."""
    return _SOURCE_LABELS.get(source, source)


def store_fhir_resource(
    db: Session,
    patient_id: str,
    resource_type: str,
    source: str,
    data: dict,
) -> FhirResource:
    """Persist one canonical FHIR R4 resource, tagged with where it came from.

    Rejects any resource type outside the supported FHIR R4 set so the stored model
    never drifts from AC-013; never stores a partial record on a rejected type.
    """
    get_patient_or_404(db, patient_id)
    if resource_type not in SUPPORTED_RESOURCE_TYPES:
        raise unsupported_resource_type()
    resource = FhirResource(
        id=str(uuid4()),
        patient_id=patient_id,
        resource_type=resource_type,
        source=source,
        data=data,
        created_at=datetime.now(UTC),
    )
    db.add(resource)
    db.flush()
    db.commit()
    return resource


def get_fhir_resource(db: Session, patient_id: str, resource_id: str) -> FhirResource:
    """Read back one stored resource, with its source origin intact (AC-014)."""
    get_patient_or_404(db, patient_id)
    resource = db.get(FhirResource, resource_id)
    if resource is None or resource.patient_id != patient_id:
        raise fhir_resource_not_found()
    return resource


def list_fhir_resources(db: Session, patient_id: str) -> list[FhirResource]:
    get_patient_or_404(db, patient_id)
    return list(
        db.scalars(
            select(FhirResource)
            .where(FhirResource.patient_id == patient_id)
            .order_by(FhirResource.created_at)
        ).all()
    )
