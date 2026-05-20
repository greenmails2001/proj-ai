"""merge aidocs with main

Revision ID: be488f294175
Revises: a5c220713937, aidocs_20260205
Create Date: 2026-02-10 04:02:30.951733

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import open_webui.internal.db


# revision identifiers, used by Alembic.
revision: str = 'be488f294175'
down_revision: Union[str, None] = ('a5c220713937', 'aidocs_20260205')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
