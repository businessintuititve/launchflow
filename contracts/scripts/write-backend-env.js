// After `npm run deploy:amoy`, propagate the deployed addresses + platform key
// into platform/.env (which docker-compose reads) WITHOUT printing the key.
// Preserves all other existing platform/.env values and backs up to .env.bak.
const fs = require("fs");
const path = require("path");

const contractsEnv = path.join(__dirname, "..", ".env");
const deployJson = path.join(__dirname, "..", "deployments", "amoy.json");
const platformEnv = path.join(__dirname, "..", "..", ".env");

function parseEnv(txt) {
  const o = {};
  txt.split(/\r?\n/).forEach((l) => {
    const m = l.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*?)\s*$/);
    if (m) o[m[1]] = m[2];
  });
  return o;
}

if (!fs.existsSync(contractsEnv)) throw new Error("platform/contracts/.env not found — run genkey first");
if (!fs.existsSync(deployJson)) throw new Error("deployments/amoy.json not found — run `npm run deploy:amoy` first");

const c = parseEnv(fs.readFileSync(contractsEnv, "utf8"));
const dep = JSON.parse(fs.readFileSync(deployJson, "utf8"));

const vals = {
  WEB3_RPC_URL: (c.AMOY_RPC_URL || "https://rpc-amoy.polygon.technology"),
  WEB3_CHAIN_ID: String(dep.chainId || 80002),
  ESCROW_CONTRACT_ADDRESS: dep.contracts.CareOSEscrow,
  AUDIT_ANCHOR_CONTRACT_ADDRESS: dep.contracts.AuditAnchor,
  PLATFORM_PRIVATE_KEY: c.PRIVATE_KEY,
  BLOCK_EXPLORER_URL: "https://amoy.polygonscan.com",
};

const keys = Object.keys(vals);
let txt = fs.existsSync(platformEnv) ? fs.readFileSync(platformEnv, "utf8") : "";
if (fs.existsSync(platformEnv)) fs.copyFileSync(platformEnv, platformEnv + ".bak");

// Drop any prior copies of our keys, keep everything else.
txt = txt
  .split(/\r?\n/)
  .filter((l) => !keys.some((k) => new RegExp("^\\s*" + k + "\\s*=").test(l)))
  .join("\n")
  .replace(/\n{3,}$/,"\n");
if (txt.length && !txt.endsWith("\n")) txt += "\n";

txt += "\n# ── CareOS blockchain (written by write-backend-env.js) ──\n";
for (const k of keys) txt += `${k}=${vals[k]}\n`;
fs.writeFileSync(platformEnv, txt);

console.log("Updated platform/.env (backup at platform/.env.bak). Values set:");
console.log("  WEB3_RPC_URL=" + vals.WEB3_RPC_URL);
console.log("  WEB3_CHAIN_ID=" + vals.WEB3_CHAIN_ID);
console.log("  ESCROW_CONTRACT_ADDRESS=" + vals.ESCROW_CONTRACT_ADDRESS);
console.log("  AUDIT_ANCHOR_CONTRACT_ADDRESS=" + vals.AUDIT_ANCHOR_CONTRACT_ADDRESS);
console.log("  PLATFORM_PRIVATE_KEY=(set, hidden)");
console.log("  BLOCK_EXPLORER_URL=" + vals.BLOCK_EXPLORER_URL);
