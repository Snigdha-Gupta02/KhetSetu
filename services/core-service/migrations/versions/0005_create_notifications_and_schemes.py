"""Create notifications, schemes, scheme rules and scheme matches.

Revision ID: 0005
Revises: 0004
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import ARRAY, UUID

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

SCHEMA = "core"
TEXT_LIST = ARRAY(sa.String(255))


def _enum(*values: str) -> sa.Enum:
    return sa.Enum(*values, native_enum=False, length=16)


def _text_list(name: str) -> sa.Column:
    return sa.Column(name, TEXT_LIST, nullable=False, server_default="{}")


def _reference(column: str, table: str, **options: bool) -> sa.Column:
    return sa.Column(column, UUID(as_uuid=True), sa.ForeignKey(f"{SCHEMA}.{table}.id"), **options)


def _create_schemes() -> None:
    op.create_table(
        "schemes",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_by", UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("voided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("void_reason", sa.String(255), nullable=True),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("level", _enum("CENTRAL", "STATE"), nullable=False),
        sa.Column("state", sa.String(100), nullable=True),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("deadline", sa.Date, nullable=True),
        sa.Column("link", sa.String(300), nullable=True),
        sa.Column("source_text", sa.Text, nullable=False),
        sa.Column("status", _enum("DRAFT", "APPROVED", "CLOSED"), nullable=False),
        schema=SCHEMA,
    )
    op.create_table(
        "scheme_rules",
        _reference("scheme_id", "schemes", primary_key=True),
        _text_list("states"),
        sa.Column("min_land", sa.Numeric(12, 2), nullable=True),
        sa.Column("max_land", sa.Numeric(12, 2), nullable=True),
        _text_list("crops"),
        _text_list("categories"),
        _text_list("genders"),
        sa.Column("min_age", sa.Integer, nullable=True),
        sa.Column("max_age", sa.Integer, nullable=True),
        sa.Column("max_income", sa.Numeric(14, 2), nullable=True),
        _text_list("documents"),
        sa.Column("benefit", sa.String(500), nullable=False),
        schema=SCHEMA,
    )


def _create_matches_and_notifications() -> None:
    op.create_table(
        "scheme_matches",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        _reference("scheme_id", "schemes", nullable=False),
        _reference("farmer_id", "farmers", nullable=False),
        sa.Column("result", _enum("ELIGIBLE", "MAYBE", "NOT_ELIGIBLE"), nullable=False),
        _text_list("reasons"),
        _text_list("missing_fields"),
        sa.Column("response", _enum("APPLIED", "NOT_INTERESTED"), nullable=True),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("scheme_id", "farmer_id", name="uq_scheme_matches"),
        schema=SCHEMA,
    )
    op.create_index("ix_scheme_matches_scheme_id", "scheme_matches", ["scheme_id"], schema=SCHEMA)
    op.create_index("ix_scheme_matches_farmer_id", "scheme_matches", ["farmer_id"], schema=SCHEMA)
    op.create_table(
        "notifications",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("recipient_id", UUID(as_uuid=True), nullable=False),
        sa.Column("type", _enum("SEASON_REMINDER", "SCHEME_MATCH", "AGENT_TASK"), nullable=False),
        sa.Column("language", _enum("EN", "HI"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("body", sa.Text, nullable=False),
        sa.Column("event_key", sa.String(150), nullable=False),
        sa.Column("status", _enum("UNREAD", "READ"), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("recipient_id", "event_key", name="uq_notification_event"),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_notifications_recipient_id", "notifications", ["recipient_id"], schema=SCHEMA
    )


def upgrade() -> None:
    """Create the tables."""
    _create_schemes()
    _create_matches_and_notifications()


def downgrade() -> None:
    """Drop the tables."""
    for table in ("notifications", "scheme_matches", "scheme_rules", "schemes"):
        op.drop_table(table, schema=SCHEMA)
