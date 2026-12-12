"""связка с Пульсом МИРЭА

Revision ID: 0011
Revises: 0010
"""
from alembic import op
import sqlalchemy as sa

revision = "0011"
down_revision = "0010"
branch_labels = depends_on = None


def upgrade() -> None:
    op.add_column("subjects", sa.Column("pulse_id", sa.String(length=64), nullable=False, server_default=""))
    op.add_column("subjects", sa.Column("pulse_pass", sa.Float(), nullable=True))
    op.add_column("kms", sa.Column("pulse_id", sa.String(length=64), nullable=False, server_default=""))
    op.add_column("kms", sa.Column("grader", sa.String(length=120), nullable=False, server_default=""))
    op.add_column("kms", sa.Column("checked_at", sa.DateTime(), nullable=True))
    op.add_column("kms", sa.Column("feedback", sa.Text(), nullable=False, server_default=""))
    op.create_table(
        "pulse_accounts",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("login", sa.String(length=64), nullable=False, server_default=""),
        sa.Column("session", sa.Text(), nullable=False, server_default=""),
        sa.Column("pending", sa.Text(), nullable=False, server_default=""),
        sa.Column("student_id", sa.String(length=64), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="off"),
        sa.Column("message", sa.String(length=500), nullable=False, server_default=""),
        sa.Column("auto", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("scores", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("push_changes", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("every_min", sa.Integer(), nullable=False, server_default="60"),
        sa.Column("last_sync", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id"),
    )


def downgrade() -> None:
    op.drop_table("pulse_accounts")
    op.drop_column("kms", "feedback")
    op.drop_column("kms", "checked_at")
    op.drop_column("kms", "grader")
    op.drop_column("kms", "pulse_id")
    op.drop_column("subjects", "pulse_pass")
    op.drop_column("subjects", "pulse_id")
