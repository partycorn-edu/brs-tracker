"""роли, последний визит, «сдавать все КМ»

Revision ID: 0004
Revises: 0003
"""
from alembic import op
import sqlalchemy as sa

from app.config import settings

revision = "0004"
down_revision = "0003"
branch_labels = depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("role", sa.String(8), nullable=False, server_default="user"))
    op.add_column("users", sa.Column("last_seen", sa.DateTime()))
    op.add_column("subjects", sa.Column("need_all", sa.Boolean(), nullable=False, server_default=sa.text("0")))
    op.execute("UPDATE users SET last_seen = CURRENT_TIMESTAMP")  # отсчёт неактивности с обновления
    op.execute(sa.text("UPDATE users SET role = 'owner' WHERE login = :l").bindparams(l=settings.admin_login))


def downgrade() -> None:
    op.drop_column("subjects", "need_all")
    op.drop_column("users", "last_seen")
    op.drop_column("users", "role")
