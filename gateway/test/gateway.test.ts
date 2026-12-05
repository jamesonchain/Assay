import { afterEach, describe, expect, it, vi } from "vitest";
import request from "supertest";
import { createApp } from "../src/app.js";
import type { GatewayConfig, ScoreboardRow } from "../src/types.js";
import type { ScoreboardSource } from "../src/router.js";
import { DEVNET_NETWORK, DEVNET_USDC } from "../src/payment.js";

const originalFetch = globalThis.fetch;
afterEach(() => { globalThis.fetch = originalFetch; vi.restoreAllMocks(); });

function config(): GatewayConfig { return { providers: [
  { id: "p0", baseUrl: "https://one.test/v1", models: ["m"], assayProviderId: "p0", priority: 0 },
  { id: "p1", baseUrl: "https://two.test/v1", models: ["m"], assayProviderId: "p1", priority: 1 },
], scoreboard: "unused", port: 0, routing: "require-consistent", maxAuditAgeSeconds: 3600, requestTimeoutMs: 500, circuitFailures: 2, circuitCooldownMs: 1000 }; }
function source(rows: ScoreboardRow[]): ScoreboardSource { return { read: async () => rows }; }
function paidConfig(): GatewayConfig { return { ...config(), payment: { enabled: true, priceUsd: "$0.001", network: DEVNET_NETWORK, asset: DEVNET_USDC, payTo: "11111111111111111111111111111111", facilitatorUrl: "https://facilitator.test" } }; }
const good = (provider: string): ScoreboardRow => ({ provider, model: "m", verdict: "consistent", audit_id_hash: `hash-${provider}`, audit_timestamp: new Date().toISOString() });

describe("gateway routing", () => {
  it("routes to the best consistent provider and adds evidence headers", async () => {
    globalThis.fetch = vi.fn(async (input) => {
      expect(String(input)).toBe("https://one.test/v1/chat/completions");
      return new Response(JSON.stringify({ provider: "first" }), { headers: { "content-type": "application/json" } });
    });
    const result = await request(createApp(config(), source([good("p0"), good("p1")]))).post("/v1/chat/completions").send({ model: "m", messages: [] });
    expect(result.status).toBe(200); expect(result.headers["x-assay-provider"]).toBe("p0"); expect(result.body).toEqual({ provider: "first" });
  });
  it("refuses stale and different audits", async () => {
    globalThis.fetch = vi.fn();
    const rows = [{ ...good("p0"), verdict: "different" as const }, { ...good("p1"), audit_timestamp: "2020-01-01T00:00:00Z" }];
    const result = await request(createApp(config(), source(rows))).post("/v1/chat/completions").send({ model: "m", messages: [] });
    expect(result.status).toBe(503); expect(result.body.error.type).toBe("provider_unavailable"); expect(globalThis.fetch).not.toHaveBeenCalled();
  });
  it("falls back after an upstream failure and supports streaming", async () => {
    globalThis.fetch = vi.fn(async (input) => input.toString().startsWith("https://one")
      ? new Response("bad", { status: 500 })
      : new Response("data: done\\n\\n", { headers: { "content-type": "text/event-stream" } }));
    const result = await request(createApp(config(), source([good("p0"), good("p1")]))).post("/v1/chat/completions").send({ model: "m", messages: [], stream: true });
    expect(result.status).toBe(200); expect(result.headers["x-assay-provider"]).toBe("p1"); expect(result.text).toContain("data: done");
  });
  it("returns x402 requirements without payment and rejects malformed payment", async () => {
    globalThis.fetch = vi.fn(async () => new Response(JSON.stringify({ kinds: [{ x402Version: 2, scheme: "exact", network: DEVNET_NETWORK }], extensions: [], signers: {} }), { headers: { "content-type": "application/json" } }));
    const app = createApp(paidConfig(), source([good("p0")]));
    const missing = await request(app).post("/v1/chat/completions").send({ model: "m", messages: [] });
    expect(missing.status).toBe(402); expect(missing.headers["payment-required"]).toBeDefined();
    const invalid = await request(app).post("/v1/chat/completions").set("payment-signature", "not-base64").send({ model: "m", messages: [] });
    expect(invalid.status).toBe(402);
  });
});
