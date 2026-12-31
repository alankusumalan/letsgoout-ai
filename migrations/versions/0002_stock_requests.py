"""Add stock change approval workflow.

Revision ID: 0002_stock_requests
Revises: 0001_inventory_audit
"""
from alembic import op
import sqlalchemy as sa

revision = '0002_stock_requests'
down_revision = '0001_inventory_audit'
branch_labels = None
depends_on = None


def upgrade():
    conn = op.get_bind()
    if 'stock_requests' in sa.inspect(conn).get_table_names():
        return
    op.create_table(
        'stock_requests',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('sku', sa.String(32), sa.ForeignKey('products.sku'), nullable=False),
        sa.Column('requested_quantity', sa.Integer(), nullable=False),
        sa.Column('expected_version', sa.Integer(), nullable=False),
        sa.Column('reason', sa.String(200), nullable=False),
        sa.Column('status', sa.String(16), nullable=False),
        sa.Column('requested_by', sa.String(40), nullable=False),
        sa.Column('reviewed_by', sa.String(40), nullable=True),
        sa.Column('review_note', sa.String(200), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index('ix_stock_requests_sku', 'stock_requests', ['sku'])


def downgrade():
    op.drop_index('ix_stock_requests_sku', table_name='stock_requests')
    op.drop_table('stock_requests')
