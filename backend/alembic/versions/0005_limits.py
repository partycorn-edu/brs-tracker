"""подрезаем уже сохранённые значения под новые ограничения

Revision ID: 0005
Revises: 0004
"""
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = depends_on = None


def upgrade() -> None:
    for table, cols in {"kms": ("max_points", "min_points", "got"), "subjects": ("att", "ach", "exam", "exam_bonus")}.items():
        for c in cols:
            op.execute(f"UPDATE {table} SET {c} = min(max({c}, 0), 1000) WHERE {c} IS NOT NULL")
    op.execute("UPDATE tasks SET note = substr(note, 1, 5000), title = substr(title, 1, 300)")
    op.execute("UPDATE kms SET title = substr(title, 1, 200)")
    op.execute("UPDATE subjects SET name = substr(name, 1, 200)")


def downgrade() -> None:
    pass
