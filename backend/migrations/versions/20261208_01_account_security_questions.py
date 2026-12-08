"""Store security question credentials for account recovery."""
from alembic import op
import sqlalchemy as sa


revision = '20261208_01'
down_revision = '20261203_01'
branch_labels = None
depends_on = None


def upgrade():
    inspector = sa.inspect(op.get_bind())
    columns = {column['name'] for column in inspector.get_columns('users')}
    if 'security_question' not in columns:
        op.add_column('users', sa.Column('security_question', sa.String(64), nullable=True))
    if 'security_answer_hash' not in columns:
        op.add_column('users', sa.Column('security_answer_hash', sa.String(255), nullable=True))


def downgrade():
    inspector = sa.inspect(op.get_bind())
    columns = {column['name'] for column in inspector.get_columns('users')}
    if 'security_answer_hash' in columns:
        op.drop_column('users', 'security_answer_hash')
    if 'security_question' in columns:
        op.drop_column('users', 'security_question')
