import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";

import { parse } from "yaml";
import { afterEach, describe, expect, it, vi } from "vitest";
import request from "supertest";

import { createApp } from "../src/app.js";
import { parseConfig } from "../src/config.js";
import type { ScoreboardRow } from "../src/types.js";

const originalFetch = globalThis.fetch;
afterEach(() => {
  globalThis.fetch = originalFetch;
  vi.unstubAllEnvs();
});

describe("synthetic demo routing", () => {
  it("routes an audited synthetic-mock request to demo-mock-provider", async () => {
    vi.stubEnv("ASSAY_GATEWAY_PAY_TO", "DevnetRecipient");
    const examplePath = fileURLToPath(
      new URL("../../gateway.demo.yaml.example", import.meta.url),
    );
    const config = parseConfig(parse(await readFile(examplePath, "utf8")));
    const provider = config.providers[0];
    expect(provider).toMatchObject({
      id: "demo-mock-provider",
      assayProviderId: "demo-mock-provider",
      baseUrl: "http://127.0.0.1:9100/v1",
      models: ["synthetic-mock"],
    });
    expect(config.payment).toMatchObject({ enabled: true, payTo: "DevnetRecipient" });

    const audit: ScoreboardRow = {
      provider: "demo-mock-provider",
      model: "synthetic-mock",
      verdict: "consistent",
      audit_id_hash: "demo-audit-hash",
      audit_timestamp: new Date().toISOString(),
    };
    globalThis.fetch = vi.fn(async (input) => {
      expect(String(input)).toBe("http://127.0.0.1:9100/v1/chat/completions");
      return new Response(
        JSON.stringify({
          id: "demo-mock-provider",
          object: "chat.completion",
          model: "synthetic-mock",
          choices: [
            {
              index: 0,
              message: { role: "assistant", content: "This is a synthetic mock provider." },
              finish_reason: "stop",
            },
          ],
        }),
        { headers: { "content-type": "application/json" } },
      );
    });

    const app = createApp(
      {
        providers: config.providers,
        scoreboard: config.scoreboard,
        port: config.port,
        routing: config.routing,
        maxAuditAgeSeconds: config.maxAuditAgeSeconds,
        requestTimeoutMs: config.requestTimeoutMs,
        circuitFailures: config.circuitFailures,
        circuitCooldownMs: config.circuitCooldownMs,
      },
      { read: async () => [audit] },
    );
    const response = await request(app)
      .post("/v1/chat/completions")
      .send({ model: "synthetic-mock", messages: [{ role: "user", content: "Say hello" }] });

    expect(response.status).toBe(200);
    expect(response.headers["x-assay-provider"]).toBe("demo-mock-provider");
    expect(response.headers["x-assay-verdict"]).toBe("consistent");
    expect(response.body.choices[0].message.content).toBe("This is a synthetic mock provider.");
  });
});
