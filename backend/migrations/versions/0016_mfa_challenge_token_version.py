"""Bind MFA login challenges to the account token version.

Revision ID: 0016_mfa_challenge_token_version
Revises: 0015_mfa_challenges_recovery
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0016_mfa_challenge_token_version"
down_revision: Union[str, None] = "0015_mfa_challenges_recovery"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "mfa_login_challenges",
        sa.Column("token_version", sa.Integer(), server_default="1", nullable=False),
    )
    # Keep the database default for rows inserted by older application instances
    # during a rolling deployment; new application code supplies the user's version.


def downgrade() -> None:
    op.drop_column("mfa_login_challenges", "token_version")
