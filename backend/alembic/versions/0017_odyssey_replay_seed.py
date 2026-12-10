"""Seed data for US-026 odyssey replay integration tests (AC-063, AC-064).

Revision ID: 0019
Revises: 0018

Seeds the scripted persona hero-01 (Marcus), patient PT-H01: two canonical FHIR
resources recorded years apart at two different providers (a 2016 Condition from
Lakeside Family Clinic and a 2022 DiagnosticReport from City Imaging Center) that had
never been read together before, and the Score (score_result) that connects them as
evidence for the axSpA flag. `GET /patients/PT-H01/odyssey-replay` builds its reply
(app/services.py get_odyssey_replay) from these rows: the real, years-apart dates
drive 'what happened' and the lead time gained, and the score's evidence_for, each
resolved back to its provider, drives the connected facts nobody had connected before.

`history_status` is "insufficient" here only so this patient is never counted among
the risk-sorted worklist's scored rows (US-021): the worklist iterates every patient
row regardless of story, and this patient exists solely for the odyssey replay demo.
"""

import datetime as dt

import sqlalchemy as sa
from alembic import op

revision: str = "0019"
down_revision: str | None = "0018"
branch_labels: str | None = None
depends_on: str | None = None

_PAT_MARCUS = "PT-H01"
_COND_ID = "FHIR-H01-COND-1"
_MRI_ID = "FHIR-H01-MRI-1"


def upgrade() -> None:
    bind = op.get_bind()
    ingested_at = dt.datetime(2023, 1, 5, 9, 0, 0)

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
                "id": _PAT_MARCUS,
                "history_status": "insufficient",
                "created_at": ingested_at,
                "persona_id": None,
                "label": None,
            }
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
    bind.execute(
        fhir_resources.insert(),
        [
            {
                "id": _COND_ID,
                "patient_id": _PAT_MARCUS,
                "resource_type": "Condition",
                "source": "record",
                "data": {
                    "resourceType": "Condition",
                    "id": _COND_ID,
                    "code": {"text": "Chronic low back pain"},
                    "recordedDate": "2016-03-10",
                    "serviceProvider": {"display": "Lakeside Family Clinic"},
                },
                "created_at": ingested_at,
            },
            {
                "id": _MRI_ID,
                "patient_id": _PAT_MARCUS,
                "resource_type": "DiagnosticReport",
                "source": "record",
                "data": {
                    "resourceType": "DiagnosticReport",
                    "id": _MRI_ID,
                    "code": {"text": "Lumbar spine MRI"},
                    "effectiveDateTime": "2022-11-02",
                    "serviceProvider": {"display": "City Imaging Center"},
                },
                "created_at": ingested_at,
            },
        ],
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
    bind.execute(
        scores.insert(),
        [
            {
                "patient_id": _PAT_MARCUS,
                "tier": "High",
                "reason": (
                    "Chronic low back pain recorded in 2016 and a 2022 MRI showing "
                    "sacroiliitis sit on two different providers' records and had "
                    "never been read together."
                ),
                "top_evidence": [],
                "suggested_workup": [],
                "evidence_for": [
                    {
                        "description": "Chronic low back pain recorded at Lakeside Family Clinic since 2016.",
                        "source_id": _COND_ID,
                    },
                    {
                        "description": "2022 MRI from City Imaging Center shows sacroiliitis.",
                        "source_id": _MRI_ID,
                    },
                ],
                "evidence_against": [],
                "conflicting_labels": [],
                "created_at": ingested_at,
                "lowered_by_workup": False,
            }
        ],
    )


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(sa.text(f"DELETE FROM scores WHERE patient_id = '{_PAT_MARCUS}'"))
    bind.execute(sa.text(f"DELETE FROM fhir_resources WHERE patient_id = '{_PAT_MARCUS}'"))
    bind.execute(sa.text(f"DELETE FROM patients WHERE id = '{_PAT_MARCUS}'"))
