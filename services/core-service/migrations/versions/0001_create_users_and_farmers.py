"""Create users and farmers.

Revision ID: 0001
Revises:
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

SCHEMA = "core"


def _record_columns() -> list[sa.Column]:
    return [
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_by", UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("voided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("void_reason", sa.String(255), nullable=True),
    ]


def _login_guard_columns() -> list[sa.Column]:
    return [
        sa.Column("failed_login_count", sa.Integer, server_default="0", nullable=False),
        sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True),
    ]


def _enum(name: str, *values: str) -> sa.Enum:
    return sa.Enum(*values, name=name, native_enum=False, length=16)


def upgrade() -> None:
    """Create the tables."""
    op.create_table(
        "users",
        *_record_columns(),
        *_login_guard_columns(),
        sa.Column("username", sa.String(50), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", _enum("role", "ADMIN", "AGENT", "FARMER"), nullable=False),
        schema=SCHEMA,
    )
    op.create_table(
        "farmers",
        *_record_columns(),
        *_login_guard_columns(),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("phone", sa.String(10), nullable=False, unique=True),
        sa.Column("pin_hash", sa.String(255), nullable=False),
        sa.Column("village", sa.String(100), nullable=False),
        sa.Column("district", sa.String(100), nullable=False),
        sa.Column("state", sa.String(100), nullable=False),
        sa.Column("language", _enum("language", "EN", "HI"), nullable=False),
        sa.Column("age", sa.Integer, nullable=False),
        sa.Column("gender", _enum("gender", "MALE", "FEMALE", "OTHER"), nullable=False),
        sa.Column(
            "social_category",
            _enum("socialcategory", "GENERAL", "OBC", "SC", "ST"),
            nullable=False,
        ),
        sa.Column(
            "land_ownership",
            _enum("landownership", "OWNED", "LEASED", "SHARECROPPER"),
            nullable=False,
        ),
        sa.Column("total_land_acres", sa.Numeric(12, 2), nullable=False),
        sa.Column("annual_income", sa.Numeric(12, 2), nullable=True),
        sa.Column(
            "agent_id", UUID(as_uuid=True), sa.ForeignKey(f"{SCHEMA}.users.id"), nullable=False
        ),
        schema=SCHEMA,
    )
    op.create_index("ix_farmers_agent_id", "farmers", ["agent_id"], schema=SCHEMA)


def downgrade() -> None:
    """Drop the tables."""
    op.drop_index("ix_farmers_agent_id", table_name="farmers", schema=SCHEMA)
    op.drop_table("farmers", schema=SCHEMA)
    op.drop_table("users", schema=SCHEMA)
