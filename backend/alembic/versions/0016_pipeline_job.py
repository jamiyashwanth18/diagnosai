"""Ingest-to-summary demo pipeline run timing (US-027).

Revision ID: 0016
Revises: 2a3b126783a8

Adds `pipeline_jobs`, one row per ingest-to-summary demo run for a single persona
(AC-065): records its persona, the patient it resolved to, its status and how long the
whole run took in milliseconds, so the under-60-seconds demo requirement (NFR-001) can
be checked.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0016"
down_revision: str | None = "2a3b126783a8"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "pipeline_jobs",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("persona_id", sa.String(100), nullable=False),
        sa.Column("patient_id", sa.String(36), sa.ForeignKey("patients.id"), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="completed"),
        sa.Column("duration_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("pipeline_jobs")
