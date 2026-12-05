import { mkdtemp, readFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";

import { describe, expect, it } from "vitest";

import type { SasBackend } from "../src/backend.js";
import { Publisher } from "../src/publisher.js";
import { attestationData, type ScoreboardAudit } from "../src/schema.js";

const audit: ScoreboardAudit = {
  provider: "provider",
  model: "model",
  verdict: "consistent",
  sample_size: 12,
  effect_size: 0,
  confidence_interval: [-1, 1],
  noise_level: 0,
  methodology_version: "1",
  audit_timestamp: "2026-12-05T00:00:00Z",
};

const backend = (paused = false): SasBackend => {
  let publishes = 0;
  return {
    async createCredential() { return { address: "credential", transaction: "tx" }; },
    async createSchema() { return { address: "schema", transaction: "tx" }; },
    async createNonce() { return `nonce-${publishes + 1}`; },
    async isSchemaPaused() { return paused; },
    async publish(_credential, _schema, data, expiry, nonce) {
      publishes += 1;
      return { address: `attestation-${publishes}`, nonce, expiry, transaction: "tx" };
    },
    async read(address) {
      return { address, data: attestationData(audit), expiry: 1, signer: "signer" };
    },
  };
};

describe("publisher safety", () => {
  it("is idempotent and writes no key material", async () => {
    const path = join(await mkdtemp(join(tmpdir(), "assay-attest-")), "state.json");
    const publisher = new Publisher(backend(), path, () => 100);
    const first = await publisher.publish(audit, "credential", "schema", 200);
    const second = await publisher.publish(audit, "credential", "schema", 200);
    expect(first).toBe(second);
    expect(await readFile(path, "utf8")).not.toContain("private");
  });

  it("rejects expiry and paused schemas", async () => {
    const path = join(await mkdtemp(join(tmpdir(), "assay-attest-")), "state.json");
    await expect(new Publisher(backend(), path, () => 100).publish(audit, "c", "s", 100)).rejects.toThrow("future");
    await expect(new Publisher(backend(true), path, () => 100).publish(audit, "c", "s", 200)).rejects.toThrow("paused");
  });

  it("verifies the published hash and provider id", async () => {
    const path = join(await mkdtemp(join(tmpdir(), "assay-attest-")), "state.json");
    expect(await new Publisher(backend(), path).verify(audit, "attestation-1")).toBe(true);
  });
});
