"""Introduce stock versioning and immutable-looking demo audit records.

Revision ID: 0001_inventory_audit
Revises:

Compatible with an existing v0.4 products table OR an empty database.
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_inventory_audit"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    if "products" not in inspector.get_table_names():
        op.create_table(
            "products",
            sa.Column("sku", sa.String(32), primary_key=True),
            sa.Column("name", sa.String(180), nullable=False),
            sa.Column("category", sa.String(40), nullable=False),
            sa.Column("price", sa.Integer(), nullable=False),
            sa.Column("activities", sa.JSON(), nullable=False),
            sa.Column("features", sa.JSON(), nullable=False),
            sa.Column("note", sa.Text(), nullable=False),
            sa.Column("tags", sa.JSON(), nullable=False),
            sa.Column("capacity_liters", sa.Integer(), nullable=True),
            sa.Column("stock_quantity", sa.Integer(), nullable=False),
            sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        )
        op.create_index("ix_products_category", "products", ["category"])
    else:
        cols = {c["name"] for c in inspector.get_columns("products")}
        if "version" not in cols:
            op.add_column("products", sa.Column("version", sa.Integer(), nullable=False, server_default="1"))

    inspector = sa.inspect(conn)
    if "stock_audit" not in inspector.get_table_names():
        op.create_table(
            "stock_audit",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("sku", sa.String(32), sa.ForeignKey("products.sku"), nullable=False),
            sa.Column("previous_quantity", sa.Integer(), nullable=False),
            sa.Column("new_quantity", sa.Integer(), nullable=False),
            sa.Column("previous_version", sa.Integer(), nullable=False),
            sa.Column("new_version", sa.Integer(), nullable=False),
            sa.Column("reason", sa.String(200), nullable=False),
            sa.Column("actor", sa.String(40), nullable=False),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_stock_audit_sku", "stock_audit", ["sku"])


def downgrade() -> None:
    # A schema-only rollback removes the audit table (and its history).
    # Only run after a database backup.
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    if "stock_audit" in inspector.get_table_names():
        op.drop_index("ix_stock_audit_sku", table_name="stock_audit")
        op.drop_table("stock_audit")
    if "products" in sa.inspect(conn).get_table_names():
        cols = {c["name"] for c in sa.inspect(conn).get_columns("products")}
        if "version" in cols:
            op.drop_column("products", "version")
