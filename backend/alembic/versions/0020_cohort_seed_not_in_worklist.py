"""Keep the labeled metrics cohort seed (0018) out of the patient list and the
risk-sorted worklist (AC-015, AC-053, TC-054, TC-132).

Revision ID: 0020
Revises: 0019

The six patients 0018 seeds exist solely so GET /cohort/metrics (US-028, AC-066) always
has a scored cohort to compute over; they were never ingested through the documented
pipeline. Every other seed migration that adds a patient outside ingestion (0015, 0019)
leaves `persona_id` null, which is what `list_patients` (app/services.py) keys off to
keep a non-ingested patient out of GET /patients (AC-015); 0018 set a human-readable
placeholder there instead, so these six leaked into the patient list. The same six were
also scored "sufficient", so they leaked into the worklist's ranked rows and its total
count (AC-053) alongside real ingested patients.

Clearing `persona_id` and switching `history_status` to "insufficient" (the same flag
0019 uses for its own demo-only patient) removes them from both without touching
`scores` or `label`, which is all GET /cohort/metrics reads (it does not look at
`persona_id` or `history_status`), so the metrics view is unaffected.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0020"
down_revision: str | None = "0019"
branch_labels: str | None = None
depends_on: str | None = None

_PATIENT_IDS = [
    "COHORT-LBL-001",
    "COHORT-LBL-002",
    "COHORT-LBL-003",
    "COHORT-LBL-004",
    "COHORT-LBL-005",
    "COHORT-LBL-006",
]


def upgrade() -> None:
    bind = op.get_bind()
    placeholders = ", ".join(f"'{pid}'" for pid in _PATIENT_IDS)
    bind.execute(
        sa.text(
            f"UPDATE patients SET persona_id = NULL, history_status = 'insufficient' "
            f"WHERE id IN ({placeholders})"
        )
    )


def downgrade() -> None:
    bind = op.get_bind()
    for patient_id in _PATIENT_IDS:
        suffix = patient_id.rsplit("-", 1)[-1]
        persona_id = f"cohort-labeled-050-{suffix}"
        bind.execute(
            sa.text(
                "UPDATE patients SET persona_id = :persona_id, history_status = 'sufficient' "
                "WHERE id = :patient_id"
            ),
            {"persona_id": persona_id, "patient_id": patient_id},
        )
