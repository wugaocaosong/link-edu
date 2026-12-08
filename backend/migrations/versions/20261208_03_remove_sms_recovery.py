"""Remove abandoned SMS challenge fields and keep security question recovery."""
from alembic import op
import sqlalchemy as sa


revision = '20261208_03'
down_revision = '20261208_02'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column['name'] for column in inspector.get_columns('users')}
    if 'security_question' not in columns:
        op.add_column('users', sa.Column('security_question', sa.String(64), nullable=True))
    if 'security_answer_hash' not in columns:
        op.add_column('users', sa.Column('security_answer_hash', sa.String(255), nullable=True))

    inspector = sa.inspect(bind)
    if inspector.has_table('auth_challenges'):
        op.drop_table('auth_challenges')
    inspector = sa.inspect(bind)
    indexes = {index['name'] for index in inspector.get_indexes('users')}
    if 'ix_users_phone' in indexes:
        op.drop_index('ix_users_phone', table_name='users')
    columns = {column['name'] for column in inspector.get_columns('users')}
    if 'phone_verified_at' in columns:
        op.drop_column('users', 'phone_verified_at')
    if 'phone' in columns:
        op.drop_column('users', 'phone')


def downgrade():
    pass
