"""Canonical FHIR R4 resource storage (US-005).

Revision ID: 0003
Revises: 0002

Adds `fhir_resources`, one row per stored FHIR R4 resource (Patient, Encounter,
Condition, Observation, MedicationRequest, Procedure, DiagnosticReport,
DocumentReference), tagged with its source origin so a read-back can show it as
Record, Insurance claim or You told us (AC-013, AC-014).
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "fhir_resources",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("patient_id", sa.String(36), sa.ForeignKey("patients.id"), nullable=False),
        sa.Column("resource_type", sa.String(40), nullable=False),
        sa.Column("source", sa.String(30), nullable=False),
        sa.Column("data", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("fhir_resources")
