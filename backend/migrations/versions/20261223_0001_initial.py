"""Create initial migration baseline.

Revision ID: 20261223_0001
Revises:
Create Date: 2026-12-23
"""

from collections.abc import Sequence

from alembic import op

revision: str = "20261223_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Reserve the initial revision; no business tables exist yet."""


def downgrade() -> None:
    """The initial baseline has no schema objects to remove."""
