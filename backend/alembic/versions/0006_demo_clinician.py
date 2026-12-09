"""Demo clinician account (US-030, AC-069).

Revision ID: 0006
Revises: 0005

Seeds the demo clinician account the setup guide documents, demo@quorq.ai, so a backend
brought up by following the documentation already has it and answers a real
POST /auth/login for it (AC-069, TC-031): this does not depend on SMOKE_TEST_EMAIL and
SMOKE_TEST_PASSWORD being set to this pair, only on the migrations having run, which the
documented setup (and the app's own startup, app/main.py) always does. Skipped when a
user with this email already exists, so it never overwrites one an operator made first.
"""

from uuid import uuid4

import bcrypt
import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | None = None
depends_on: str | None = None

_DEMO_EMAIL = "demo@quorq.ai"
_DEMO_ROLE = "user"


def upgrade() -> None:
    bind = op.get_bind()
    existing = bind.execute(
        sa.text("SELECT 1 FROM users WHERE email = :email"), {"email": _DEMO_EMAIL}
    ).first()
    if existing is not None:
        return

    users = sa.table(
        "users",
        sa.column("id", sa.String),
        sa.column("email", sa.String),
        sa.column("password_hash", sa.String),
        sa.column("role", sa.String),
        sa.column("active", sa.Boolean),
    )
    demo_pw = "Demo123!"
    hashed = bcrypt.hashpw(demo_pw.encode(), bcrypt.gensalt()).decode()
    bind.execute(
        users.insert(),
        [
            {
                "id": str(uuid4()),
                "email": _DEMO_EMAIL,
                "password_hash": hashed,
                "role": _DEMO_ROLE,
                "active": True,
            }
        ],
    )


def downgrade() -> None:
    op.execute(sa.text(f"DELETE FROM users WHERE email = '{_DEMO_EMAIL}'"))
