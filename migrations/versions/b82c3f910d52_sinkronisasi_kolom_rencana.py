"""Sinkronisasi kolom rencana dan flag submission pada daily_reports

Revision ID: b82c3f910d52
Revises: a461b23f6841
Create Date: 2026-10-20 12:12:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b82c3f910d52'
down_revision = 'a461b23f6841'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_cols = [c['name'] for c in inspector.get_columns('daily_reports')]

    new_cols = [
        ('plan_booking_kum_amount', sa.Column('plan_booking_kum_amount', sa.Integer(), nullable=False, server_default='0')),
        ('plan_booking_kur_amount', sa.Column('plan_booking_kur_amount', sa.Integer(), nullable=False, server_default='0')),
        ('plan_booking_blended_amount', sa.Column('plan_booking_blended_amount', sa.Integer(), nullable=False, server_default='0')),
        ('plan_collection_kum_amount', sa.Column('plan_collection_kum_amount', sa.Integer(), nullable=False, server_default='0')),
        ('plan_collection_kur_amount', sa.Column('plan_collection_kur_amount', sa.Integer(), nullable=False, server_default='0')),
        ('plan_collection_blended_amount', sa.Column('plan_collection_blended_amount', sa.Integer(), nullable=False, server_default='0')),
        ('plan_restru_accounts', sa.Column('plan_restru_accounts', sa.Integer(), nullable=True)),
        ('plan_restru_bade', sa.Column('plan_restru_bade', sa.Integer(), nullable=True)),
        ('plan_restru_notes', sa.Column('plan_restru_notes', sa.Text(), nullable=True)),
        ('has_plan_submitted', sa.Column('has_plan_submitted', sa.Boolean(), nullable=False, server_default='0')),
        ('has_real_submitted', sa.Column('has_real_submitted', sa.Boolean(), nullable=False, server_default='0')),
    ]

    with op.batch_alter_table('daily_reports', schema=None) as batch_op:
        for col_name, col_obj in new_cols:
            if col_name not in existing_cols:
                batch_op.add_column(col_obj)


def downgrade():
    with op.batch_alter_table('daily_reports', schema=None) as batch_op:
        batch_op.drop_column('has_real_submitted')
        batch_op.drop_column('has_plan_submitted')
        batch_op.drop_column('plan_restru_notes')
        batch_op.drop_column('plan_restru_bade')
        batch_op.drop_column('plan_restru_accounts')
        batch_op.drop_column('plan_collection_blended_amount')
        batch_op.drop_column('plan_collection_kur_amount')
        batch_op.drop_column('plan_collection_kum_amount')
        batch_op.drop_column('plan_booking_blended_amount')
        batch_op.drop_column('plan_booking_kur_amount')
        batch_op.drop_column('plan_booking_kum_amount')
