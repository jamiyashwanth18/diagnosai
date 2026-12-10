"""Workup outcome capture (US-018, AC-043; US-013, AC-027/AC-032).

Revision ID: 0011
Revises: 0be0b526099e

Adds `scores.lowered_by_workup`, set once a clinician has recorded a negative workup
outcome (HLA-B27, CRP, MRI) for a previously flagged patient: the tier is lowered
internally and the patient's visit-prep sheet shows a non-alarming post-workup update,
never a risk score, tier or disease name.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0011"
down_revision: str | None = "0be0b526099e"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column(
        "scores",
        sa.Column("lowered_by_workup", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    op.drop_column("scores", "lowered_by_workup")
