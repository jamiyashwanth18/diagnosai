"""Invite links and synthetic personas (US-003).

Revision ID: 0008
Revises: 0007

Adds `invite_links` and `personas`, and seeds one valid invite link, token
INVITE-VALID-001, offering two synthetic personas: PERSONA-001 (Ana Martins, patient
PAT-1001) and PERSONA-002 (Brian Chen, patient PAT-1002). Each patient is seeded with
its own timeline items only, so selecting one persona shows none of the other's data
(AC-007, AC-008, AC-009, NFR-008).
"""

import datetime as dt
from uuid import uuid4

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | None = None
depends_on: str | None = None

_INVITE_TOKEN = "INVITE-VALID-001"
_PAT_1001 = "PAT-1001"
_PAT_1002 = "PAT-1002"


def upgrade() -> None:
    op.create_table(
        "invite_links",
        sa.Column("token", sa.String(100), primary_key=True, nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_table(
        "personas",
        sa.Column("id", sa.String(100), primary_key=True, nullable=False),
        sa.Column(
            "invite_token", sa.String(100), sa.ForeignKey("invite_links.token"), nullable=False
        ),
        sa.Column("label", sa.String(255), nullable=False),
        sa.Column("patient_id", sa.String(36), sa.ForeignKey("patients.id"), nullable=False),
    )

    bind = op.get_bind()
    now = dt.datetime(2026, 1, 15, 9, 0, 0)

    patients = sa.table(
        "patients",
        sa.column("id", sa.String),
        sa.column("history_status", sa.String),
        sa.column("created_at", sa.DateTime),
    )
    bind.execute(
        patients.insert(),
        [
            {"id": _PAT_1001, "history_status": "sufficient", "created_at": now},
            {"id": _PAT_1002, "history_status": "sufficient", "created_at": now},
        ],
    )

    timeline_items = sa.table(
        "timeline_items",
        sa.column("id", sa.String),
        sa.column("patient_id", sa.String),
        sa.column("occurred_at", sa.DateTime),
        sa.column("source", sa.String),
        sa.column("summary", sa.Text),
        sa.column("question", sa.Text),
        sa.column("answer", sa.Text),
        sa.column("is_red_flag", sa.Boolean),
    )
    bind.execute(
        timeline_items.insert(),
        [
            {
                "id": str(uuid4()),
                "patient_id": _PAT_1001,
                "occurred_at": now - dt.timedelta(days=days_ago),
                "source": "clinical-record",
                "summary": summary,
                "question": None,
                "answer": None,
                "is_red_flag": False,
            }
            for summary, days_ago in (
                ("Ana Martins: annual physical, no new complaints.", 200),
                ("Ana Martins: seasonal allergy follow-up.", 100),
                ("Ana Martins: routine bloodwork within normal limits.", 30),
            )
        ]
        + [
            {
                "id": str(uuid4()),
                "patient_id": _PAT_1002,
                "occurred_at": now - dt.timedelta(days=days_ago),
                "source": "clinical-record",
                "summary": summary,
                "question": None,
                "answer": None,
                "is_red_flag": False,
            }
            for summary, days_ago in (
                ("Brian Chen: annual physical, no new complaints.", 150),
                ("Brian Chen: routine bloodwork within normal limits.", 20),
            )
        ],
    )

    invite_links = sa.table(
        "invite_links",
        sa.column("token", sa.String),
        sa.column("created_at", sa.DateTime),
    )
    bind.execute(invite_links.insert(), [{"token": _INVITE_TOKEN, "created_at": now}])

    personas = sa.table(
        "personas",
        sa.column("id", sa.String),
        sa.column("invite_token", sa.String),
        sa.column("label", sa.String),
        sa.column("patient_id", sa.String),
    )
    bind.execute(
        personas.insert(),
        [
            {
                "id": "PERSONA-001",
                "invite_token": _INVITE_TOKEN,
                "label": "Ana Martins",
                "patient_id": _PAT_1001,
            },
            {
                "id": "PERSONA-002",
                "invite_token": _INVITE_TOKEN,
                "label": "Brian Chen",
                "patient_id": _PAT_1002,
            },
        ],
    )


def downgrade() -> None:
    op.drop_table("personas")
    op.drop_table("invite_links")
