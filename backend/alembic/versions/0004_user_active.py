"""Clinician account activation state (US-002).

Revision ID: 0004
Revises: 0003

Adds `users.active`, so an administrator can deactivate an account and have every
existing session for it rejected on its next use (AC-006).
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
    )


def downgrade() -> None:
    op.drop_column("users", "active")
