"""publication_act_package_reports add source_report column

Revision ID: 0b500d63e91b
Revises: 235e725d7bf1
Create Date: 2026-12-11 11:53:17.588641

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '0b500d63e91b'
down_revision: str | Sequence[str] | None = '235e725d7bf1'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("publication_act_package_reports", sa.Column("source_report", sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column("publication_act_package_reports", "source_report")
