"""Create conversations and agent logs.

Revision ID: 0001
Revises:
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

SCHEMA = "ai"
STATUSES = ("ASKING", "AWAITING_CONFIRMATION", "CONFIRMING", "CLOSED", "FAILED")


def _timestamp(name: str) -> sa.Column:
    return sa.Column(name, sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False)


def upgrade() -> None:
    """Create the tables."""
    op.create_table(
        "chat_threads",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("actor_id", UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.Enum(*STATUSES, native_enum=False, length=24), nullable=False),
        sa.Column("language", sa.Enum("EN", "HI", native_enum=False, length=24), nullable=False),
        sa.Column("transcript", JSONB, nullable=False),
        sa.Column("draft", JSONB, nullable=True),
        sa.Column("summary", sa.Text, nullable=True),
        _timestamp("created_at"),
        _timestamp("updated_at"),
        schema=SCHEMA,
    )
    op.create_table(
        "agent_logs",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("thread_id", UUID(as_uuid=True), nullable=False),
        sa.Column("actor_id", UUID(as_uuid=True), nullable=False),
        sa.Column("agent", sa.String(32), nullable=False),
        sa.Column("tools", JSONB, nullable=False),
        sa.Column("result", sa.String(255), nullable=False),
        sa.Column("source", sa.Enum("CHAT", "FORM", native_enum=False, length=24), nullable=False),
        sa.Column("request_id", sa.String(64), nullable=False),
        _timestamp("created_at"),
        schema=SCHEMA,
    )
    op.create_index("ix_agent_logs_thread_id", "agent_logs", ["thread_id"], schema=SCHEMA)


def downgrade() -> None:
    """Drop the tables."""
    op.drop_table("agent_logs", schema=SCHEMA)
    op.drop_table("chat_threads", schema=SCHEMA)
