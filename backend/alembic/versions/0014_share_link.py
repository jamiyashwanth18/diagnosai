"""Share link storage (US-012, AC-030).

Revision ID: 0014
Revises: 0013

Adds `share_links`, one row per issued share token for a persona's case: the patient
it was issued for, and the invite token that was shown to own that persona when the
link was created.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0014"
down_revision: str | None = "0013"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "share_links",
        sa.Column("token", sa.String(100), primary_key=True, nullable=False),
        sa.Column("patient_id", sa.String(36), sa.ForeignKey("patients.id"), nullable=False),
        sa.Column("invite_token", sa.String(100), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("share_links")
