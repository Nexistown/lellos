"""create order items

Revision ID: 0004
Revises: 0003
Create Date: 2026-05-01

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "order_items",
        sa.Column("id", mysql.BIGINT(unsigned=True), autoincrement=True, primary_key=True),
        sa.Column("order_id", mysql.BIGINT(unsigned=True), nullable=False),
        sa.Column("product_id", mysql.BIGINT(unsigned=True), nullable=True),
        sa.Column("product_name", sa.String(120), nullable=False),
        sa.Column("product_image_key", sa.String(60), nullable=True),
        sa.Column("size_key", sa.String(4), nullable=True),
        sa.Column("size_label", sa.String(20), nullable=True),
        sa.Column("half_product_id", mysql.BIGINT(unsigned=True), nullable=True),
        sa.Column("half_product_name", sa.String(120), nullable=True),
        sa.Column("unit_price", sa.Numeric(8, 2), nullable=False),
        sa.Column("qty", mysql.INTEGER(unsigned=True), nullable=False),
        sa.Column("subtotal", sa.Numeric(10, 2), nullable=False),
        sa.ForeignKeyConstraint(
            ["order_id"], ["orders.id"], ondelete="CASCADE", name="fk_order_items_order"
        ),
        sa.ForeignKeyConstraint(
            ["product_id"], ["products.id"], ondelete="SET NULL", name="fk_order_items_product"
        ),
        sa.ForeignKeyConstraint(
            ["half_product_id"],
            ["products.id"],
            ondelete="SET NULL",
            name="fk_order_items_half_product",
        ),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
    )
    op.create_index("idx_order_items_order", "order_items", ["order_id"])


def downgrade() -> None:
    op.drop_index("idx_order_items_order", table_name="order_items")
    op.drop_table("order_items")
