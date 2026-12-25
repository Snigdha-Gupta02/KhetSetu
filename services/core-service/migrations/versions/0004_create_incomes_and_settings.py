"""Create incomes and application settings.

Revision ID: 0004
Revises: 0003
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

SCHEMA = "core"


def _reference(column: str, table: str, nullable: bool) -> sa.Column:
    return sa.Column(
        column, UUID(as_uuid=True), sa.ForeignKey(f"{SCHEMA}.{table}.id"), nullable=nullable
    )


def upgrade() -> None:
    """Create the tables."""
    op.create_table(
        "incomes",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_by", UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("voided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("void_reason", sa.String(255), nullable=True),
        _reference("farmer_id", "farmers", nullable=False),
        _reference("cycle_id", "crop_cycles", nullable=True),
        _reference("crop_id", "crops", nullable=True),
        sa.Column(
            "type",
            sa.Enum("SALE", "SUBSIDY", "OTHER", native_enum=False, length=16),
            nullable=False,
        ),
        sa.Column("quantity", sa.Numeric(14, 3), nullable=True),
        sa.Column("unit", sa.String(20), nullable=True),
        sa.Column("price", sa.Numeric(14, 2), nullable=True),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("buyer", sa.String(100), nullable=True),
        sa.Column("date", sa.Date, nullable=False),
        schema=SCHEMA,
    )
    op.create_index("ix_incomes_farmer_id", "incomes", ["farmer_id"], schema=SCHEMA)
    op.create_index("ix_incomes_cycle_id", "incomes", ["cycle_id"], schema=SCHEMA)
    op.create_table(
        "app_settings",
        sa.Column("key", sa.String(64), primary_key=True),
        sa.Column("value", sa.String(64), nullable=False),
        sa.Column("updated_by", UUID(as_uuid=True), nullable=True),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        schema=SCHEMA,
    )


def downgrade() -> None:
    """Drop the tables."""
    op.drop_table("app_settings", schema=SCHEMA)
    op.drop_table("incomes", schema=SCHEMA)
