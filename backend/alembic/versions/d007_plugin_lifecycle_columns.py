"""Add plugin lifecycle health columns to plugins table.

Revision ID: d007
Revises: d002
Create Date: 2026-03-29

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "d007"
down_revision: Union[str, Sequence[str], None] = "d002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add last_health_at, last_error, updated_at to plugins."""
    op.add_column("plugins", sa.Column("last_health_at", sa.DateTime(), nullable=True))
    op.add_column("plugins", sa.Column("last_error", sa.Text(), nullable=True))
    op.add_column(
        "plugins",
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.text("(datetime('now'))"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    """Remove lifecycle columns from plugins."""
    op.drop_column("plugins", "updated_at")
    op.drop_column("plugins", "last_error")
    op.drop_column("plugins", "last_health_at")
