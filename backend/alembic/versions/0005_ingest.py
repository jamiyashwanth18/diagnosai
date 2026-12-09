"""Persona ingestion pipeline (US-005, AC-013).

Revision ID: 0005
Revises: 0004

Adds `patients.persona_id` (the identifier an ingested bundle was uploaded under) and
`ingest_jobs` (one row per /ingest call, so GET /ingest/{job_id} has something to poll).
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column("patients", sa.Column("persona_id", sa.String(100), nullable=True))
    op.create_table(
        "ingest_jobs",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("persona_id", sa.String(100), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="completed"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("ingest_jobs")
    op.drop_column("patients", "persona_id")
