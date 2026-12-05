import { readFile } from "node:fs/promises";

import { createSolanaBackend } from "../attest/src/solana.js";
import { Publisher } from "../attest/src/publisher.js";
import type { ScoreboardAudit } from "../attest/src/schema.js";

const required = (name: string): string => {
  const value = process.env[name];
  if (!value) throw new Error(`set ${name} before running this Devnet demo`);
  return value;
};

if ((process.env.ASSAY_SOLANA_NETWORK ?? "devnet") !== "devnet") {
  throw new Error("the demo only runs on Devnet");
}

const rows = JSON.parse(await readFile(process.env.ASSAY_SCOREBOARD ?? "scoreboard.json", "utf8")) as unknown;
if (!Array.isArray(rows) || rows.length === 0) throw new Error("scoreboard must contain at least one audit");
const audit = rows[0] as ScoreboardAudit;
const backend = await createSolanaBackend({
  keypairPath: required("ASSAY_SOLANA_KEYPAIR"),
  network: "devnet",
  rpcUrl: process.env.ASSAY_SOLANA_RPC_URL ?? "https://api.devnet.solana.com",
});
const publisher = new Publisher(backend, process.env.ASSAY_ATTEST_STATE ?? ".assay-attest.json");
const credential = await publisher.createCredential("assay-auditor");
const schema = await publisher.createSchema(credential, "assay-audit-v1");
const address = await publisher.publish(
  audit,
  credential,
  schema,
  Math.floor(Date.now() / 1000) + 2_592_000,
);
console.log(JSON.stringify({ credential, schema, attestation: address }, null, 2));
