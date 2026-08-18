// End-to-end demo of the full CareOS on-chain flow on the in-process Hardhat
// network. Proves: escrow fund -> consent -> delivery -> release (USDC moves to
// the patient) and audit-chain anchoring + verification. Run:
//   npx hardhat run scripts/e2e.js
const hre = require("hardhat");
const crypto = require("crypto");

// Mirror the backend's hash format: 0x + sha256(hex).
function sha256Hex(s) {
  return "0x" + crypto.createHash("sha256").update(s).digest("hex");
}

const STATUS = ["Empty", "Funded", "ConsentConfirmed", "DeliveryConfirmed", "Released", "Refunded", "Revoked"];

async function main() {
  const { ethers } = hre;
  const [platform, buyer, patient] = await ethers.getSigners();
  const line = (s) => console.log(s);

  line("── CareOS on-chain E2E ─────────────────────────────────────────");
  line(`platform=${platform.address}`);
  line(`buyer=${buyer.address}`);
  line(`patient=${patient.address}\n`);

  // Deploy mock USDC + fund the buyer.
  const USDC = await ethers.getContractFactory("MockERC20");
  const usdc = await USDC.deploy("USD Coin", "USDC", 6);
  await usdc.waitForDeployment();
  const amount = 25_000_000n; // 25 USDC (6 decimals) — mirrors ACCESS_FEE_AMOUNT
  await (await usdc.mint(buyer.address, amount)).wait();

  // Deploy CareOS contracts.
  const Escrow = await ethers.getContractFactory("CareOSEscrow");
  const escrow = await Escrow.connect(platform).deploy(platform.address);
  await escrow.waitForDeployment();
  const Anchor = await ethers.getContractFactory("AuditAnchor");
  const anchor = await Anchor.connect(platform).deploy(platform.address);
  await anchor.waitForDeployment();
  line(`CareOSEscrow @ ${await escrow.getAddress()}`);
  line(`AuditAnchor  @ ${await anchor.getAddress()}\n`);

  // ── Escrow flow ──
  const agreementId = 1n;
  const consentHash = sha256Hex(`agreement|1|${buyer.address}|primary_care|2026-07-06`);
  const bundleHash = sha256Hex(`bundle|Patient,Condition,Observation|42`);

  await (await usdc.connect(buyer).approve(await escrow.getAddress(), amount)).wait();
  await (await escrow.connect(buyer).fund(agreementId, patient.address, await usdc.getAddress(), amount, consentHash)).wait();
  line(`1. Buyer funded escrow (25 USDC)         -> ${STATUS[await escrow.statusOf(agreementId)]}`);

  await (await escrow.connect(platform).confirmConsent(agreementId, consentHash)).wait();
  line(`2. Platform confirmed patient consent    -> ${STATUS[await escrow.statusOf(agreementId)]}`);

  await (await escrow.connect(platform).confirmDelivery(agreementId, bundleHash, 42)).wait();
  line(`3. Platform confirmed FHIR delivery      -> ${STATUS[await escrow.statusOf(agreementId)]}`);

  await (await escrow.connect(platform).release(agreementId)).wait();
  line(`4. Payment released to patient           -> ${STATUS[await escrow.statusOf(agreementId)]}`);

  const patientBal = await usdc.balanceOf(patient.address);
  if (patientBal !== amount) throw new Error(`patient balance ${patientBal} != ${amount}`);
  line(`   Patient USDC balance: ${patientBal} (25.000000 USDC) ✓\n`);

  // ── Audit anchor ──
  const head = sha256Hex("relay_audit_head|id=36");
  await (await anchor.connect(platform).anchor(head, 1, 36, 36)).wait();
  const [root, fromId, toId, count] = await anchor.latest();
  const anchored = await anchor.isAnchored(head);
  line(`5. Anchored audit head hash on-chain`);
  line(`   root=${root.slice(0, 18)}…  range=${fromId}..${toId}  count=${count}  isAnchored=${anchored}`);
  if (root.toLowerCase() !== head.toLowerCase() || !anchored) throw new Error("anchor mismatch");

  line("\n✅ ALL ON-CHAIN FLOWS WORKING (escrow + audit anchor)");
}

main().catch((e) => { console.error(e); process.exitCode = 1; });
