"""Criteria results of the rules-plus-model scoring engine (US-014).

Revision ID: 0012
Revises: 0011

Adds `criteria_results`, one row per ASAS/SPARTAN criterion the engine evaluated for a
patient's latest score, met or missing (AC-035). Replaced in full on every (re)score,
the same way `scores` holds only the latest score (score_result) for a patient.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0012"
down_revision: str | None = "0011"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "criteria_results",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("patient_id", sa.String(36), sa.ForeignKey("patients.id"), nullable=False),
        sa.Column("criterion", sa.String(255), nullable=False),
        sa.Column("met", sa.Boolean(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("criteria_results")
