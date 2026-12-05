import type { SasBackend } from "./backend.js";
import { auditIdHash, attestationData, type ScoreboardAudit } from "./schema.js";
import { loadState, saveState, type AttestState } from "./state.js";

export class Publisher {
  public constructor(
    private readonly backend: SasBackend,
    private readonly statePath: string,
    private readonly now: () => number = () => Math.floor(Date.now() / 1000),
  ) {}

  public async createCredential(name: string): Promise<string> {
    const state = await loadState(this.statePath);
    if (state.credential) return state.credential;
    const result = await this.backend.createCredential(name);
    await saveState(this.statePath, { ...state, credential: result.address });
    return result.address;
  }

  public async createSchema(credential: string, name: string): Promise<string> {
    const state = await loadState(this.statePath);
    if (state.schema) return state.schema;
    const result = await this.backend.createSchema(credential, name);
    await saveState(this.statePath, { ...state, schema: result.address });
    return result.address;
  }

  public async publish(
    audit: ScoreboardAudit,
    credential: string,
    schema: string,
    expiry: number,
  ): Promise<string> {
    if (expiry <= this.now()) throw new Error("attestation expiry must be in the future");
    const state = await loadState(this.statePath);
    const hash = auditIdHash(audit);
    const prior = state.published[hash];
    if (prior) return prior.address;
    if (await this.backend.isSchemaPaused(schema)) throw new Error("SAS schema is paused");
    const nonce = await this.backend.createNonce();
    const result = await this.backend.publish(
      credential,
      schema,
      attestationData(audit),
      expiry,
      nonce,
    );
    const published = { ...state.published, [hash]: result };
    await saveState(this.statePath, { ...state, published });
    return result.address;
  }

  public async verify(audit: ScoreboardAudit, address: string): Promise<boolean> {
    const fetched = await this.backend.read(address);
    return fetched.data.audit_id_hash === auditIdHash(audit) && fetched.data.provider_id === audit.provider;
  }
}

