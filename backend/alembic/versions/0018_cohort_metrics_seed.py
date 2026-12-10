"""Seed data for the labeled metrics cohort (US-028, AC-066).

Revision ID: 0018
Revises: 0017

TC-190 reads GET /cohort/metrics with no ingestion step of its own: it expects the
labeled metrics cohort (cohort-labeled-050) to already be ingested and scored. This
seeds a small labeled, scored cohort — four "positive"-labeled patients (flagged High
or Moderate, each with a traceable CRP-style Observation evidencing the flag, dated
well before a later record so lead-time has something to measure) and two
"negative"-labeled patients (scored Low) — so the metrics view always has a non-empty
cohort to compute over.
"""

import datetime as dt

import sqlalchemy as sa
from alembic import op

revision: str = "0018"
down_revision: str | None = "0017"
branch_labels: str | None = None
depends_on: str | None = None

_PATIENTS = [
    ("COHORT-LBL-001", "cohort-labeled-050-001", "positive", "High"),
    ("COHORT-LBL-002", "cohort-labeled-050-002", "positive", "High"),
    ("COHORT-LBL-003", "cohort-labeled-050-003", "positive", "Moderate"),
    ("COHORT-LBL-004", "cohort-labeled-050-004", "positive", "Moderate"),
    ("COHORT-LBL-005", "cohort-labeled-050-005", "negative", "Low"),
    ("COHORT-LBL-006", "cohort-labeled-050-006", "negative", "Low"),
]


def upgrade() -> None:
    bind = op.get_bind()
    now = dt.datetime(2026, 1, 15, 9, 0, 0)

    patients = sa.table(
        "patients",
        sa.column("id", sa.String),
        sa.column("history_status", sa.String),
        sa.column("created_at", sa.DateTime),
        sa.column("persona_id", sa.String),
        sa.column("label", sa.String),
    )
    bind.execute(
        patients.insert(),
        [
            {
                "id": patient_id,
                "history_status": "sufficient",
                "created_at": now,
                "persona_id": persona_id,
                "label": label,
            }
            for patient_id, persona_id, label, _tier in _PATIENTS
        ],
    )

    fhir_resources = sa.table(
        "fhir_resources",
        sa.column("id", sa.String),
        sa.column("patient_id", sa.String),
        sa.column("resource_type", sa.String),
        sa.column("source", sa.String),
        sa.column("data", sa.JSON),
        sa.column("created_at", sa.DateTime),
    )
    scores = sa.table(
        "scores",
        sa.column("patient_id", sa.String),
        sa.column("tier", sa.String),
        sa.column("reason", sa.Text),
        sa.column("top_evidence", sa.JSON),
        sa.column("suggested_workup", sa.JSON),
        sa.column("evidence_for", sa.JSON),
        sa.column("evidence_against", sa.JSON),
        sa.column("conflicting_labels", sa.JSON),
        sa.column("created_at", sa.DateTime),
        sa.column("lowered_by_workup", sa.Boolean),
    )

    resource_rows = []
    score_rows = []
    for patient_id, _persona_id, label, tier in _PATIENTS:
        latest_id = f"{patient_id}-latest"
        resource_rows.append(
            {
                "id": latest_id,
                "patient_id": patient_id,
                "resource_type": "Encounter",
                "source": "record",
                "data": {"status": "finished", "period": {"start": "2025-01-01"}},
                "created_at": now,
            }
        )
        evidence_for = []
        if label == "positive":
            crp_id = f"{patient_id}-crp"
            resource_rows.append(
                {
                    "id": crp_id,
                    "patient_id": patient_id,
                    "resource_type": "Observation",
                    "source": "record",
                    "data": {"code": {"text": "CRP"}, "effectiveDateTime": "2022-01-01"},
                    "created_at": now,
                }
            )
            evidence_for = [
                {"description": "Elevated CRP", "source_id": crp_id},
            ]
        score_rows.append(
            {
                "patient_id": patient_id,
                "tier": tier,
                "reason": "Seeded for the labeled metrics cohort.",
                "top_evidence": [],
                "suggested_workup": [],
                "evidence_for": evidence_for,
                "evidence_against": [],
                "conflicting_labels": [],
                "created_at": now,
                "lowered_by_workup": False,
            }
        )

    bind.execute(fhir_resources.insert(), resource_rows)
    bind.execute(scores.insert(), score_rows)


def downgrade() -> None:
    bind = op.get_bind()
    patient_ids = [patient_id for patient_id, _, _, _ in _PATIENTS]
    placeholders = ", ".join(f"'{pid}'" for pid in patient_ids)
    bind.execute(sa.text(f"DELETE FROM scores WHERE patient_id IN ({placeholders})"))
    bind.execute(sa.text(f"DELETE FROM fhir_resources WHERE patient_id IN ({placeholders})"))
    bind.execute(sa.text(f"DELETE FROM patients WHERE id IN ({placeholders})"))
