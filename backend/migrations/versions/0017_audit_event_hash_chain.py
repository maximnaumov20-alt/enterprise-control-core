"""Add tenant-scoped hash chaining to audit events.

Revision ID: 0017_audit_event_hash_chain
Revises: 0016_mfa_challenge_token_version
"""
from __future__ import annotations

import hashlib
import json
from datetime import timezone
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0017_audit_event_hash_chain"
down_revision: Union[str, None] = "0016_mfa_challenge_token_version"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

GENESIS_HASH = "0" * 64


def _timestamp(value) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    else:
        value = value.astimezone(timezone.utc)
    return value.isoformat(timespec="microseconds").replace("+00:00", "Z")


def _event_hash(previous_hash: str, row) -> str:
    payload = {
        "organization_id": row.organization_id,
        "actor_user_id": row.actor_user_id,
        "action": row.action,
        "entity_type": row.entity_type,
        "entity_id": row.entity_id,
        "details": row.details or {},
        "created_at": _timestamp(row.created_at),
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(
        previous_hash.encode("ascii") + b"\n" + canonical.encode("utf-8")
    ).hexdigest()


def upgrade() -> None:
    op.add_column("audit_events", sa.Column("previous_hash", sa.String(length=64), nullable=True))
    op.add_column("audit_events", sa.Column("event_hash", sa.String(length=64), nullable=True))

    bind = op.get_bind()
    audit = sa.table(
        "audit_events",
        sa.column("id", sa.Integer()),
        sa.column("organization_id", sa.Integer()),
        sa.column("actor_user_id", sa.Integer()),
        sa.column("action", sa.String()),
        sa.column("entity_type", sa.String()),
        sa.column("entity_id", sa.String()),
        sa.column("details", sa.JSON()),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("previous_hash", sa.String(64)),
        sa.column("event_hash", sa.String(64)),
    )
    rows = bind.execute(
        sa.select(
            audit.c.id, audit.c.organization_id, audit.c.actor_user_id,
            audit.c.action, audit.c.entity_type, audit.c.entity_id,
            audit.c.details, audit.c.created_at,
        ).order_by(audit.c.organization_id.asc(), audit.c.id.asc())
    ).all()

    previous_by_org: dict[int, str] = {}
    for row in rows:
        previous = previous_by_org.get(row.organization_id, GENESIS_HASH)
        digest = _event_hash(previous, row)
        bind.execute(
            audit.update().where(audit.c.id == row.id).values(
                previous_hash=previous,
                event_hash=digest,
            )
        )
        previous_by_org[row.organization_id] = digest

    # Batch mode is required for SQLite, which does not support ALTER COLUMN.
    with op.batch_alter_table("audit_events") as batch_op:
        batch_op.alter_column("previous_hash", existing_type=sa.String(length=64), nullable=False)
        batch_op.alter_column("event_hash", existing_type=sa.String(length=64), nullable=False)
        batch_op.create_unique_constraint("uq_audit_events_event_hash", ["event_hash"])


def downgrade() -> None:
    with op.batch_alter_table("audit_events") as batch_op:
        batch_op.drop_constraint("uq_audit_events_event_hash", type_="unique")
        batch_op.drop_column("event_hash")
        batch_op.drop_column("previous_hash")
