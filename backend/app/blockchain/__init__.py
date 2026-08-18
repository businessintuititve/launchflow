"""CareOS blockchain integration (optional, degrades gracefully)."""
from .chain_client import chain, ChainNotConfigured, ESCROW_STATUS_LABELS

__all__ = ["chain", "ChainNotConfigured", "ESCROW_STATUS_LABELS"]
