# CareOS On-Chain Contracts

Solidity contracts + Hardhat tooling for the two places CareOS uses a public
chain. **No PHI ever touches the chain** — only hashes, amounts, and status flags.

| Contract | Purpose |
|---|---|
| `CareOSEscrow.sol` | USDC escrow for the patient data economy. Buyer funds → patient consents → data delivered → payment released to the patient (or refunded on revoke). Only hashes go on-chain (`consentHash`, `bundleHash`). |
| `AuditAnchor.sol` | Publishes the head hash of the off-chain SHA-256 audit chain so tamper-evidence is externally provable. |

## Layout

```
contracts/            Solidity sources (+ mocks/ for tests)
scripts/deploy.js     Deploys both contracts, writes deployments/<network>.json
scripts/export-abi.js Optional: dump compiled ABIs to abi/
test/                 Hardhat + chai tests
```

## Setup

```bash
cd platform/contracts
npm install
cp .env.example .env   # then fill in AMOY_RPC_URL + PRIVATE_KEY
```

## Test (no secrets required)

```bash
npm run compile
npm test
```

## Deploy to Polygon Amoy (testnet)

1. Get test POL for your wallet from a Polygon Amoy faucet.
2. Put your RPC URL + funded key in `.env` (`AMOY_RPC_URL`, `PRIVATE_KEY`).
3. Deploy:

```bash
npm run deploy:amoy
```

The script prints the exact backend `.env` values to set
(`ESCROW_CONTRACT_ADDRESS`, `AUDIT_ANCHOR_CONTRACT_ADDRESS`, `WEB3_RPC_URL`,
`WEB3_CHAIN_ID`, `PLATFORM_PRIVATE_KEY`) and saves them to
`deployments/amoy.json`.

## Security notes

- `onlyPlatform` functions (`confirmConsent`, `confirmDelivery`, `release`,
  `anchor`) must be called by the platform key. Use a **multisig** in production.
- The `PRIVATE_KEY` here is the deployer/platform signer — treat it as a secret,
  never commit it, and keep it distinct from any key holding real funds.
- USDC is passed by address at `fund()` time; on Amoy use a test USDC / the
  `MockERC20` from `contracts/mocks` for end-to-end dry runs.
