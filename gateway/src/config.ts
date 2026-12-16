import { readFile } from "node:fs/promises";
import { parse } from "yaml";
import { resolveInvocationPath } from "./paths.js";
import type { GatewayConfig, PaymentConfig, ProviderConfig } from "./types.js";

function requiredString(value: unknown, name: string): string {
  if (typeof value !== "string" || value.trim() === "") {
    throw new Error(`${name} must be a non-empty string`);
  }
  return value;
}

function provider(value: unknown, index: number): ProviderConfig {
  if (!value || typeof value !== "object") throw new Error(`providers[${index}] must be a mapping`);
  const item = value as Record<string, unknown>;
  if (!Array.isArray(item.models) || item.models.some((model) => typeof model !== "string")) {
    throw new Error(`providers[${index}].models must be a list of strings`);
  }
  if (item.models.length === 0) throw new Error(`providers[${index}].models must not be empty`);
  const priority = item.priority ?? 100;
  if (typeof priority !== "number" || !Number.isFinite(priority)) {
    throw new Error(`providers[${index}].priority must be a number`);
  }
  const apiKeyEnv = item.api_key_env;
  if (apiKeyEnv !== undefined && typeof apiKeyEnv !== "string") {
    throw new Error(`providers[${index}].api_key_env must be a string`);
  }
  return {
    id: requiredString(item.id, `providers[${index}].id`),
    baseUrl: requiredString(item.base_url, `providers[${index}].base_url`).replace(/\/$/, ""),
    ...(apiKeyEnv === undefined ? {} : { apiKeyEnv }),
    models: item.models,
    assayProviderId: requiredString(item.assay_provider_id, `providers[${index}].assay_provider_id`),
    priority,
  };
}

export function parseConfig(raw: unknown): GatewayConfig {
  if (!raw || typeof raw !== "object") throw new Error("gateway config must be a mapping");
  const item = raw as Record<string, unknown>;
  if (!Array.isArray(item.providers) || item.providers.length === 0) {
    throw new Error("providers must be a non-empty list");
  }
  const routing = item.routing ?? {};
  if (!routing || typeof routing !== "object") throw new Error("routing must be a mapping");
  const route = routing as Record<string, unknown>;
  const mode = route.mode ?? "require-consistent";
  if (mode !== "require-consistent" && mode !== "allow-inconclusive" && mode !== "allow-all") {
    throw new Error("routing.mode must be require-consistent, allow-inconclusive, or allow-all");
  }
  const numberValue = (value: unknown, fallback: number, name: string): number => {
    const result = value ?? fallback;
    if (typeof result !== "number" || !Number.isFinite(result) || result < 0) throw new Error(`${name} must be a non-negative number`);
    return result;
  };
  const payment = item.payment;
  let paymentConfig: PaymentConfig | undefined;
  if (payment !== undefined) {
    if (!payment || typeof payment !== "object") throw new Error("payment must be a mapping");
    const value = payment as Record<string, unknown>;
    const enabled = value.enabled ?? false;
    if (typeof enabled !== "boolean") throw new Error("payment.enabled must be boolean");
    if (enabled) {
      const payTo =
        value.pay_to === "${ASSAY_GATEWAY_PAY_TO}"
          ? process.env.ASSAY_GATEWAY_PAY_TO
          : value.pay_to;
      paymentConfig = {
        enabled,
        priceUsd: requiredString(value.price_usd, "payment.price_usd"),
        network: requiredString(value.network, "payment.network"),
        asset: requiredString(value.asset, "payment.asset"),
        payTo: requiredString(payTo, "payment.pay_to"),
        facilitatorUrl: requiredString(value.facilitator_url, "payment.facilitator_url"),
      };
    }
  }
  return {
    providers: item.providers.map(provider),
    scoreboard: requiredString(item.scoreboard, "scoreboard"),
    port: numberValue(item.port, 8787, "port"),
    routing: mode,
    maxAuditAgeSeconds: numberValue(route.max_audit_age_seconds, 86400, "routing.max_audit_age_seconds"),
    requestTimeoutMs: numberValue(item.request_timeout_ms, 30000, "request_timeout_ms"),
    circuitFailures: numberValue(item.circuit_failures, 3, "circuit_failures"),
    circuitCooldownMs: numberValue(item.circuit_cooldown_ms, 30000, "circuit_cooldown_ms"),
    ...(paymentConfig ? { payment: paymentConfig } : {}),
  };
}

export async function loadConfig(path: string): Promise<GatewayConfig> {
  const config = parseConfig(parse(await readFile(path, "utf8")));
  return { ...config, scoreboard: resolveInvocationPath(config.scoreboard) };
}
