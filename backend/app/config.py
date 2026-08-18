from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://agent:agent_secret@db:5432/patient_agent"
    ACCESS_FEE_AMOUNT: float = 25.00
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:3001", "http://localhost"]
    BASE_URL: str = "http://localhost:8000"
    AI_LAYER_URL: str = "http://ai-layer:8100"
    RESEND_API_KEY: str = ""
    RESEND_FROM_EMAIL: str = "LaunchFlow <onboarding@resend.dev>"
    # Shared passcode gating the researcher dashboard + data-export endpoints.
    # Empty disables researcher access (fail-closed). Set per-environment.
    RESEARCH_ADMIN_PASSCODE: str = ""
    # Shared passcode gating the platform admin console: hospital onboarding
    # approvals + EHR connection create/edit/delete (supplied via X-Admin-Key).
    # Empty disables admin access (fail-closed). Set per-environment.
    PLATFORM_ADMIN_PASSCODE: str = ""

    # ── Blockchain (optional) ──
    # All on-chain features degrade gracefully when these are unset: the app
    # runs fully off-chain and simply reports on_chain status as "not configured".
    WEB3_RPC_URL: str = ""
    WEB3_CHAIN_ID: int = 80002  # Polygon Amoy testnet
    ESCROW_CONTRACT_ADDRESS: str = ""
    AUDIT_ANCHOR_CONTRACT_ADDRESS: str = ""
    PLATFORM_PRIVATE_KEY: str = ""       # platform signer for onlyPlatform calls
    USDC_CONTRACT_ADDRESS: str = ""
    WEB3_TX_TIMEOUT_SECONDS: int = 120
    BLOCK_EXPLORER_URL: str = "https://amoy.polygonscan.com"

    # ── OpenMRS / Bahmni EHR connector ──
    # The OpenMRS adapter speaks FHIR R4 via the OpenMRS FHIR2 module using HTTP
    # Basic auth (client_id = username, client_secret = password). Defaults
    # target a local Bahmni Standard deployment whose proxy serves a self-signed
    # cert on :8443. When the backend runs inside Docker, `localhost`/`127.0.0.1`
    # is rewritten to `host.docker.internal` at request time so the container can
    # reach a Bahmni/OpenMRS running on the host.
    OPENMRS_CLINIC_NAME: str = "Seattle test"
    OPENMRS_FHIR_BASE_URL: str = "https://localhost:8443/openmrs/ws/fhir2/R4"
    OPENMRS_REST_BASE_URL: str = "https://localhost:8443/openmrs/ws/rest/v1"
    OPENMRS_USERNAME: str = "superman"
    OPENMRS_PASSWORD: str = "Admin123"
    # Verify TLS for OpenMRS. Verification is auto-disabled for local hosts
    # (localhost / 127.0.0.1 / host.docker.internal) since Bahmni ships a
    # self-signed cert. Set False to also skip verification for a remote,
    # on-prem self-signed OpenMRS deployment.
    OPENMRS_VERIFY_TLS: bool = True
    HAPI_FHIR_CLINIC_NAME: str = "CareOS HAPI FHIR Test"
    HAPI_FHIR_BASE_URL: str = "http://host.docker.internal:8080/fhir"

    class Config:
        env_file = ".env"


settings = Settings()
