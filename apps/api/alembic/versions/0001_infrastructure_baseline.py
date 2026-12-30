"""Record the pgvector infrastructure prerequisite before domain schemas.

Revision ID: 0001
Revises:
"""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Compose already enables this on a new local volume. This is idempotent.
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")


def downgrade() -> None:
    # pgvector belongs to infrastructure and may predate this migration.
    # Removing its revision must not remove a shared extension or its data.
    pass
