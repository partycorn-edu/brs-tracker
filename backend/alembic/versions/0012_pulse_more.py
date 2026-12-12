"""пульс: ссылки на СДО, текущий контроль и список дисциплин

Revision ID: 0012
Revises: 0011
"""
from alembic import op
import sqlalchemy as sa

revision = "0012"
down_revision = "0011"
branch_labels = depends_on = None


def upgrade() -> None:
    op.add_column("subjects", sa.Column("pulse_ctl", sa.Float(), nullable=True))
    op.add_column("subjects", sa.Column("pulse_url", sa.Text(), nullable=False, server_default=""))
    op.add_column("kms", sa.Column("pulse_url", sa.Text(), nullable=False, server_default=""))
    op.add_column("pulse_accounts", sa.Column("links", sa.Text(), nullable=False, server_default=""))
    op.add_column("pulse_accounts", sa.Column("last_seen", sa.Text(), nullable=False, server_default=""))


def downgrade() -> None:
    op.drop_column("pulse_accounts", "last_seen")
    op.drop_column("pulse_accounts", "links")
    op.drop_column("kms", "pulse_url")
    op.drop_column("subjects", "pulse_url")
    op.drop_column("subjects", "pulse_ctl")
