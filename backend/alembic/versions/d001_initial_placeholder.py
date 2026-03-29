"""Initial revision — schema tables land in later directives.

Revision ID: d001
Revises:
Create Date: 2026-03-29

"""

from typing import Sequence, Union

revision: str = "d001"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """No tables yet; establishes migration chain only."""
    pass


def downgrade() -> None:
    """No-op for empty initial revision."""
    pass
