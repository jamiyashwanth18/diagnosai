"""Extracted-signal storage (US-025).

Revision ID: 0010
Revises: 0009

Adds `extracted_signals`, one row per axSpA-relevant signal the LLM extraction
service pulls from a DiagnosticReport or DocumentReference's free text, linked
back to the FhirResource it came from so the case summary can show it tied to
its source (AC-060).
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "extracted_signals",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("patient_id", sa.String(36), sa.ForeignKey("patients.id"), nullable=False),
        sa.Column(
            "fhir_resource_id", sa.String(36), sa.ForeignKey("fhir_resources.id"), nullable=False
        ),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("extracted_signals")
