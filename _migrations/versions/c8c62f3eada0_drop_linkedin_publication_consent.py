"""drop linkedin_publication_consent

Matomo opt-out is handled by the Matomo JS tracker in the browser (opt-out cookie), not stored per user.

Revision ID: c8c62f3eada0
Revises: f1a2b3c4d5e6
Create Date: 2026-12-02 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c8c62f3eada0'
down_revision = 'f1a2b3c4d5e6'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('sc3_user_model', schema=None) as batch_op:
        batch_op.drop_column('linkedin_publication_consent')


def downgrade():
    with op.batch_alter_table('sc3_user_model', schema=None) as batch_op:
        batch_op.add_column(sa.Column('linkedin_publication_consent', sa.Boolean(), nullable=False, server_default=sa.false()))
