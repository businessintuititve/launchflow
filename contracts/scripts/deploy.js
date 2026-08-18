const hre = require("hardhat");
const fs = require("fs");
const path = require("path");

async function main() {
  const [deployer] = await hre.ethers.getSigners();
  const platform = process.env.PLATFORM_ADDRESS || deployer.address;

  console.log(`Network:  ${hre.network.name}`);
  console.log(`Deployer: ${deployer.address}`);
  console.log(`Platform: ${platform}`);

  const Escrow = await hre.ethers.getContractFactory("CareOSEscrow");
  const escrow = await Escrow.deploy(platform);
  await escrow.waitForDeployment();
  const escrowAddr = await escrow.getAddress();
  console.log(`CareOSEscrow deployed:  ${escrowAddr}`);

  const Anchor = await hre.ethers.getContractFactory("AuditAnchor");
  const anchor = await Anchor.deploy(platform);
  await anchor.waitForDeployment();
  const anchorAddr = await anchor.getAddress();
  console.log(`AuditAnchor deployed:   ${anchorAddr}`);

  const network = await hre.ethers.provider.getNetwork();
  const out = {
    network: hre.network.name,
    chainId: Number(network.chainId),
    platform,
    deployer: deployer.address,
    contracts: { CareOSEscrow: escrowAddr, AuditAnchor: anchorAddr },
    deployedAt: new Date().toISOString(),
  };

  const dir = path.join(__dirname, "..", "deployments");
  fs.mkdirSync(dir, { recursive: true });
  const file = path.join(dir, `${hre.network.name}.json`);
  fs.writeFileSync(file, JSON.stringify(out, null, 2));
  console.log(`\nSaved deployment -> ${file}`);

  console.log("\nAdd these to the backend .env:");
  console.log(`  WEB3_RPC_URL=<your ${hre.network.name} RPC url>`);
  console.log(`  WEB3_CHAIN_ID=${out.chainId}`);
  console.log(`  ESCROW_CONTRACT_ADDRESS=${escrowAddr}`);
  console.log(`  AUDIT_ANCHOR_CONTRACT_ADDRESS=${anchorAddr}`);
  console.log(`  PLATFORM_PRIVATE_KEY=<the platform signing key>`);
}

main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
