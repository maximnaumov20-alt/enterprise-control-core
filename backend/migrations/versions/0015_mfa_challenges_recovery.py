"""Persist tenant-scoped MFA login challenges and recovery verifiers.

Revision ID: 0015_mfa_challenges_recovery
Revises: 0014_mfa_credentials
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0015_mfa_challenges_recovery"
down_revision: Union[str, None] = "0014_mfa_credentials"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "mfa_login_challenges",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("attempts", sa.Integer(), server_default="0", nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("attempts >= 0 AND attempts <= 10", name="ck_mfa_login_challenges_attempts"),
        sa.CheckConstraint("length(token_hash) = 64", name="ck_mfa_login_challenges_token_hash"),
        sa.ForeignKeyConstraint(["organization_id", "user_id"], ["users.organization_id", "users.id"], ondelete="CASCADE", name="fk_mfa_login_challenges_user_same_org"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash", name="uq_mfa_login_challenges_token_hash"),
    )
    op.create_index("ix_mfa_login_challenges_organization_id", "mfa_login_challenges", ["organization_id"])
    op.create_index("ix_mfa_login_challenges_user_id", "mfa_login_challenges", ["user_id"])
    op.create_index("ix_mfa_login_challenges_expires_at", "mfa_login_challenges", ["expires_at"])
    op.create_table(
        "mfa_recovery_codes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("code_hash", sa.String(length=512), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("length(code_hash) >= 20", name="ck_mfa_recovery_codes_hash_length"),
        sa.ForeignKeyConstraint(["organization_id", "user_id"], ["users.organization_id", "users.id"], ondelete="CASCADE", name="fk_mfa_recovery_codes_user_same_org"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "user_id", "code_hash", name="uq_mfa_recovery_codes_user_hash"),
    )
    op.create_index("ix_mfa_recovery_codes_organization_id", "mfa_recovery_codes", ["organization_id"])
    op.create_index("ix_mfa_recovery_codes_user_id", "mfa_recovery_codes", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_mfa_recovery_codes_user_id", table_name="mfa_recovery_codes")
    op.drop_index("ix_mfa_recovery_codes_organization_id", table_name="mfa_recovery_codes")
    op.drop_table("mfa_recovery_codes")
    op.drop_index("ix_mfa_login_challenges_expires_at", table_name="mfa_login_challenges")
    op.drop_index("ix_mfa_login_challenges_user_id", table_name="mfa_login_challenges")
    op.drop_index("ix_mfa_login_challenges_organization_id", table_name="mfa_login_challenges")
    op.drop_table("mfa_login_challenges")
