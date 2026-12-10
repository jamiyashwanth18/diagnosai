"""Clinician decision capture (US-024).

Revision ID: 0017
Revises: 0016

No schema change: the `decisions` table (one row per patient, holding the clinician's
latest decision and reason, AC-058, AC-059) was already created by 0002_patients.py
ahead of this story. This revision exists only to keep the migration chain's head in
step with US-024's work item.
"""

revision: str = "0017"
down_revision: str | None = "0016"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
