"""
CareOS Trust & Record-Request engine.

Off-chain, deterministic "programmable consent contracts":
  - PatientTrust / TrustEvent — a per-(patient, clinic) trust relationship that
    grows as the patient interacts, unlocking more autonomy (auto-approval).
  - RecordRequestContract — a record request modeled as a simple contract that
    can auto-execute (download / secure email) based on the trust tier policy.

No blockchain required. PHI egress is recorded on the tamper-evident audit chain.
"""
