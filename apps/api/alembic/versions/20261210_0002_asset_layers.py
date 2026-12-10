"""Store the editable layer stack alongside its flattened asset."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "20261210_0002"
down_revision = "20261201_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("assets", sa.Column("layer_stack", JSONB(), nullable=True))


def downgrade() -> None:
    op.drop_column("assets", "layer_stack")
