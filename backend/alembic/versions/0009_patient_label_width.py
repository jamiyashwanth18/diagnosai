"""Widen patients.label (US-006, AC-015).

Revision ID: 0009
Revises: 0008

The labeled metrics cohort (US-004, AC-011) only ever wrote "positive"/"negative" into
this column, so it was sized for that. Patient management (AC-015) shows this same
column as a descriptive persona label ("Ankylosing spondylitis - typical"), which does
not fit in 20 characters, so this widens it to match the free-text label a cohort
bundle's Patient resource can now carry (app/services.py).
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.alter_column("patients", "label", type_=sa.String(255), existing_type=sa.String(20))


def downgrade() -> None:
    op.alter_column("patients", "label", type_=sa.String(20), existing_type=sa.String(255))
