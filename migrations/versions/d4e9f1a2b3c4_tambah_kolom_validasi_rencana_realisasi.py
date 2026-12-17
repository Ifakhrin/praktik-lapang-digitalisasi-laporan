"""tambah kolom validasi rencana dan realisasi terpisah

Revision ID: d4e9f1a2b3c4
Revises: c93d4e821f63
Create Date: 2026-10-20 20:57:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = 'd4e9f1a2b3c4'
down_revision = 'c93d4e821f63'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('daily_reports', schema=None) as batch_op:
        batch_op.add_column(sa.Column('plan_validation_status', sa.String(length=20), nullable=False, server_default='pending'))
        batch_op.add_column(sa.Column('plan_submitted_by', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('plan_submitted_at', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('plan_validated_by', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('plan_validated_at', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('plan_validation_note', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('real_validation_status', sa.String(length=20), nullable=False, server_default='pending'))
        batch_op.add_column(sa.Column('real_submitted_by', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('real_submitted_at', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('real_validated_by', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('real_validated_at', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('real_validation_note', sa.Text(), nullable=True))
        batch_op.create_foreign_key('fk_dr_plan_submitted_by', 'users', ['plan_submitted_by'], ['id'])
        batch_op.create_foreign_key('fk_dr_plan_validated_by', 'users', ['plan_validated_by'], ['id'])
        batch_op.create_foreign_key('fk_dr_real_submitted_by', 'users', ['real_submitted_by'], ['id'])
        batch_op.create_foreign_key('fk_dr_real_validated_by', 'users', ['real_validated_by'], ['id'])


def downgrade():
    with op.batch_alter_table('daily_reports', schema=None) as batch_op:
        batch_op.drop_constraint('fk_dr_plan_submitted_by', type_='foreignkey')
        batch_op.drop_constraint('fk_dr_plan_validated_by', type_='foreignkey')
        batch_op.drop_constraint('fk_dr_real_submitted_by', type_='foreignkey')
        batch_op.drop_constraint('fk_dr_real_validated_by', type_='foreignkey')
        batch_op.drop_column('real_validation_note')
        batch_op.drop_column('real_validated_at')
        batch_op.drop_column('real_validated_by')
        batch_op.drop_column('real_submitted_at')
        batch_op.drop_column('real_submitted_by')
        batch_op.drop_column('real_validation_status')
        batch_op.drop_column('plan_validation_note')
        batch_op.drop_column('plan_validated_at')
        batch_op.drop_column('plan_validated_by')
        batch_op.drop_column('plan_submitted_at')
        batch_op.drop_column('plan_submitted_by')
        batch_op.drop_column('plan_validation_status')
