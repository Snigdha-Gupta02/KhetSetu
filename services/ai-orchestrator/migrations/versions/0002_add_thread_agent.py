"""Remember which agent a conversation is with.

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

SCHEMA = "ai"
AGENTS = ("SUPERVISOR", "DATA_ENTRY", "CHATBOT", "BALANCE_SHEET", "SCHEME")


def upgrade() -> None:
    """Add the column."""
    op.add_column(
        "chat_threads",
        sa.Column("agent", sa.Enum(*AGENTS, native_enum=False, length=24), nullable=True),
        schema=SCHEMA,
    )


def downgrade() -> None:
    """Drop the column."""
    op.drop_column("chat_threads", "agent", schema=SCHEMA)
