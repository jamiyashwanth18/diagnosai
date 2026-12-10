"""Seed data for US-012 share integration tests (AC-030, AC-031).

Revision ID: 0015
Revises: 0014

Seeds the personas, invite tokens and share token the story's integration tests name:
Jamie (patient P-7701), with invite token INV-7701 bound to her and a completed intake
so her visit-prep sheet is ready; P-9002, bound to a different invite token (INV-9002)
than Jamie's; Riley (patient P-7705), with invite token INV-7705 bound to him and no
completed intake, so his visit-prep sheet is not ready; and a pre-issued share token,
SHARE-TOK-7701, already resolving to Jamie's case (P-7701).
"""

import datetime as dt
from uuid import uuid4

import sqlalchemy as sa
from alembic import op

revision: str = "0015"
down_revision: str | None = "0014"
branch_labels: str | None = None
depends_on: str | None = None

_PAT_JAMIE = "P-7701"
_PAT_OTHER = "P-9002"
_PAT_RILEY = "P-7705"
_INVITE_JAMIE = "INV-7701"
_INVITE_OTHER = "INV-9002"
_INVITE_RILEY = "INV-7705"
_SHARE_TOKEN_JAMIE = "SHARE-TOK-7701"


def upgrade() -> None:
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
            {"id": _PAT_JAMIE, "history_status": "sufficient", "created_at": now},
            {"id": _PAT_OTHER, "history_status": "sufficient", "created_at": now},
            {"id": _PAT_RILEY, "history_status": "sufficient", "created_at": now},
        ],
    )

    invite_links = sa.table(
        "invite_links",
        sa.column("token", sa.String),
        sa.column("created_at", sa.DateTime),
    )
    bind.execute(
        invite_links.insert(),
        [
            {"token": _INVITE_JAMIE, "created_at": now},
            {"token": _INVITE_OTHER, "created_at": now},
            {"token": _INVITE_RILEY, "created_at": now},
        ],
    )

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
                "id": "PERSONA-7701",
                "invite_token": _INVITE_JAMIE,
                "label": "Jamie",
                "patient_id": _PAT_JAMIE,
            },
            {
                "id": "PERSONA-9002",
                "invite_token": _INVITE_OTHER,
                "label": "Other",
                "patient_id": _PAT_OTHER,
            },
            {
                "id": "PERSONA-7705",
                "invite_token": _INVITE_RILEY,
                "label": "Riley",
                "patient_id": _PAT_RILEY,
            },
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
                "patient_id": _PAT_JAMIE,
                "occurred_at": now - dt.timedelta(days=30),
                "source": "clinical-record",
                "summary": "Jamie: routine bloodwork within normal limits.",
                "question": None,
                "answer": None,
                "is_red_flag": False,
            }
        ],
    )

    intake_responses = sa.table(
        "intake_responses",
        sa.column("id", sa.String),
        sa.column("patient_id", sa.String),
        sa.column("stiffness", sa.Text),
        sa.column("night_pain", sa.Text),
        sa.column("nsaid_response", sa.Text),
        sa.column("family_history", sa.Text),
        sa.column("body_map", sa.Text),
        sa.column("created_at", sa.DateTime),
    )
    bind.execute(
        intake_responses.insert(),
        [
            {
                "id": str(uuid4()),
                "patient_id": _PAT_JAMIE,
                "stiffness": "More than 30 minutes in the morning",
                "night_pain": "Yes, wakes at night",
                "nsaid_response": "Improves with NSAIDs",
                "family_history": "Father has ankylosing spondylitis",
                "body_map": "Lower back and hips marked",
                "created_at": now,
            }
        ],
    )

    share_links = sa.table(
        "share_links",
        sa.column("token", sa.String),
        sa.column("patient_id", sa.String),
        sa.column("invite_token", sa.String),
        sa.column("created_at", sa.DateTime),
    )
    bind.execute(
        share_links.insert(),
        [
            {
                "token": _SHARE_TOKEN_JAMIE,
                "patient_id": _PAT_JAMIE,
                "invite_token": _INVITE_JAMIE,
                "created_at": now,
            }
        ],
    )


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(sa.text(f"DELETE FROM share_links WHERE token = '{_SHARE_TOKEN_JAMIE}'"))
    bind.execute(sa.text(f"DELETE FROM intake_responses WHERE patient_id = '{_PAT_JAMIE}'"))
    bind.execute(sa.text(f"DELETE FROM timeline_items WHERE patient_id = '{_PAT_JAMIE}'"))
    bind.execute(
        sa.text("DELETE FROM personas WHERE id IN ('PERSONA-7701', 'PERSONA-9002', 'PERSONA-7705')")
    )
    bind.execute(
        sa.text(
            f"DELETE FROM invite_links WHERE token IN "
            f"('{_INVITE_JAMIE}', '{_INVITE_OTHER}', '{_INVITE_RILEY}')"
        )
    )
    bind.execute(
        sa.text(
            f"DELETE FROM patients WHERE id IN ('{_PAT_JAMIE}', '{_PAT_OTHER}', '{_PAT_RILEY}')"
        )
    )
