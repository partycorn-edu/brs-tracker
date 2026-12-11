"""можно переписать и тихая дисциплина

Revision ID: 0010
Revises: 0009
"""
from alembic import op
import sqlalchemy as sa

revision = "0010"
down_revision = "0009"
branch_labels = depends_on = None


def upgrade() -> None:
    op.add_column("kms", sa.Column("retake", sa.Boolean(), nullable=False, server_default="0"))
    op.add_column("subjects", sa.Column("muted", sa.Boolean(), nullable=False, server_default="0"))


def downgrade() -> None:
    op.drop_column("subjects", "muted")
    op.drop_column("kms", "retake")
