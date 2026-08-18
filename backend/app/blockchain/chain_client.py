"""
CareOS blockchain client (web3.py).

Thin wrapper around the two on-chain contracts:
  - CareOSEscrow  — patient data-economy escrow
  - AuditAnchor   — audit-chain head anchoring

Everything degrades gracefully. If WEB3_RPC_URL / contract addresses /
PLATFORM_PRIVATE_KEY are unset (or web3 isn't installed), the corresponding
`*_enabled()` check returns False and callers keep their off-chain behavior.

No PHI ever goes on-chain — only 32-byte hashes, ids, amounts, and status flags.
"""
from __future__ import annotations

import logging
from typing import Optional

from app.config import settings

logger = logging.getLogger(__name__)


class ChainNotConfigured(RuntimeError):
    """Raised when an on-chain action is attempted without full configuration."""


# CareOSEscrow.Status enum order — index maps to on-chain uint8.
ESCROW_STATUS_LABELS = [
    "Empty", "Funded", "ConsentConfirmed", "DeliveryConfirmed",
    "Released", "Refunded", "Revoked",
]

# ── Minimal ABIs (only the functions the backend calls) ───────────────────────

ESCROW_ABI = [
    {"inputs": [{"name": "agreementId", "type": "uint256"}, {"name": "consentHash", "type": "bytes32"}],
     "name": "confirmConsent", "outputs": [], "stateMutability": "nonpayable", "type": "function"},
    {"inputs": [{"name": "agreementId", "type": "uint256"}, {"name": "bundleHash", "type": "bytes32"}, {"name": "recordCount", "type": "uint256"}],
     "name": "confirmDelivery", "outputs": [], "stateMutability": "nonpayable", "type": "function"},
    {"inputs": [{"name": "agreementId", "type": "uint256"}],
     "name": "release", "outputs": [], "stateMutability": "nonpayable", "type": "function"},
    {"inputs": [{"name": "agreementId", "type": "uint256"}],
     "name": "revoke", "outputs": [], "stateMutability": "nonpayable", "type": "function"},
    {"inputs": [{"name": "agreementId", "type": "uint256"}],
     "name": "statusOf", "outputs": [{"name": "", "type": "uint8"}], "stateMutability": "view", "type": "function"},
]

ANCHOR_ABI = [
    {"inputs": [{"name": "root", "type": "bytes32"}, {"name": "fromId", "type": "uint64"}, {"name": "toId", "type": "uint64"}, {"name": "count", "type": "uint64"}],
     "name": "anchor", "outputs": [{"name": "index", "type": "uint256"}], "stateMutability": "nonpayable", "type": "function"},
    {"inputs": [],
     "name": "latest", "outputs": [{"name": "root", "type": "bytes32"}, {"name": "fromId", "type": "uint64"}, {"name": "toId", "type": "uint64"}, {"name": "count", "type": "uint64"}, {"name": "timestamp", "type": "uint64"}], "stateMutability": "view", "type": "function"},
    {"inputs": [{"name": "root", "type": "bytes32"}],
     "name": "isAnchored", "outputs": [{"name": "", "type": "bool"}], "stateMutability": "view", "type": "function"},
    {"inputs": [],
     "name": "anchorCount", "outputs": [{"name": "", "type": "uint256"}], "stateMutability": "view", "type": "function"},
]


def _to_bytes32(hex_str: str) -> bytes:
    """Normalize a 0x-prefixed or bare 64-char hex string to 32 bytes."""
    s = hex_str[2:] if hex_str.startswith("0x") else hex_str
    b = bytes.fromhex(s)
    if len(b) != 32:
        raise ValueError(f"expected a 32-byte (64 hex char) hash, got {len(b)} bytes")
    return b


def _hexhash(b) -> str:
    """Return a 0x-prefixed hex string from bytes/HexBytes/str."""
    if isinstance(b, (bytes, bytearray)):
        h = b.hex()
    else:
        h = str(b)
    return h if h.startswith("0x") else "0x" + h


