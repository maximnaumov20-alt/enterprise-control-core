"""Add tenant-scoped encrypted MFA credential state.

Revision ID: 0014_mfa_credentials
Revises: 0013_auth_sessions
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0014_mfa_credentials"
down_revision: Union[str, None] = "0013_auth_sessions"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "mfa_credentials",
        sa.Column("organization_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("encrypted_secret", sa.Text(), nullable=False),
        sa.Column("enabled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("pending_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_used_counter", sa.BigInteger(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "(enabled_at IS NULL AND pending_expires_at IS NOT NULL AND last_used_counter IS NULL) "
            "OR (enabled_at IS NOT NULL AND pending_expires_at IS NULL AND last_used_counter IS NOT NULL)",
            name="ck_mfa_credentials_enrollment_state",
        ),
        sa.CheckConstraint(
            "last_used_counter IS NULL OR last_used_counter >= 0",
            name="ck_mfa_credentials_counter_nonnegative",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "user_id"],
            ["users.organization_id", "users.id"],
            ondelete="CASCADE",
            name="fk_mfa_credentials_user_same_org",
        ),
        sa.PrimaryKeyConstraint("organization_id", "user_id"),
    )
    op.create_index(
        "ix_mfa_credentials_pending_expires_at",
        "mfa_credentials",
        ["pending_expires_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_mfa_credentials_pending_expires_at",
        table_name="mfa_credentials",
    )
    op.drop_table("mfa_credentials")
