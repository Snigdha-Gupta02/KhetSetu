"""Keep the conversation history of each person.

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

SCHEMA = "ai"


def upgrade() -> None:
    """Create the table."""
    op.create_table(
        "chat_messages",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("actor_id", UUID(as_uuid=True), nullable=False),
        sa.Column("thread_id", UUID(as_uuid=True), nullable=False),
        sa.Column(
            "role", sa.Enum("USER", "ASSISTANT", native_enum=False, length=24), nullable=False
        ),
        sa.Column("agent", sa.String(32), nullable=True),
        sa.Column("text", sa.Text, nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        schema=SCHEMA,
    )
    op.create_index("ix_chat_messages_actor_id", "chat_messages", ["actor_id"], schema=SCHEMA)


def downgrade() -> None:
    """Drop the table."""
    op.drop_table("chat_messages", schema=SCHEMA)
