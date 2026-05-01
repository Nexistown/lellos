"""create payments

Revision ID: 0005
Revises: 0004
Create Date: 2026-05-01

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "payments",
        sa.Column("id", mysql.BIGINT(unsigned=True), autoincrement=True, primary_key=True),
        sa.Column("order_id", mysql.BIGINT(unsigned=True), nullable=False),
        sa.Column("provider", sa.String(20), nullable=False, server_default="mercadopago"),
        sa.Column("external_id", sa.String(80), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "pending",
                "approved",
                "rejected",
                "refunded",
                "cancelled",
                name="payment_status",
            ),
            nullable=False,
        ),
        sa.Column("amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("paid_at", mysql.DATETIME(), nullable=True),
        sa.Column("raw_payload", sa.JSON, nullable=True),
        sa.Column(
            "created_at",
            mysql.DATETIME(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], name="fk_payments_order"),
        sa.UniqueConstraint("provider", "external_id", name="uk_payments_external"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
    )
    op.create_index("idx_payments_order", "payments", ["order_id"])


def downgrade() -> None:
    op.drop_index("idx_payments_order", table_name="payments")
    op.drop_table("payments")
