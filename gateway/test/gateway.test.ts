import { afterEach, describe, expect, it, vi } from "vitest";
import request from "supertest";
import { createKeyPairSignerFromPrivateKeyBytes } from "@solana/kit";
import { ExactSvmScheme } from "@x402/svm";
import { decodePaymentRequiredHeader, encodePaymentSignatureHeader } from "@x402/core/http";
import type { PaymentPayload, PaymentRequired, PaymentRequirements } from "@x402/core/types";
import { createApp } from "../src/app.js";
import type { GatewayConfig, ScoreboardRow } from "../src/types.js";
import type { ScoreboardSource } from "../src/router.js";
import { DEVNET_NETWORK, DEVNET_USDC } from "../src/payment.js";

const originalFetch = globalThis.fetch;
const RPC_URL = "https://rpc.test";
const FACILITATOR_URL = "https://facilitator.test";
const TOKEN_2022 = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb";
const FEE_PAYER = "11111111111111111111111111111111";
afterEach(() => { globalThis.fetch = originalFetch; vi.restoreAllMocks(); });

function config(): GatewayConfig { return { providers: [
  { id: "p0", baseUrl: "https://one.test/v1", models: ["m"], assayProviderId: "p0", priority: 0 },
  { id: "p1", baseUrl: "https://two.test/v1", models: ["m"], assayProviderId: "p1", priority: 1 },
], scoreboard: "unused", port: 0, routing: "require-consistent", maxAuditAgeSeconds: 3600, requestTimeoutMs: 500, circuitFailures: 2, circuitCooldownMs: 1000 }; }
function source(rows: ScoreboardRow[]): ScoreboardSource { return { read: async () => rows }; }
function paidConfig(): GatewayConfig { return { ...config(), payment: { enabled: true, priceUsd: "$0.001", network: DEVNET_NETWORK, asset: DEVNET_USDC, payTo: FEE_PAYER, facilitatorUrl: FACILITATOR_URL } }; }
const good = (provider: string): ScoreboardRow => ({ provider, model: "m", verdict: "consistent", audit_id_hash: `hash-${provider}`, audit_timestamp: new Date().toISOString() });

function rpcResult(method: string): unknown {
  if (method === "getAccountInfo") {
    const mint = new Uint8Array(82);
    mint[44] = 6;
    mint[45] = 1;
    return { context: { slot: 1 }, value: { data: [Buffer.from(mint).toString("base64"), "base64"], executable: false, lamports: 1, owner: TOKEN_2022, rentEpoch: 0, space: 82 } };
  }
  if (method === "getLatestBlockhash") return { context: { slot: 1 }, value: { blockhash: "11111111111111111111111111111111", lastValidBlockHeight: 1000 } };
  throw new Error(`unexpected RPC method ${method}`);
}

function installPaymentMocks(): void {
  globalThis.fetch = vi.fn(async (input, init) => {
    const url = String(input);
    if (url === RPC_URL) {
      const body = JSON.parse(String(init?.body)) as { method: string };
      return new Response(JSON.stringify({ jsonrpc: "2.0", id: 1, result: rpcResult(body.method) }), { headers: { "content-type": "application/json" } });
    }
    if (url === `${FACILITATOR_URL}/supported`) {
      return new Response(JSON.stringify({ kinds: [{ x402Version: 2, scheme: "exact", network: DEVNET_NETWORK, extra: { transactionVersions: [1] } }], extensions: [], signers: { [DEVNET_NETWORK]: [FEE_PAYER] } }), { headers: { "content-type": "application/json" } });
    }
    if (url === `${FACILITATOR_URL}/verify`) {
      const body = JSON.parse(String(init?.body)) as { paymentPayload: PaymentPayload; paymentRequirements: PaymentRequirements };
      const accepted = body.paymentPayload.accepted;
      const requirements = body.paymentRequirements;
      const valid = accepted.network === requirements.network && accepted.asset === requirements.asset && accepted.amount === requirements.amount && accepted.payTo === requirements.payTo;
      return new Response(JSON.stringify({ isValid: valid, payer: "payer" }), { headers: { "content-type": "application/json" } });
    }
    if (url === `${FACILITATOR_URL}/settle`) {
      return new Response(JSON.stringify({ success: true, transaction: "mock-settlement", network: DEVNET_NETWORK, payer: "payer", amount: "1000" }), { headers: { "content-type": "application/json" } });
    }
    if (url === "https://one.test/v1/chat/completions") return new Response(JSON.stringify({ provider: "paid-provider" }), { headers: { "content-type": "application/json" } });
    throw new Error(`unexpected fetch URL ${url}`);
  });
}

async function signedHeader(requirements: PaymentRequirements, mutate?: (value: PaymentRequirements) => PaymentRequirements): Promise<string> {
  const signer = await createKeyPairSignerFromPrivateKeyBytes(new Uint8Array(32).fill(7));
  const accepted = mutate ? mutate(requirements) : requirements;
  const scheme = new ExactSvmScheme(signer, { rpcUrl: RPC_URL, transactionVersions: [1] });
  const transactionRequirements = { ...accepted, extra: { ...accepted.extra, feePayer: accepted.extra?.feePayer ?? FEE_PAYER } };
  const created = await scheme.createPaymentPayload(2, transactionRequirements);
  const payload: PaymentPayload = { ...created, accepted };
  return encodePaymentSignatureHeader(payload);
}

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
  it("accepts a signed payment after mock verification and settlement", async () => {
    installPaymentMocks();
    const app = createApp(paidConfig(), source([good("p0")]));
    const missing = await request(app).post("/v1/chat/completions").send({ model: "m", messages: [] });
    const required = decodePaymentRequiredHeader(missing.headers["payment-required"] as string);
    const header = await signedHeader(required.accepts[0] as PaymentRequirements);
    const result = await request(app).post("/v1/chat/completions").set("payment-signature", header).send({ model: "m", messages: [] });
    expect(result.status, JSON.stringify(result.body)).toBe(200); expect(result.body).toEqual({ provider: "paid-provider" }); expect(result.headers["payment-response"]).toBeDefined();
  });
  it.each([
    ["wrong mint", { asset: "11111111111111111111111111111111" }],
    ["wrong amount", { amount: "1001" }],
    ["wrong recipient", { payTo: "11111111111111111111111111111112" }],
  ])("rejects a signed payment with %s", async (_label, change) => {
    installPaymentMocks();
    const app = createApp(paidConfig(), source([good("p0")]));
    const missing = await request(app).post("/v1/chat/completions").send({ model: "m", messages: [] });
    const required = decodePaymentRequiredHeader(missing.headers["payment-required"] as string);
    const result = await request(app).post("/v1/chat/completions").set("payment-signature", await signedHeader(required.accepts[0] as PaymentRequirements, (value) => ({ ...value, ...change }))).send({ model: "m", messages: [] });
    expect(result.status).toBe(402);
  });
});
