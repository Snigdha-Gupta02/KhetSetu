"""Create crops, season calendar, fields, crop cycles and expenses.

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

SCHEMA = "core"
IS_ACTIVE = sa.text("voided_at IS NULL")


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


def _enum(*values: str) -> sa.Enum:
    return sa.Enum(*values, native_enum=False, length=16)


def _foreign_key(column: str, table: str, nullable: bool = False) -> sa.Column:
    return sa.Column(
        column, UUID(as_uuid=True), sa.ForeignKey(f"{SCHEMA}.{table}.id"), nullable=nullable
    )


SEASONS = ("KHARIF", "RABI", "ZAID")
SOILS = ("SANDY", "LOAMY", "CLAY", "SILT", "BLACK", "RED", "ALLUVIAL", "OTHER")
IRRIGATIONS = ("RAINFED", "CANAL", "BOREWELL", "WELL", "TANK", "DRIP", "OTHER")
CATEGORIES = ("SEED", "FERTILISER", "PESTICIDE", "LABOUR", "MACHINERY", "IRRIGATION", "OTHER")


def _create_master_tables() -> None:
    op.create_table(
        "crops",
        *_record_columns(),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("family", sa.String(100), nullable=False),
        sa.Column("suitable_seasons", sa.ARRAY(sa.String(16)), nullable=False),
        sa.Column("suitable_soils", sa.ARRAY(sa.String(16)), nullable=False),
        sa.Column("water_need", _enum("LOW", "MEDIUM", "HIGH"), nullable=False),
        sa.Column("duration_days", sa.Integer, nullable=False),
        schema=SCHEMA,
    )
    op.create_index(
        "uq_crops_name", "crops", ["name"], unique=True, schema=SCHEMA, postgresql_where=IS_ACTIVE
    )
    op.create_table(
        "season_calendar",
        *_record_columns(),
        sa.Column("name", _enum(*SEASONS), nullable=False),
        sa.Column("year", sa.Integer, nullable=False),
        sa.Column("start_date", sa.Date, nullable=False),
        sa.Column("end_date", sa.Date, nullable=False),
        schema=SCHEMA,
    )
    op.create_index(
        "uq_season_calendar_name_year",
        "season_calendar",
        ["name", "year"],
        unique=True,
        schema=SCHEMA,
        postgresql_where=IS_ACTIVE,
    )


def _create_field_tables() -> None:
    op.create_table(
        "fields",
        *_record_columns(),
        _foreign_key("farmer_id", "farmers"),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("area_acres", sa.Numeric(12, 2), nullable=False),
        sa.Column("soil", _enum(*SOILS), nullable=False),
        sa.Column("irrigation", _enum(*IRRIGATIONS), nullable=False),
        schema=SCHEMA,
    )
    op.create_index("ix_fields_farmer_id", "fields", ["farmer_id"], schema=SCHEMA)
    op.create_index(
        "uq_fields_farmer_name",
        "fields",
        ["farmer_id", "name"],
        unique=True,
        schema=SCHEMA,
        postgresql_where=IS_ACTIVE,
    )


def _create_cycle_and_expense_tables() -> None:
    op.create_table(
        "crop_cycles",
        *_record_columns(),
        _foreign_key("field_id", "fields"),
        _foreign_key("crop_id", "crops"),
        sa.Column("season", _enum(*SEASONS), nullable=False),
        sa.Column("year", sa.Integer, nullable=False),
        sa.Column("sowing_date", sa.Date, nullable=False),
        sa.Column("area_acres", sa.Numeric(12, 2), nullable=False),
        sa.Column("status", _enum("ACTIVE", "COMPLETED"), nullable=False),
        schema=SCHEMA,
    )
    op.create_index("ix_crop_cycles_field_id", "crop_cycles", ["field_id"], schema=SCHEMA)
    op.create_table(
        "expenses",
        *_record_columns(),
        _foreign_key("farmer_id", "farmers"),
        _foreign_key("field_id", "fields", nullable=True),
        _foreign_key("cycle_id", "crop_cycles", nullable=True),
        sa.Column("category", _enum(*CATEGORIES), nullable=False),
        sa.Column("item", sa.String(120), nullable=False),
        sa.Column("quantity", sa.Numeric(14, 3), nullable=True),
        sa.Column("unit", sa.String(20), nullable=True),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("date", sa.Date, nullable=False),
        schema=SCHEMA,
    )
    for column in ("farmer_id", "field_id", "cycle_id"):
        op.create_index(f"ix_expenses_{column}", "expenses", [column], schema=SCHEMA)
    op.create_index(
        "ix_expenses_farmer_category_amount_date",
        "expenses",
        ["farmer_id", "category", "amount", "date"],
        schema=SCHEMA,
    )


def upgrade() -> None:
    """Create the tables."""
    _create_master_tables()
    _create_field_tables()
    _create_cycle_and_expense_tables()


def downgrade() -> None:
    """Drop the tables."""
    for table in ("expenses", "crop_cycles", "fields", "season_calendar", "crops"):
        op.drop_table(table, schema=SCHEMA)
