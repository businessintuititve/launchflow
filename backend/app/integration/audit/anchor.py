"""
Audit-chain anchoring service.

Publishes the head hash of the SHA-256 hash-chained audit log to the on-chain
`AuditAnchor` contract so tamper-evidence becomes externally verifiable. Because
each audit row's `hash_self` commits to the previous row, anchoring the head hash
commits to the entire chain up to that row.

No PHI is ever anchored — only the head hash, the id range, and the row count.
All functions degrade gracefully when the chain is not configured.
"""
from __future__ import annotations

import logging
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.blockchain import chain
from app.config import settings

from .models import AuditEntry, AuditAnchorRecord
from .recorder import verify_chain

logger = logging.getLogger(__name__)


def _head(db: Session) -> Optional[AuditEntry]:
    return db.query(AuditEntry).order_by(AuditEntry.id.desc()).first()


def _last_anchor(db: Session) -> Optional[AuditAnchorRecord]:
    return db.query(AuditAnchorRecord).order_by(AuditAnchorRecord.id.desc()).first()


def preview(db: Session) -> dict[str, Any]:
    """Describe what the next anchor would commit, without publishing."""
    head = _head(db)
    if not head:
        return {"ok": False, "reason": "audit log is empty"}

    last = _last_anchor(db)
    from_id = (last.to_id + 1) if last else 1
    to_id = head.id
    if to_id < from_id:
        return {
            "ok": False,
            "reason": "nothing new to anchor",
            "last_anchored_to_id": last.to_id if last else None,
        }

    count = db.query(AuditEntry).filter(
        AuditEntry.id >= from_id, AuditEntry.id <= to_id
    ).count()
    return {"ok": True, "from_id": from_id, "to_id": to_id,
            "row_count": count, "head_hash": head.hash_self}


def anchor_now(db: Session) -> dict[str, Any]:
    """Publish the current audit head hash on-chain (if configured)."""
    pv = preview(db)
    if not pv.get("ok"):
        return {"anchored": False, **pv}

    from_id = pv["from_id"]
    to_id = pv["to_id"]
    count = pv["row_count"]
    head_hash = pv["head_hash"]

    if not chain.anchor_enabled():
        return {
            "anchored": False,
            "status": "not_configured",
            "from_id": from_id, "to_id": to_id, "row_count": count, "head_hash": head_hash,
            "note": "Set WEB3_RPC_URL, AUDIT_ANCHOR_CONTRACT_ADDRESS and PLATFORM_PRIVATE_KEY to anchor on-chain.",
        }

    try:
        tx = chain.anchor_audit(head_hash, from_id, to_id, count)
    except Exception as exc:  # noqa: BLE001
        logger.exception("audit anchor failed")
        rec = AuditAnchorRecord(
            from_id=from_id, to_id=to_id, row_count=count, head_hash=head_hash,
            status="error", detail=str(exc), chain_id=settings.WEB3_CHAIN_ID,
            contract_address=settings.AUDIT_ANCHOR_CONTRACT_ADDRESS,
        )
        db.add(rec)
        db.commit()
        return {"anchored": False, "status": "error", "error": str(exc),
                "from_id": from_id, "to_id": to_id, "row_count": count, "head_hash": head_hash}

    rec = AuditAnchorRecord(
        from_id=from_id, to_id=to_id, row_count=count, head_hash=head_hash,
        tx_hash=tx, contract_address=settings.AUDIT_ANCHOR_CONTRACT_ADDRESS,
        chain_id=settings.WEB3_CHAIN_ID, status="confirmed",
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)

    return {
        "anchored": True, "status": "confirmed", "id": rec.id,
        "from_id": from_id, "to_id": to_id, "row_count": count, "head_hash": head_hash,
        "tx_hash": tx, "explorer": chain.explorer_tx(tx),
        "contract": settings.AUDIT_ANCHOR_CONTRACT_ADDRESS, "chain_id": settings.WEB3_CHAIN_ID,
    }


def latest(db: Session) -> dict[str, Any]:
    """Most recent local anchor record plus the on-chain latest (if enabled)."""
    rec = _last_anchor(db)
    out: dict[str, Any] = {
        "local": None if not rec else {
            "id": rec.id, "from_id": rec.from_id, "to_id": rec.to_id,
            "row_count": rec.row_count, "head_hash": rec.head_hash,
            "tx_hash": rec.tx_hash, "status": rec.status,
            "explorer": chain.explorer_tx(rec.tx_hash) if rec.tx_hash else None,
            "created_at": rec.created_at.isoformat() if rec.created_at else None,
        },
    }
    if chain.anchor_enabled():
        try:
            out["onchain"] = chain.latest_anchor()
        except Exception as exc:  # noqa: BLE001
            out["onchain"] = {"error": str(exc)}
    else:
        out["onchain"] = {"status": "not_configured"}
    return out


def verify(db: Session) -> dict[str, Any]:
    """Verify the on-chain anchor still matches the local audit head + chain."""
    if not chain.anchor_enabled():
        return {"ok": False, "status": "not_configured"}

    try:
        oc = chain.latest_anchor()
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "status": "error", "error": str(exc)}

    to_id = oc["to_id"]
    row = db.query(AuditEntry).filter(AuditEntry.id == to_id).first()
    if not row:
        return {"ok": False, "reason": f"local audit row {to_id} not found", "onchain": oc}

    norm_local = row.hash_self if row.hash_self.startswith("0x") else "0x" + row.hash_self
    root_match = norm_local.lower() == oc["root"].lower()

    # Also confirm the local chain is internally intact.
    chain_check = verify_chain(db, since_id=None)

    return {
        "ok": bool(root_match and chain_check.get("ok")),
        "root_match": root_match,
        "onchain_root": oc["root"],
        "local_head_hash": norm_local,
        "to_id": to_id,
        "local_chain_intact": chain_check.get("ok"),
        "local_chain_checked": chain_check.get("checked"),
    }
