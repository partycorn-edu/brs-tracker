"""достижения на аккаунте

Revision ID: 0008
Revises: 0007
"""
from alembic import op
import sqlalchemy as sa

revision = "0008"
down_revision = "0007"
branch_labels = depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("party", sa.Text(), nullable=False, server_default=""))


def downgrade() -> None:
    op.drop_column("users", "party")
