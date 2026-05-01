"""create orders

Revision ID: 0003
Revises: 0002
Create Date: 2026-05-01

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "orders",
        sa.Column("id", mysql.BIGINT(unsigned=True), autoincrement=True, primary_key=True),
        sa.Column("customer_id", mysql.BIGINT(unsigned=True), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "aguardando",
                "pago",
                "preparo",
                "entrega",
                "entregue",
                "cancelado",
                name="order_status",
            ),
            nullable=False,
            server_default="aguardando",
        ),
        sa.Column("subtotal", sa.Numeric(10, 2), nullable=False),
        sa.Column("delivery_fee", sa.Numeric(8, 2), nullable=False, server_default="0"),
        sa.Column("total", sa.Numeric(10, 2), nullable=False),
        sa.Column("mp_preference_id", sa.String(80), nullable=True),
        sa.Column("mp_init_point", sa.String(500), nullable=True),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column(
            "created_at",
            mysql.DATETIME(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            mysql.DATETIME(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
        ),
        sa.ForeignKeyConstraint(["customer_id"], ["customers.id"], name="fk_orders_customer"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
    )
    op.create_index("idx_orders_status_created", "orders", ["status", "created_at"])
    op.create_index("idx_orders_customer", "orders", ["customer_id"])


def downgrade() -> None:
    op.drop_index("idx_orders_customer", table_name="orders")
    op.drop_index("idx_orders_status_created", table_name="orders")
    op.drop_table("orders")
