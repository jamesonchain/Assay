import { readFile } from "node:fs/promises";
import type { GatewayConfig, ProviderConfig, RouteDecision, ScoreboardRow, Verdict } from "./types.js";

export interface ScoreboardSource { read(): Promise<ScoreboardRow[]>; }

export function fileScoreboard(path: string): ScoreboardSource {
  return { async read() {
    const value: unknown = JSON.parse(await readFile(path, "utf8"));
    if (!Array.isArray(value)) throw new Error("scoreboard must contain a JSON list");
    return value as ScoreboardRow[];
  } };
}

export function urlScoreboard(url: string): ScoreboardSource {
  return { async read() {
    const response = await fetch(url);
    if (!response.ok) throw new Error(`scoreboard request failed with ${response.status}`);
    const value: unknown = await response.json();
    if (!Array.isArray(value)) throw new Error("scoreboard must contain a JSON list");
    return value as ScoreboardRow[];
  } };
}

function providerId(row: ScoreboardRow): string { return row.provider ?? row.provider_id ?? ""; }
function modelName(row: ScoreboardRow): string { return row.model ?? row.claimed_model ?? ""; }

export function auditAgeSeconds(row: ScoreboardRow, now = Date.now()): number {
  const timestamp = row.audit_timestamp ?? row.created_at;
  if (!timestamp) return Number.POSITIVE_INFINITY;
  const parsed = Date.parse(timestamp);
  return Number.isFinite(parsed) ? Math.max(0, (now - parsed) / 1000) : Number.POSITIVE_INFINITY;
}

export function chooseProvider(config: GatewayConfig, rows: ScoreboardRow[], model: string, now = Date.now()): RouteDecision {
  const choices: RouteDecision[] = [];
  for (const candidate of config.providers) {
    if (!candidate.models.includes(model)) continue;
    const audit = rows.find((row) => providerId(row) === candidate.assayProviderId && modelName(row) === model);
    if (!audit) continue;
    const age = auditAgeSeconds(audit, now);
    const verdict: Verdict = age > config.maxAuditAgeSeconds ? "inconclusive" : (audit.verdict ?? "inconclusive");
    const allowed = config.routing === "allow-all" || (config.routing === "allow-inconclusive" && verdict !== "different") || (config.routing === "require-consistent" && verdict === "consistent");
    if (!allowed) continue;
    choices.push({ provider: candidate, audit, verdict, auditId: audit.audit_id_hash ?? "", auditAgeSeconds: age });
  }
  choices.sort((left, right) => left.provider.priority - right.provider.priority || left.provider.id.localeCompare(right.provider.id));
  const selected = choices[0];
  if (!selected) throw new Error(`no provider qualifies for model ${model}`);
  return selected;
}

export class CircuitBreaker {
  private readonly failures = new Map<string, { count: number; openedAt: number }>();
  public constructor(private readonly threshold: number, private readonly cooldownMs: number) {}
  public available(id: string, now = Date.now()): boolean {
    const state = this.failures.get(id);
    return !state || state.count < this.threshold || now - state.openedAt >= this.cooldownMs;
  }
  public success(id: string): void { this.failures.delete(id); }
  public failure(id: string, now = Date.now()): void {
    const state = this.failures.get(id) ?? { count: 0, openedAt: now };
    state.count += 1;
    state.openedAt = now;
    this.failures.set(id, state);
  }
}
