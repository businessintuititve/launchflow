"""
OpenMRS EHR Adapter — FHIR R4 integration via the OpenMRS FHIR2 module.

References:
- OpenMRS FHIR module: https://wiki.openmrs.org/display/projects/FHIR+Module
- FHIR2 module (R4):   https://github.com/openmrs/openmrs-module-fhir2
- Reference Application demo: https://demo.openmrs.org/  (FHIR base below)
- Demo FHIR R4 base: https://demo.openmrs.org/openmrs/ws/fhir2/R4

Auth notes
----------
The OpenMRS FHIR2 endpoint is authenticated. Two modes are supported here:

1. **HTTP Basic** (default for the demo server and most OpenMRS installs).
   We adopt the convention that the Organization record carries the OpenMRS
   username in ``client_id`` and the password in ``client_secret``. When no
   OAuth Bearer token is present, every request is sent with a
   ``Authorization: Basic ...`` header built from those values.
   (Demo credentials: ``admin`` / ``Admin123``.)

2. **SMART on FHIR Bearer**, if the install has the SMART/OAuth module. When a
   stored Bearer token is supplied by the connect flow it takes precedence and
   Basic is not added.

Discovery: OpenMRS does not serve ``.well-known/smart-configuration`` out of the
box, so seed the org with ``smart_discovery_mode="capability_statement"`` — the
adapter reads SMART security extensions from ``/metadata`` when present.

Deployment notes
----------------
The seeded default targets a local **Bahmni Standard** deployment (clinic
``Seattle test``) at ``https://localhost:8443/openmrs/ws/fhir2/R4`` with Basic
auth ``superman`` / ``Admin123`` (all override-able via ``OPENMRS_*`` env vars).
Two host-environment concerns are handled automatically:

* **Self-signed TLS.** Bahmni's proxy serves a self-signed cert on ``:8443``,
  so TLS verification is disabled for local hosts (and can be disabled for a
  remote on-prem cert via ``OPENMRS_VERIFY_TLS=false``).
* **Docker networking.** When the backend runs in a container, a ``localhost`` /
  ``127.0.0.1`` base URL is rewritten to ``host.docker.internal`` so the
  container reaches a Bahmni/OpenMRS running on the host.

Live adapter — makes real HTTP calls to the OpenMRS FHIR2 endpoint.
"""
from __future__ import annotations

import base64
import logging
import os
from urllib.parse import urlparse, urlunparse

import httpx

from app.config import settings
from app.connectors.ehr.base_ehr_adapter import BaseEhrAdapter

logger = logging.getLogger(__name__)

# Hostnames that resolve to the local machine — used to (a) skip TLS
# verification for self-signed local servers and (b) detect a host-run Bahmni.
_LOCAL_HOSTNAMES = {"localhost", "127.0.0.1", "0.0.0.0", "::1", "host.docker.internal"}


def _running_in_docker() -> bool:
    """Best-effort detection of whether we're executing inside a container."""
    if os.path.exists("/.dockerenv"):
        return True
    return os.getenv("RUNNING_IN_DOCKER", "").strip().lower() in {"1", "true", "yes"}


def _rewrite_localhost_for_docker(url: str) -> str:
    """Point a ``localhost``/``127.0.0.1`` base URL at the Docker host.

    Inside a container ``localhost`` is the container itself, so a Bahmni/OpenMRS
    running on the host is unreachable. Docker Desktop (macOS/Windows) exposes the
    host as ``host.docker.internal``; on Linux add
    ``extra_hosts: ["host.docker.internal:host-gateway"]`` to the service. No-op
    when not containerized or when the host is already remote.
    """
    if not url or not _running_in_docker():
        return url
    parsed = urlparse(url)
    if (parsed.hostname or "") in {"localhost", "127.0.0.1"}:
        port = f":{parsed.port}" if parsed.port else ""
        return urlunparse(parsed._replace(netloc=f"host.docker.internal{port}"))
    return url


def _is_local_host(url: str) -> bool:
    """True when the URL's host is loopback / the Docker host bridge."""
    return (urlparse(url).hostname or "") in _LOCAL_HOSTNAMES


class OpenMrsAdapter(BaseEhrAdapter):
    """OpenMRS-specific FHIR R4 (FHIR2 module) adapter with Basic-auth support."""

    vendor_name = "openmrs"
    fhir_version = "R4"

    # US Core / FHIR2 resources exposed by the OpenMRS FHIR2 module.
    SUPPORTED_RESOURCES = [
        "Patient", "Condition", "MedicationRequest", "AllergyIntolerance",
        "Observation", "Encounter", "Procedure", "DiagnosticReport",
        "ServiceRequest", "Practitioner", "PractitionerRole", "Person",
        "Location", "Organization", "RelatedPerson", "Task", "Medication",
    ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Reach a host-run Bahmni/OpenMRS from inside the backend container.
        self.fhir_base_url = _rewrite_localhost_for_docker(self.fhir_base_url)
        # Bahmni serves a self-signed cert on :8443 — skip TLS verification for
        # local hosts. OPENMRS_VERIFY_TLS=false also skips it for a remote
        # on-prem self-signed OpenMRS deployment.
        self.verify_tls = settings.OPENMRS_VERIFY_TLS and not _is_local_host(self.fhir_base_url)
        # Convention: client_id = OpenMRS username, client_secret = password.
        # Pre-compute the Basic credential once so every request can reuse it.
        self._basic_credential = ""
        if self.client_id and self.client_secret:
            raw = f"{self.client_id}:{self.client_secret}".encode("utf-8")
            self._basic_credential = base64.b64encode(raw).decode("ascii")

    # ── Inject Basic auth on every HTTP call (unless a Bearer is already set) ──

    def _http_get(self, url: str, headers: dict | None = None,
                  params: dict | None = None) -> httpx.Response:
        return super()._http_get(url, headers=self._with_basic(headers), params=params)

    def _http_post(self, url: str, data: dict | None = None,
                   headers: dict | None = None) -> httpx.Response:
        return super()._http_post(url, data=data, headers=self._with_basic(headers))

    def _with_basic(self, headers: dict | None) -> dict:
        """Add an HTTP Basic ``Authorization`` header when configured and absent.

        A Bearer token (set by the base fetch path) always wins — we only fall
        back to Basic when nothing else authenticated the request.
        """
        merged = dict(headers or {})
        if self._basic_credential and "Authorization" not in merged:
            merged["Authorization"] = f"Basic {self._basic_credential}"
        return merged

    def _default_scopes(self) -> list[str]:
        """SMART scopes used only if the install exposes an OAuth/SMART module."""
        return [
            "openid", "profile", "launch", "online_access",
            "patient/Patient.read",
            "patient/Condition.read",
            "patient/MedicationRequest.read",
            "patient/AllergyIntolerance.read",
            "patient/Observation.read",
            "patient/Encounter.read",
        ]

    def supported_resources(self) -> list[str]:
        return self.SUPPORTED_RESOURCES

    def __repr__(self) -> str:
        auth = "basic" if self._basic_credential else "bearer/open"
        return f"OpenMrsAdapter(base={self.fhir_base_url}, auth={auth})"
