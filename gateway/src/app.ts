import express, { type Express, type Request, type Response } from "express";
import type { GatewayConfig, ProviderConfig, ScoreboardRow } from "./types.js";
import { chooseProvider, fileScoreboard, type ScoreboardSource, CircuitBreaker } from "./router.js";
import { createPaymentMiddleware } from "./payment.js";

function errorMessage(error: unknown): string { return error instanceof Error ? error.message : String(error); }

export function createApp(config: GatewayConfig, source: ScoreboardSource = fileScoreboard(config.scoreboard)): Express {
  const app = express();
  const breaker = new CircuitBreaker(config.circuitFailures, config.circuitCooldownMs);
  if (config.payment?.enabled) app.use(createPaymentMiddleware(config.payment));
  app.use(express.json({ limit: "2mb" }));

  app.get("/v1/models", (_request, response) => {
    const ids = [...new Set(config.providers.flatMap((provider) => provider.models))];
    response.json({ object: "list", data: ids.map((id) => ({ id, object: "model", owned_by: "assay-gateway" })) });
  });

  app.post("/v1/chat/completions", async (request: Request, response: Response) => {
    const body = request.body as { model?: unknown; stream?: unknown };
    if (typeof body.model !== "string" || body.model.trim() === "") {
      response.status(400).json({ error: { message: "model is required", type: "invalid_request_error" } });
      return;
    }
    let rows: ScoreboardRow[];
    try { rows = await source.read(); } catch (error) {
      response.status(503).json({ error: { message: `scoreboard unavailable: ${errorMessage(error)}`, type: "scoreboard_error" } });
      return;
    }
    const candidates = config.providers.filter((provider) => provider.models.includes(body.model as string) && breaker.available(provider.id));
    let lastError = "no provider qualifies";
    for (const candidate of candidates) {
      try {
        const decision = chooseProvider({ ...config, providers: [candidate] }, rows, body.model as string);
        const headers = { "x-assay-provider": decision.provider.id, "x-assay-audit-id": decision.auditId, "x-assay-verdict": decision.verdict, "x-assay-audit-age-seconds": String(Math.round(decision.auditAgeSeconds)) };
        const apiKey = candidate.apiKeyEnv ? process.env[candidate.apiKeyEnv] : undefined;
        const upstream = await fetch(`${candidate.baseUrl}/chat/completions`, {
          method: "POST",
          headers: { "content-type": "application/json", ...(apiKey ? { authorization: `Bearer ${apiKey}` } : {}) },
          body: JSON.stringify(request.body),
          signal: AbortSignal.timeout(config.requestTimeoutMs),
        });
        if (!upstream.ok) throw new Error(`provider returned ${upstream.status}`);
        Object.entries(headers).forEach(([key, value]) => response.setHeader(key, value));
        response.status(upstream.status);
        const contentType = upstream.headers.get("content-type") ?? "application/json";
        response.setHeader("content-type", contentType);
        if (body.stream === true && upstream.body) {
          for await (const chunk of upstream.body) response.write(chunk);
          response.end();
        } else response.send(Buffer.from(await upstream.arrayBuffer()));
        breaker.success(candidate.id);
        return;
      } catch (error) {
        breaker.failure(candidate.id);
        lastError = `${candidate.id}: ${errorMessage(error)}`;
      }
    }
    response.status(503).json({ error: { message: lastError, type: "provider_unavailable" } });
  });
  return app;
}

export function providerUrl(provider: ProviderConfig): string { return provider.baseUrl; }
