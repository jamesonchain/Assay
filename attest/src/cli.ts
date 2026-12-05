import { readFile } from "node:fs/promises";

import { createSolanaBackend } from "./solana.js";
import { Publisher } from "./publisher.js";
import type { ScoreboardAudit } from "./schema.js";

const env = (name: string, fallback?: string): string => {
  const value = process.env[name] ?? fallback;
  if (!value) throw new Error(`missing ${name}`);
  return value;
};

const flag = (args: string[], name: string, fallback?: string): string => {
  const index = args.indexOf(name);
  const value = index >= 0 ? args[index + 1] : undefined;
  return value ?? env(name, fallback);
};

const readJson = async <T>(path: string): Promise<T> =>
  JSON.parse(await readFile(path, "utf8")) as T;

const makePublisher = async (): Promise<Publisher> => {
  const backend = await createSolanaBackend({
    keypairPath: env("ASSAY_SOLANA_KEYPAIR"),
    network: env("ASSAY_SOLANA_NETWORK", "devnet"),
    rpcUrl: env("ASSAY_SOLANA_RPC_URL", "https://api.devnet.solana.com"),
    allowMainnet: env("ASSAY_ALLOW_MAINNET", "0") === "1",
  });
  return new Publisher(backend, env("ASSAY_ATTEST_STATE", ".assay-attest.json"));
};

const findAudit = async (path: string, provider: string): Promise<ScoreboardAudit> => {
  const rows = await readJson<unknown>(path);
  if (!Array.isArray(rows)) throw new Error("scoreboard must be a JSON array");
  const row = rows.find((item): item is ScoreboardAudit =>
    Boolean(item && typeof item === "object" && "provider" in item && item.provider === provider),
  );
  if (!row) throw new Error(`provider '${provider}' was not found in ${path}`);
  return row;
};

const run = async (args: string[]): Promise<void> => {
  const command = args[0];
  const publisher = await makePublisher();
  if (command === "create-credential") {
    console.log(await publisher.createCredential(args[1] ?? "assay-auditor"));
    return;
  }
  if (command === "create-schema") {
    console.log(await publisher.createSchema(env("ASSAY_SAS_CREDENTIAL"), args[1] ?? "assay-audit-v1"));
    return;
  }
  if (command === "publish") {
    const audit = await findAudit(flag(args, "--scoreboard", "scoreboard.json"), env("ASSAY_PROVIDER_ID"));
    const expiry = Math.floor(Date.now() / 1000) + Number(flag(args, "--expiry-seconds", "2592000"));
    console.log(await publisher.publish(audit, env("ASSAY_SAS_CREDENTIAL"), env("ASSAY_SAS_SCHEMA"), expiry));
    return;
  }
  if (command === "publish-latest") {
    const path = flag(args, "--scoreboard", "scoreboard.json");
    const rows = await readJson<unknown>(path);
    if (!Array.isArray(rows)) throw new Error("scoreboard must be a JSON array");
    const expiry = Math.floor(Date.now() / 1000) + Number(flag(args, "--expiry-seconds", "2592000"));
    for (const row of rows) {
      if (!row || typeof row !== "object" || !("provider" in row)) continue;
      const audit = row as ScoreboardAudit;
      console.log(`${audit.provider}: ${await publisher.publish(audit, env("ASSAY_SAS_CREDENTIAL"), env("ASSAY_SAS_SCHEMA"), expiry)}`);
    }
    return;
  }
  if (command === "verify") {
    const audit = await findAudit(flag(args, "--scoreboard", "scoreboard.json"), env("ASSAY_PROVIDER_ID"));
    const ok = await publisher.verify(audit, env("ASSAY_ATTESTATION"));
    if (!ok) throw new Error("attestation does not match the scoreboard audit");
    console.log("verified");
    return;
  }
  throw new Error("usage: assay-attest create-credential|create-schema|publish|publish-latest|verify");
};

run(process.argv.slice(2)).catch((error: unknown) => {
  console.error(error instanceof Error ? error.message : error);
  process.exitCode = 1;
});

