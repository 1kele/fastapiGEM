"""update users auth constraint

Revision ID: 8c408a88f35b
Revises: 44a98d349064
Create Date: 2026-12-21 17:26:28.738753

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8c408a88f35b'
down_revision: Union[str, Sequence[str], None] = '44a98d349064'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint(
        "ck_users_auth_method",
        "users",
        type_="check",
    )

    op.create_check_constraint(
        "ck_users_auth_method",
        "users",
        "hash_password IS NOT NULL OR "
        "google_id IS NOT NULL OR "
        "email_verified_at IS NOT NULL",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_users_auth_method",
        "users",
        type_="check",
    )

    op.create_check_constraint(
        "ck_users_auth_method",
        "users",
        "hash_password IS NOT NULL OR "
        "google_id IS NOT NULL",
    )