class ChainClient:
    """Lazy, cached web3 client. Safe to import even when web3 is absent."""

    def __init__(self) -> None:
        self._w3 = None
        self._account = None

    # ── availability ──────────────────────────────────────────────────────
    @staticmethod
    def _web3_available() -> bool:
        try:
            import web3  # noqa: F401
            import eth_account  # noqa: F401
            return True
        except Exception:
            return False

    def enabled(self) -> bool:
        return bool(settings.WEB3_RPC_URL and settings.PLATFORM_PRIVATE_KEY and self._web3_available())

    def escrow_enabled(self) -> bool:
        return self.enabled() and bool(settings.ESCROW_CONTRACT_ADDRESS)

    def anchor_enabled(self) -> bool:
        return self.enabled() and bool(settings.AUDIT_ANCHOR_CONTRACT_ADDRESS)

    # ── lazy wiring ───────────────────────────────────────────────────────
    def w3(self):
        if self._w3 is None:
            if not settings.WEB3_RPC_URL:
                raise ChainNotConfigured("WEB3_RPC_URL not set")
            from web3 import Web3
            self._w3 = Web3(Web3.HTTPProvider(settings.WEB3_RPC_URL, request_kwargs={"timeout": 30}))
        return self._w3

    def account(self):
        if self._account is None:
            if not settings.PLATFORM_PRIVATE_KEY:
                raise ChainNotConfigured("PLATFORM_PRIVATE_KEY not set")
            from eth_account import Account
            self._account = Account.from_key(settings.PLATFORM_PRIVATE_KEY)
        return self._account

    def platform_address(self) -> str:
        return self.account().address

    def _escrow(self):
        if not settings.ESCROW_CONTRACT_ADDRESS:
            raise ChainNotConfigured("ESCROW_CONTRACT_ADDRESS not set")
        w3 = self.w3()
        return w3.eth.contract(address=w3.to_checksum_address(settings.ESCROW_CONTRACT_ADDRESS), abi=ESCROW_ABI)

    def _anchor(self):
        if not settings.AUDIT_ANCHOR_CONTRACT_ADDRESS:
            raise ChainNotConfigured("AUDIT_ANCHOR_CONTRACT_ADDRESS not set")
        w3 = self.w3()
        return w3.eth.contract(address=w3.to_checksum_address(settings.AUDIT_ANCHOR_CONTRACT_ADDRESS), abi=ANCHOR_ABI)

    # ── tx plumbing ───────────────────────────────────────────────────────
    def _send(self, fn) -> str:
        """Build, sign, and send a state-changing tx from the platform account."""
        w3 = self.w3()
        acct = self.account()
        tx = fn.build_transaction({
            "from": acct.address,
            "nonce": w3.eth.get_transaction_count(acct.address),
            "chainId": settings.WEB3_CHAIN_ID,
        })
        signed = acct.sign_transaction(tx)
        raw = getattr(signed, "rawTransaction", None)
        if raw is None:  # web3.py v7 renamed this attribute
            raw = signed.raw_transaction
        tx_hash = w3.eth.send_raw_transaction(raw)
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=settings.WEB3_TX_TIMEOUT_SECONDS)
        if receipt.status != 1:
            raise RuntimeError(f"transaction reverted: {_hexhash(tx_hash)}")
        return _hexhash(tx_hash)

    # ── escrow ────────────────────────────────────────────────────────────
    def confirm_consent(self, agreement_id: int, consent_hash_hex: str) -> str:
        return self._send(self._escrow().functions.confirmConsent(int(agreement_id), _to_bytes32(consent_hash_hex)))

    def confirm_delivery(self, agreement_id: int, bundle_hash_hex: str, record_count: int) -> str:
        return self._send(self._escrow().functions.confirmDelivery(int(agreement_id), _to_bytes32(bundle_hash_hex), int(record_count)))

    def release(self, agreement_id: int) -> str:
        return self._send(self._escrow().functions.release(int(agreement_id)))

    def revoke(self, agreement_id: int) -> str:
        return self._send(self._escrow().functions.revoke(int(agreement_id)))

    def status_of(self, agreement_id: int) -> dict:
        code = int(self._escrow().functions.statusOf(int(agreement_id)).call())
        label = ESCROW_STATUS_LABELS[code] if 0 <= code < len(ESCROW_STATUS_LABELS) else "Unknown"
        return {"status_code": code, "status": label}

    # ── audit anchor ──────────────────────────────────────────────────────
    def anchor_audit(self, root_hex: str, from_id: int, to_id: int, count: int) -> str:
        return self._send(self._anchor().functions.anchor(_to_bytes32(root_hex), int(from_id), int(to_id), int(count)))

    def latest_anchor(self) -> dict:
        root, from_id, to_id, count, ts = self._anchor().functions.latest().call()
        return {"root": _hexhash(root), "from_id": int(from_id), "to_id": int(to_id),
                "count": int(count), "timestamp": int(ts)}

    def is_anchored(self, root_hex: str) -> bool:
        return bool(self._anchor().functions.isAnchored(_to_bytes32(root_hex)).call())

    def anchor_count(self) -> int:
        return int(self._anchor().functions.anchorCount().call())

    # ── misc ──────────────────────────────────────────────────────────────
    def explorer_tx(self, tx_hash: str) -> str:
        base = settings.BLOCK_EXPLORER_URL.rstrip("/")
        h = tx_hash if tx_hash.startswith("0x") else "0x" + tx_hash
        return f"{base}/tx/{h}"

    def info(self) -> dict:
        """Config/health summary. Never raises — safe for a status endpoint."""
        out = {
            "web3_installed": self._web3_available(),
            "rpc_configured": bool(settings.WEB3_RPC_URL),
            "platform_key_configured": bool(settings.PLATFORM_PRIVATE_KEY),
            "escrow_configured": bool(settings.ESCROW_CONTRACT_ADDRESS),
            "anchor_configured": bool(settings.AUDIT_ANCHOR_CONTRACT_ADDRESS),
            "chain_id": settings.WEB3_CHAIN_ID,
            "escrow_enabled": self.escrow_enabled(),
            "anchor_enabled": self.anchor_enabled(),
        }
        if self.enabled():
            try:
                w3 = self.w3()
                out["connected"] = bool(w3.is_connected())
                out["platform_address"] = self.platform_address()
                out["block_number"] = int(w3.eth.block_number)
            except Exception as exc:  # noqa: BLE001
                out["connected"] = False
                out["error"] = str(exc)
        return out


# Singleton used across the app.
chain = ChainClient()
