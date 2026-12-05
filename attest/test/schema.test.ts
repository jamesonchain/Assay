import { describe, expect, it } from "vitest";

import { auditIdHash, attestationData, canonicalJson } from "../src/schema.js";

const audit = {
  provider: "provider",
  model: "model",
  verdict: "consistent" as const,
  sample_size: 12,
  effect_size: 0,
  confidence_interval: [-1, 1] as const,
  noise_level: 0,
  methodology_version: "1",
  audit_timestamp: "2026-12-05T00:00:00Z",
};

describe("canonical audit data", () => {
  it("uses stable JSON and a 32 byte hex digest", () => {
    expect(canonicalJson(audit)).toBe(
      '{"audit_timestamp":"2026-12-05T00:00:00Z","claimed_model":"model","confidence_high_bps":100,"confidence_low_bps":-100,"effect_size_bps":0,"methodology_version":"1","noise_level_bps":0,"provider_id":"provider","sample_size":12,"verdict":"consistent"}',
    );
    expect(auditIdHash(audit)).toMatch(/^[0-9a-f]{64}$/);
    expect(attestationData(audit).audit_id_hash).toBe(auditIdHash(audit));
  });
});
