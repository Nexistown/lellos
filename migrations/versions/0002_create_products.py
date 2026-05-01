"""create products

Revision ID: 0002
Revises: 0001
Create Date: 2026-05-01

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "products",
        sa.Column("id", mysql.BIGINT(unsigned=True), autoincrement=True, primary_key=True),
        sa.Column("category_id", mysql.BIGINT(unsigned=True), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("description", sa.String(255), nullable=True),
        sa.Column("image_key", sa.String(60), nullable=True),
        sa.Column("image_url", sa.String(255), nullable=True),
        sa.Column("unit_price", sa.Numeric(8, 2), nullable=True),
        sa.Column("base_price", sa.Numeric(8, 2), nullable=True),
        sa.Column("popular", mysql.TINYINT(1), nullable=False, server_default="0"),
        sa.Column("active", mysql.TINYINT(1), nullable=False, server_default="1"),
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
        sa.ForeignKeyConstraint(["category_id"], ["categories.id"], name="fk_products_category"),
        sa.CheckConstraint(
            "(unit_price IS NOT NULL) XOR (base_price IS NOT NULL)",
            name="ck_products_price_xor",
        ),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
    )
    op.create_index("idx_products_category_active", "products", ["category_id", "active"])


def downgrade() -> None:
    op.drop_index("idx_products_category_active", table_name="products")
    op.drop_table("products")
