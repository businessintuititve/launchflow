// Generates a fresh Amoy deployer/platform key into platform/contracts/.env
// (git-ignored) and prints ONLY the address. Reuses an existing PRIVATE_KEY if
// one is already present. The private key is never printed.
const fs = require("fs");
const path = require("path");
const { Wallet } = require("ethers");

const envPath = path.join(__dirname, "..", ".env");

function parseEnv(txt) {
  const o = {};
  txt.split(/\r?\n/).forEach((l) => {
    const m = l.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*?)\s*$/);
    if (m) o[m[1]] = m[2];
  });
  return o;
}

let env = fs.existsSync(envPath) ? parseEnv(fs.readFileSync(envPath, "utf8")) : {};
let pk = (env.PRIVATE_KEY || "").trim();
let wallet;

if (pk) {
  wallet = new Wallet(pk);
  console.log("Reusing existing PRIVATE_KEY in platform/contracts/.env");
} else {
  wallet = Wallet.createRandom();
  env.AMOY_RPC_URL = (env.AMOY_RPC_URL || "").trim() || "https://rpc-amoy.polygon.technology";
  env.PRIVATE_KEY = wallet.privateKey;
  env.WEB3_CHAIN_ID = env.WEB3_CHAIN_ID || "80002";

  const order = ["AMOY_RPC_URL", "PRIVATE_KEY", "WEB3_CHAIN_ID", "POLYGONSCAN_API_KEY", "PLATFORM_ADDRESS"];
  const lines = [];
  for (const k of order) if (env[k] !== undefined) lines.push(`${k}=${env[k]}`);
  for (const k of Object.keys(env)) if (!order.includes(k)) lines.push(`${k}=${env[k]}`);
  fs.writeFileSync(envPath, lines.join("\n") + "\n");
  console.log("Wrote a fresh deployer key to platform/contracts/.env (git-ignored, never printed).");
}

console.log("\n──────────────────────────────────────────────");
console.log("FUND THIS ADDRESS WITH AMOY TEST POL:");
console.log("  " + wallet.address);
console.log("──────────────────────────────────────────────");
console.log("Faucets:");
console.log("  https://faucet.polygon.technology  (select 'Polygon Amoy')");
console.log("  https://www.alchemy.com/faucets/polygon-amoy");
console.log("\nThen reply 'funded' and I'll deploy the contracts.");
