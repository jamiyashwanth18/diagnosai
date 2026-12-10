"""Symptom intake responses (US-009, AC-026).

Revision ID: 0010
Revises: 0009

Adds `intake_responses`, one row per completed one-question-per-screen symptom intake
submission, holding all five required topics (stiffness, night pain, NSAID response,
family history, body map).
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0be0b526099e"
down_revision: str | None = "0010"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "intake_responses",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("patient_id", sa.String(36), sa.ForeignKey("patients.id"), nullable=False),
        sa.Column("stiffness", sa.Text(), nullable=False),
        sa.Column("night_pain", sa.Text(), nullable=False),
        sa.Column("nsaid_response", sa.Text(), nullable=False),
        sa.Column("family_history", sa.Text(), nullable=False),
        sa.Column("body_map", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("intake_responses")
