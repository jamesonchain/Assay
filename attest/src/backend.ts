import type { AttestationData } from "./schema.js";

export interface CreatedCredential {
  readonly address: string;
  readonly transaction: string;
}

export interface CreatedSchema {
  readonly address: string;
  readonly transaction: string;
}

export interface PublishedAttestation {
  readonly address: string;
  readonly nonce: string;
  readonly expiry: number;
  readonly transaction: string;
}

export interface ReadAttestation {
  readonly address: string;
  readonly data: AttestationData;
  readonly expiry: number;
  readonly signer: string;
}

export interface SasBackend {
  createCredential(name: string): Promise<CreatedCredential>;
  createSchema(credential: string, name: string): Promise<CreatedSchema>;
  publish(
    credential: string,
    schema: string,
    data: AttestationData,
    expiry: number,
    nonce: string,
  ): Promise<PublishedAttestation>;
  createNonce(): Promise<string>;
  read(address: string): Promise<ReadAttestation>;
  isSchemaPaused(schema: string): Promise<boolean>;
}

