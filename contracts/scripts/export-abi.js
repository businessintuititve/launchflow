// Writes compiled ABIs to ./abi/*.json after `hardhat compile`.
// Useful if you prefer loading full ABIs at runtime instead of the minimal
// ABIs embedded in the backend chain client.
const fs = require("fs");
const path = require("path");

const NAMES = ["CareOSEscrow", "AuditAnchor"];
const artifactsDir = path.join(__dirname, "..", "artifacts", "contracts");
const outDir = path.join(__dirname, "..", "abi");
fs.mkdirSync(outDir, { recursive: true });

for (const name of NAMES) {
  const artifactPath = path.join(artifactsDir, `${name}.sol`, `${name}.json`);
  if (!fs.existsSync(artifactPath)) {
    console.warn(`Artifact not found for ${name} — run 'npm run compile' first.`);
    continue;
  }
  const artifact = JSON.parse(fs.readFileSync(artifactPath, "utf8"));
  fs.writeFileSync(path.join(outDir, `${name}.json`), JSON.stringify(artifact.abi, null, 2));
  console.log(`Exported ABI -> abi/${name}.json`);
}
