"""Tamper-evident audit log: every entry stores the SHA-256 of itself plus the entry before it.

Editing, deleting or reordering a saved entry breaks the chain, and verify_chain reports where.
Limits: the hash uses no secret key, so someone who can rewrite the whole database can also rebuild the
chain, and removing only the newest entries leaves a shorter chain that still looks valid.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from sqlalchemy import event
from sqlalchemy.orm import Session

from app.models import AuditEvent

GENESIS_HASH = "0" * 64


def _hash_entry(entry: AuditEvent) -> str:
    created = entry.created_at
    if created.tzinfo is not None:  # SQLite returns times without a zone, so always hash plain UTC
        created = created.astimezone(timezone.utc).replace(tzinfo=None)
    content = [
        entry.chain_index, entry.previous_hash, entry.application_id, entry.event_type, entry.actor,
        entry.details, entry.document_id, entry.metadata_payload, created.isoformat(),
    ]
    return hashlib.sha256(json.dumps(content, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def _chained_entries(db: Session, application_id: str):
    return (
        db.query(AuditEvent)
        .filter(AuditEvent.application_id == application_id, AuditEvent.chain_index.is_not(None))
        .order_by(AuditEvent.chain_index)
    )


@event.listens_for(Session, "before_flush")
def _link_new_entries(db: Session, _context, _instances) -> None:
    new_entries = [item for item in db.new if isinstance(item, AuditEvent) and item.application_id]
    last: dict[str, tuple[int, str]] = {}
    with db.no_autoflush:
        for entry in new_entries:
            key = entry.application_id
            if key not in last:
                newest = _chained_entries(db, key).order_by(None).order_by(AuditEvent.chain_index.desc()).first()
                last[key] = (newest.chain_index, newest.entry_hash) if newest else (-1, GENESIS_HASH)
            index, previous_hash = last[key]
            entry.created_at = entry.created_at or datetime.now(timezone.utc)
            entry.chain_index, entry.previous_hash = index + 1, previous_hash
            entry.entry_hash = _hash_entry(entry)
            last[key] = (entry.chain_index, entry.entry_hash)


def verify_chain(db: Session, application_id: str) -> dict:
    """Recompute every hash. Returns whether the chain is intact and the first bad position."""
    entries = _chained_entries(db, application_id).all()
    unchained = db.query(AuditEvent).filter(
        AuditEvent.application_id == application_id, AuditEvent.chain_index.is_(None)
    ).count()
    previous_hash, broken_at = GENESIS_HASH, None
    for position, entry in enumerate(entries):
        linked = entry.chain_index == position and entry.previous_hash == previous_hash
        if not linked or entry.entry_hash != _hash_entry(entry):
            broken_at = position
            break
        previous_hash = entry.entry_hash
    return {
        "applicationId": application_id,
        "intact": broken_at is None,
        "checkedEntries": len(entries),
        "entriesBeforeChaining": unchained,
        "firstBrokenPosition": broken_at,
    }
