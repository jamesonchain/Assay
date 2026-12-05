import { createHash } from "node:crypto";

export type Verdict = "consistent" | "different" | "inconclusive";

export interface ScoreboardAudit {
  readonly provider: string;
  readonly model: string;
  readonly verdict: Verdict;
  readonly sample_size: number;
  readonly effect_size: number;
  readonly confidence_interval: readonly [number, number];
  readonly noise_level: number;
  readonly methodology_version: string;
  readonly audit_timestamp?: string;
}

export interface CanonicalAudit {
  readonly audit_timestamp: string;
  readonly claimed_model: string;
  readonly confidence_high_bps: number;
  readonly confidence_low_bps: number;
  readonly effect_size_bps: number;
  readonly methodology_version: string;
  readonly noise_level_bps: number;
  readonly provider_id: string;
  readonly sample_size: number;
  readonly verdict: Verdict;
}

export interface AttestationData extends CanonicalAudit {
  readonly audit_id_hash: string;
}

export const canonicalAudit = (audit: ScoreboardAudit): CanonicalAudit => ({
  audit_timestamp: audit.audit_timestamp ?? "",
  claimed_model: audit.model,
  confidence_high_bps: Math.round(audit.confidence_interval[1] * 100),
  confidence_low_bps: Math.round(audit.confidence_interval[0] * 100),
  effect_size_bps: Math.round(audit.effect_size * 100),
  methodology_version: audit.methodology_version,
  noise_level_bps: Math.round(audit.noise_level * 100),
  provider_id: audit.provider,
  sample_size: audit.sample_size,
  verdict: audit.verdict,
});

export const canonicalJson = (audit: ScoreboardAudit): string =>
  JSON.stringify(canonicalAudit(audit), Object.keys(canonicalAudit(audit)).sort());

export const auditIdHash = (audit: ScoreboardAudit): string =>
  createHash("sha256").update(canonicalJson(audit), "utf8").digest("hex");

export const attestationData = (audit: ScoreboardAudit): AttestationData => ({
  ...canonicalAudit(audit),
  audit_id_hash: auditIdHash(audit),
});

export const sasFieldNames = [
  "provider_id",
  "claimed_model",
  "verdict",
  "sample_size",
  "effect_size_bps",
  "confidence_low_bps",
  "confidence_high_bps",
  "noise_level_bps",
  "methodology_version",
  "audit_id_hash",
  "audit_timestamp",
] as const;

