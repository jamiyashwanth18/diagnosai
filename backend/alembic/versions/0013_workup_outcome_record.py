"""Workup outcome record storage (US-018, AC-043).

Revision ID: 0013
Revises: 0012

Adds `workup_outcomes`, one row per negative workup outcome (HLA-B27, CRP, MRI) a
clinician records for a previously flagged patient. `scores.lowered_by_workup` (0011)
still drives the visit-prep sheet's post-workup message; this table keeps the
outcome's own recorded values.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0013"
down_revision: str | None = "0012"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "workup_outcomes",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("patient_id", sa.String(36), sa.ForeignKey("patients.id"), nullable=False),
        sa.Column("hla_b27", sa.String(50), nullable=False),
        sa.Column("crp", sa.String(50), nullable=False),
        sa.Column("mri", sa.String(50), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("workup_outcomes")
