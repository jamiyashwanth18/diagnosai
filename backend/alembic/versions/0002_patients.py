"""Patients, their timeline, scores, decisions and session revocation (US-029).

Revision ID: 0002
Revises: 0001

Seeds the two patients the documented REST endpoints are proved against: PT-5001, with
an existing merged clinical timeline carrying enough red-flag findings to score High, and
PT-6002, ingested but marked as insufficient history so the worklist keeps it apart.
"""

import datetime as dt
from uuid import uuid4

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | None = None
depends_on: str | None = None

_PT_5001 = "PT-5001"
_PT_6002 = "PT-6002"


def upgrade() -> None:
    op.create_table(
        "user_sessions",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("jti", sa.String(36), nullable=False, unique=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("revoked", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
    )
    op.create_table(
        "patients",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("history_status", sa.String(20), nullable=False, server_default="sufficient"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_table(
        "timeline_items",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("patient_id", sa.String(36), sa.ForeignKey("patients.id"), nullable=False),
        sa.Column("occurred_at", sa.DateTime(), nullable=False),
        sa.Column("source", sa.String(30), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("question", sa.Text(), nullable=True),
        sa.Column("answer", sa.Text(), nullable=True),
        sa.Column("is_red_flag", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_table(
        "scores",
        sa.Column("patient_id", sa.String(36), sa.ForeignKey("patients.id"), primary_key=True),
        sa.Column("tier", sa.String(20), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("top_evidence", sa.JSON(), nullable=False),
        sa.Column("suggested_workup", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_table(
        "decisions",
        sa.Column("patient_id", sa.String(36), sa.ForeignKey("patients.id"), primary_key=True),
        sa.Column("decision", sa.String(30), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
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
            {"id": _PT_5001, "history_status": "sufficient", "created_at": now},
            {"id": _PT_6002, "history_status": "insufficient", "created_at": now},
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
    pt_5001_history = [
        {
            "summary": "Chronic low back pain lasting more than three months, onset before age 45.",
            "is_red_flag": True,
            "days_ago": 420,
        },
        {
            "summary": "Morning stiffness lasting over 30 minutes, improves with exercise.",
            "is_red_flag": True,
            "days_ago": 380,
        },
        {
            "summary": "Elevated CRP on routine labs.",
            "is_red_flag": True,
            "days_ago": 300,
        },
        {
            "summary": "Family history of ankylosing spondylitis in a first-degree relative.",
            "is_red_flag": True,
            "days_ago": 250,
        },
        {
            "summary": "Seen for a routine annual physical, no new complaints.",
            "is_red_flag": False,
            "days_ago": 200,
        },
    ]
    bind.execute(
        timeline_items.insert(),
        [
            {
                "id": str(uuid4()),
                "patient_id": _PT_5001,
                "occurred_at": now - dt.timedelta(days=entry["days_ago"]),
                "source": "clinical-record",
                "summary": entry["summary"],
                "question": None,
                "answer": None,
                "is_red_flag": entry["is_red_flag"],
            }
            for entry in pt_5001_history
        ],
    )
    bind.execute(
        timeline_items.insert(),
        [
            {
                "id": str(uuid4()),
                "patient_id": _PT_6002,
                "occurred_at": now - dt.timedelta(days=30),
                "source": "clinical-record",
                "summary": "Single intake visit; prior records not yet available.",
                "question": None,
                "answer": None,
                "is_red_flag": False,
            }
        ],
    )


def downgrade() -> None:
    op.drop_table("decisions")
    op.drop_table("scores")
    op.drop_table("timeline_items")
    op.drop_table("patients")
    op.drop_table("user_sessions")
