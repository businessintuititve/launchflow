"""
Platform-admin access control for hospital onboarding + EHR connection
management.

A single shared passcode (``PLATFORM_ADMIN_PASSCODE``) gates the admin console:
approving/rejecting connection requests and creating/editing/deleting EHR
connections. Fail-closed — if no passcode is configured, admin access is denied.

The passcode must be supplied via the ``X-Admin-Key`` header (never a query
string, so it can't leak into proxy/access logs or browser history). This mirrors
the researcher access pattern in ``app.research.auth``.
"""
import logging
import secrets
from typing import Optional

from fastapi import Header, HTTPException, Request, status

from app.config import settings

logger = logging.getLogger(__name__)


def _client_ip(request: Request) -> Optional[str]:
    """Best-effort client IP, honoring the nginx X-Forwarded-For header."""
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[0].strip()
    return request.client.host if request.client else None


def require_admin(
    request: Request,
    x_admin_key: Optional[str] = Header(default=None),
) -> bool:
    """FastAPI dependency: authorize a platform-admin request.

    Raises 503 if no passcode is configured (fail-closed) and 401 on a missing
    or incorrect key. Uses a constant-time comparison to avoid timing oracles.
    """
    expected = (settings.PLATFORM_ADMIN_PASSCODE or "").strip()
    if not expected:
        logger.warning("Admin access attempt but PLATFORM_ADMIN_PASSCODE not configured")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Admin access is not configured",
        )
    supplied = (x_admin_key or "").strip()
    if not supplied or not secrets.compare_digest(supplied, expected):
        logger.warning(
            "Rejected admin request %s %s from %s",
            request.method, request.url.path, _client_ip(request),
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid admin passcode",
        )
    return True
