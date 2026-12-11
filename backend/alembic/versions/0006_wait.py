"""зависшие проверки и предупреждение о завале

Revision ID: 0006
Revises: 0005
"""
from alembic import op
import sqlalchemy as sa

revision = "0006"
down_revision = "0005"
branch_labels = depends_on = None


def upgrade() -> None:
    op.add_column("kms", sa.Column("wait_since", sa.Date()))
    op.add_column("notif_prefs", sa.Column("wait_days", sa.Integer(), nullable=False, server_default="14"))
    op.add_column("notif_prefs", sa.Column("overload", sa.Boolean(), nullable=False, server_default=sa.text("1")))
    op.execute("UPDATE kms SET wait_since = CURRENT_DATE WHERE status = 'wait'")


def downgrade() -> None:
    op.drop_column("notif_prefs", "overload")
    op.drop_column("notif_prefs", "wait_days")
    op.drop_column("kms", "wait_since")
