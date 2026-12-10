"""Labeled metrics cohort ingestion (US-004, AC-011).

Revision ID: 0007
Revises: 0006

Adds `patients.label`, the supplied label ("positive"/"negative") a labeled metrics
cohort patient is ingested with, kept available for later cohort metrics.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column("patients", sa.Column("label", sa.String(20), nullable=True))


def downgrade() -> None:
    op.drop_column("patients", "label")
