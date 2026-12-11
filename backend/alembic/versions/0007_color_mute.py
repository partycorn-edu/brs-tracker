"""цвет дисциплины и пауза уведомлений

Revision ID: 0007
Revises: 0006
"""
from alembic import op
import sqlalchemy as sa

revision = "0007"
down_revision = "0006"
branch_labels = depends_on = None


def upgrade() -> None:
    op.add_column("subjects", sa.Column("color", sa.String(7), nullable=False, server_default=""))
    op.add_column("notif_prefs", sa.Column("mute_until", sa.DateTime()))


def downgrade() -> None:
    op.drop_column("notif_prefs", "mute_until")
    op.drop_column("subjects", "color")
