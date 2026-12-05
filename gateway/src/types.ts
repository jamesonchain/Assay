export type Verdict = "consistent" | "different" | "inconclusive";

export interface ProviderConfig {
  id: string;
  baseUrl: string;
  apiKeyEnv?: string;
  models: string[];
  assayProviderId: string;
  priority: number;
}

export interface GatewayConfig {
  providers: ProviderConfig[];
  scoreboard: string;
  port: number;
  routing: "require-consistent" | "allow-inconclusive" | "allow-all";
  maxAuditAgeSeconds: number;
  requestTimeoutMs: number;
  circuitFailures: number;
  circuitCooldownMs: number;
}

export interface ScoreboardRow {
  provider?: string;
  provider_id?: string;
  model?: string;
  claimed_model?: string;
  verdict?: Verdict;
  audit_id_hash?: string;
  audit_timestamp?: string;
  created_at?: string;
  sample_size?: number;
  confidence_interval?: [number, number];
  noise_level?: number;
  methodology_version?: string;
}

export interface RouteDecision {
  provider: ProviderConfig;
  audit: ScoreboardRow;
  verdict: Verdict;
  auditId: string;
  auditAgeSeconds: number;
}
