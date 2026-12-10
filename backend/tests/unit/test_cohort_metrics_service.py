"""Unit tests for the cohort metrics service (US-028, app/services.get_cohort_metrics).

Covers AC-066: lead-time and flag-traceability metrics computed over the scored
labeled metrics cohort (every patient ingested with a supplied label).
"""

from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import Base
from app.models import FhirResource, Patient, Score
from app.services import get_cohort_metrics


@pytest.fixture
def db() -> Iterator[Session]:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    with Session(engine, autoflush=False, expire_on_commit=False) as session:
        yield session
    engine.dispose()


def _patient(db: Session, patient_id: str, label: str | None) -> Patient:
    patient = Patient(
        id=patient_id,
        history_status="sufficient",
        created_at=datetime.now(UTC).replace(tzinfo=None),
        persona_id=patient_id,
        label=label,
    )
    db.add(patient)
    return patient


def _resource(
    db: Session, resource_id: str, patient_id: str, clinical_date: str, created_at: datetime
) -> FhirResource:
    resource = FhirResource(
        id=resource_id,
        patient_id=patient_id,
        resource_type="Observation",
        source="record",
        data={"effectiveDateTime": clinical_date},
        created_at=created_at,
    )
    db.add(resource)
    return resource


def _score(
    db: Session,
    patient_id: str,
    tier: str,
    evidence_for: list[dict] | None = None,
) -> Score:
    score = Score(
        patient_id=patient_id,
        tier=tier,
        reason="test reason",
        top_evidence=[],
        suggested_workup=[],
        evidence_for=evidence_for or [],
        evidence_against=[],
        conflicting_labels=[],
        created_at=datetime.now(UTC).replace(tzinfo=None),
        lowered_by_workup=False,
    )
    db.add(score)
    return score


def test_ac066_cohort_size_counts_every_labeled_patient_regardless_of_tier(db: Session) -> None:
    _patient(db, "p-pos", "positive")
    _patient(db, "p-neg", "negative")
    _patient(db, "p-unlabeled", None)
    db.commit()

    metrics = get_cohort_metrics(db)

    assert metrics["lead_time"]["cohort_size"] == 2


def test_ac066_computes_average_and_median_lead_time_for_flagged_true_positives(
    db: Session,
) -> None:
    _patient(db, "p1", "positive")
    _resource(db, "p1-latest", "p1", "2029-06-10", datetime(2029, 6, 10, tzinfo=UTC))
    _resource(db, "p1-crp", "p1", "2027-06-10", datetime(2027, 6, 10, tzinfo=UTC))
    _score(db, "p1", "High", evidence_for=[{"description": "Elevated CRP", "source_id": "p1-crp"}])

    _patient(db, "p2", "positive")
    _resource(db, "p2-latest", "p2", "2028-01-01", datetime(2028, 1, 1, tzinfo=UTC))
    _resource(db, "p2-crp", "p2", "2027-01-01", datetime(2027, 1, 1, tzinfo=UTC))
    _score(db, "p2", "Moderate", evidence_for=[{"description": "CRP", "source_id": "p2-crp"}])
    db.commit()

    metrics = get_cohort_metrics(db)

    assert metrics["lead_time"]["cohort_size"] == 2
    assert metrics["lead_time"]["average_lead_time_days"] == pytest.approx((730 + 366) / 2, abs=1)
    assert metrics["lead_time"]["median_lead_time_days"] == pytest.approx((730 + 366) / 2, abs=1)


def test_ac066_excludes_negative_labels_and_unflagged_patients_from_lead_time(
    db: Session,
) -> None:
    _patient(db, "p-neg", "negative")
    _resource(db, "p-neg-latest", "p-neg", "2029-06-10", datetime(2029, 6, 10, tzinfo=UTC))
    _resource(db, "p-neg-crp", "p-neg", "2027-06-10", datetime(2027, 6, 10, tzinfo=UTC))
    _score(
        db,
        "p-neg",
        "High",
        evidence_for=[{"description": "Elevated CRP", "source_id": "p-neg-crp"}],
    )

    _patient(db, "p-low", "positive")
    _resource(db, "p-low-latest", "p-low", "2029-06-10", datetime(2029, 6, 10, tzinfo=UTC))
    _score(db, "p-low", "Low", evidence_for=[])
    db.commit()

    metrics = get_cohort_metrics(db)

    assert metrics["lead_time"]["average_lead_time_days"] == 0.0
    assert metrics["lead_time"]["median_lead_time_days"] == 0.0


def test_ac066_flag_traceability_counts_evidence_with_and_without_a_source(db: Session) -> None:
    _patient(db, "p1", "positive")
    _score(
        db,
        "p1",
        "High",
        evidence_for=[
            {"description": "Traceable", "source_id": "p1-crp"},
            {"description": "Not traceable", "source_id": None},
        ],
    )
    db.commit()

    metrics = get_cohort_metrics(db)

    assert metrics["flag_traceability"]["flagged_count"] == 2
    assert metrics["flag_traceability"]["traceable_flag_count"] == 1
    assert metrics["flag_traceability"]["traceable_flag_rate"] == pytest.approx(0.5)


def test_ac066_flag_traceability_rate_is_zero_with_no_flags(db: Session) -> None:
    _patient(db, "p1", "positive")
    _score(db, "p1", "Low", evidence_for=[])
    db.commit()

    metrics = get_cohort_metrics(db)

    assert metrics["flag_traceability"]["flagged_count"] == 0
    assert metrics["flag_traceability"]["traceable_flag_rate"] == 0.0


def test_ac066_unscored_patient_is_counted_in_cohort_size_but_not_lead_time(db: Session) -> None:
    _patient(db, "p-unscored", "positive")
    db.commit()

    metrics = get_cohort_metrics(db)

    assert metrics["lead_time"]["cohort_size"] == 1
    assert metrics["lead_time"]["average_lead_time_days"] == 0.0
    assert metrics["flag_traceability"]["flagged_count"] == 0
