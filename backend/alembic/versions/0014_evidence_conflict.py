"""Evidence for/against and conflicting labels (US-015).

Revision ID: 0014
Revises: 0013

Adds `evidence_for`, `evidence_against` and `conflicting_labels` to `scores` so a
scored patient's result carries a separate list of evidence for and against the
axSpA flag (AC-036) and any conflicting labels found on the record, each named with
why it may not fully explain the findings (AC-037). Adds `source_id` to
`criteria_results` so every criterion result links to its specific source record,
for 100% of flags (AC-038, NFR-012).
"""

import sqlalchemy as sa
from alembic import op

revision: str = "2a3b126783a8"
down_revision: str | None = "0015"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column(
        "scores",
        sa.Column("evidence_for", sa.JSON(), nullable=False, server_default="[]"),
    )
    op.add_column(
        "scores",
        sa.Column("evidence_against", sa.JSON(), nullable=False, server_default="[]"),
    )
    op.add_column(
        "scores",
        sa.Column("conflicting_labels", sa.JSON(), nullable=False, server_default="[]"),
    )
    op.add_column(
        "criteria_results",
        sa.Column("source_id", sa.String(36), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("criteria_results", "source_id")
    op.drop_column("scores", "conflicting_labels")
    op.drop_column("scores", "evidence_against")
    op.drop_column("scores", "evidence_for")
