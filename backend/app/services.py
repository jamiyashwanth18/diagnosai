"""The backing services this application is configured to reach, and the database-backed
business logic for ingestion, timeline, scoring, worklist, case summary and decisions
(US-029). Routers stay thin HTTP wrappers; the rules tested in tests/unit live here.
"""

import csv
import io
import json
import os
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import (
    fhir_resource_not_found,
    ingest_job_not_found,
    invalid_ingest_format,
    patient_not_found,
    reason_required,
    unsupported_resource_type,
)
from app.models import Decision, FhirResource, IngestJob, Patient, Score, TimelineItem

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


def record_intake_answer(
    db: Session, patient_id: str, question: str, answer: str
) -> TimelineItem | FhirResource:
    """Store a patient-reported intake answer and add it to the timeline (AC-067).

    A patient built from the canonical FHIR ingestion pipeline (US-005) already holds
    its records as FhirResource rows; its intake answer is stored the same way, as an
    Observation tagged patient-reported, so it reads back tagged "You told us" (AC-014)
    alongside the rest of its timeline. A patient with no FhirResource rows yet (the
    pre-existing session-based timeline, AC-067) keeps the plain TimelineItem it always
    used.
    """
    patient = get_patient_or_404(db, patient_id)
    has_fhir_resources = (
        db.scalars(
            select(FhirResource.id).where(FhirResource.patient_id == patient.id).limit(1)
        ).first()
        is not None
    )
    if has_fhir_resources:
        return store_fhir_resource(
            db,
            patient.id,
            "Observation",
            SOURCE_PATIENT_REPORTED,
            {"question": question, "answer": answer},
        )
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


def _fhir_resource_summary(resource: FhirResource) -> str:
    """A short display summary for a FHIR resource shown on the timeline."""
    data = resource.data if isinstance(resource.data, dict) else {}
    for field in ("code", "medicationCodeableConcept"):
        value = data.get(field)
        if isinstance(value, dict) and value.get("text"):
            return value["text"]
    content = data.get("content")
    if isinstance(content, list) and content:
        attachment = content[0].get("attachment") if isinstance(content[0], dict) else None
        if isinstance(attachment, dict) and attachment.get("title"):
            return attachment["title"]
    return f"{resource.resource_type} record"


def get_timeline(db: Session, patient_id: str) -> list[dict]:
    """The merged, date-ordered timeline: session-based TimelineItem rows alongside
    canonical FhirResource rows, each tagged with its source origin (AC-013, AC-067).
    """
    get_patient_or_404(db, patient_id)
    entries: list[dict] = []
    for item in db.scalars(select(TimelineItem).where(TimelineItem.patient_id == patient_id)).all():
        entries.append(
            {
                "date": item.occurred_at,
                "source": item.source,
                "summary": item.summary,
                "question": item.question,
                "answer": item.answer,
                "resource_type": None,
                "resource_id": None,
            }
        )
    for resource in db.scalars(
        select(FhirResource).where(FhirResource.patient_id == patient_id)
    ).all():
        entries.append(
            {
                "date": resource.created_at,
                "source": source_label(resource.source),
                "summary": _fhir_resource_summary(resource),
                "question": None,
                "answer": None,
                "resource_type": resource.resource_type,
                "resource_id": resource.id,
            }
        )
    entries.sort(key=lambda entry: entry["date"])
    return entries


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


def list_patients(db: Session) -> list[Patient]:
    return list(db.scalars(select(Patient)).all())


def _parse_bundle_resources(bundle_text: str) -> list[tuple[str, dict]]:
    """The (resource_type, resource) pairs of a FHIR bundle, or raise invalid_ingest_format().

    Never stores a partial record: every resource type is checked against the supported
    FHIR R4 set before anything is written to the database (AC-013, TC-002).
    """
    try:
        bundle = json.loads(bundle_text)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise invalid_ingest_format() from None
    if not isinstance(bundle, dict) or bundle.get("resourceType") != "Bundle":
        raise invalid_ingest_format()
    resources: list[tuple[str, dict]] = []
    for entry in bundle.get("entry", []):
        if not isinstance(entry, dict):
            raise invalid_ingest_format()
        resource = entry.get("resource")
        resource_type = resource.get("resourceType") if isinstance(resource, dict) else None
        if resource_type not in SUPPORTED_RESOURCE_TYPES:
            raise invalid_ingest_format()
        resources.append((resource_type, resource))
    return resources


def _parse_claim_rows(claims_text: str) -> list[dict]:
    return list(csv.DictReader(io.StringIO(claims_text)))


def ingest_persona(db: Session, persona_id: str, bundle_text: str, claims_text: str) -> IngestJob:
    """Ingest a persona's FHIR bundle and claims file into the canonical data model
    (US-005). Processing runs synchronously, so the returned job is already completed.
    """
    resources = _parse_bundle_resources(bundle_text)
    claim_rows = _parse_claim_rows(claims_text)

    patient = Patient(
        id=str(uuid4()),
        persona_id=persona_id,
        history_status="sufficient",
        created_at=datetime.now(UTC),
    )
    db.add(patient)
    db.flush()
    for resource_type, resource in resources:
        store_fhir_resource(db, patient.id, resource_type, SOURCE_RECORD, resource)
    for row in claim_rows:
        store_fhir_resource(db, patient.id, "Procedure", SOURCE_INSURANCE_CLAIM, row)

    job = IngestJob(
        id=str(uuid4()), persona_id=persona_id, status="completed", created_at=datetime.now(UTC)
    )
    db.add(job)
    db.flush()
    db.commit()
    return job


def get_ingest_job(db: Session, job_id: str) -> IngestJob:
    job = db.get(IngestJob, job_id)
    if job is None:
        raise ingest_job_not_found()
    return job
