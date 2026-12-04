"""Add platform operator credentials, account state and audit history."""
from alembic import op
import sqlalchemy as sa

revision = '20261203_01'
down_revision = '20261127_01'
branch_labels = None
depends_on = None


def upgrade():
    inspector = sa.inspect(op.get_bind())
    columns = {c['name'] for c in inspector.get_columns('users')}
    if 'account_status' not in columns:
        op.add_column('users', sa.Column('account_status', sa.String(16), nullable=False, server_default='active'))
    if 'auth_version' not in columns:
        op.add_column('users', sa.Column('auth_version', sa.Integer(), nullable=False, server_default='0'))
    if not inspector.has_table('platform_operators'):
        op.create_table('platform_operators', sa.Column('id', sa.Integer(), primary_key=True),
                        sa.Column('account', sa.String(64), nullable=False, unique=True),
                        sa.Column('password_hash', sa.String(255), nullable=False))
    if not inspector.has_table('platform_operator_sessions'):
        op.create_table('platform_operator_sessions', sa.Column('digest', sa.String(64), primary_key=True),
                        sa.Column('operator_id', sa.Integer(), sa.ForeignKey('platform_operators.id'), nullable=False),
                        sa.Column('csrf', sa.String(64), nullable=False),
                        sa.Column('expires_at', sa.DateTime(), nullable=False))
    if not inspector.has_table('platform_account_events'):
        op.create_table('platform_account_events', sa.Column('id', sa.Integer(), primary_key=True),
                        sa.Column('created_at', sa.DateTime(), nullable=False, index=True),
                        sa.Column('actor', sa.String(100), nullable=False),
                        sa.Column('action', sa.String(32), nullable=False, index=True),
                        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), index=True),
                        sa.Column('tenant_id', sa.Integer(), sa.ForeignKey('tenants.id')),
                        sa.Column('before', sa.String(128)), sa.Column('after', sa.String(128)))


def downgrade():
    for name in ('platform_operator_sessions', 'platform_account_events', 'platform_operators'):
        op.drop_table(name)
    op.drop_column('users', 'auth_version')
    op.drop_column('users', 'account_status')
