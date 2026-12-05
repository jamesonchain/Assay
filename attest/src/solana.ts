import {
  createClient,
  generateKeyPairSigner,
  type Address,
} from "@solana/kit";
import {
  deserializeAttestationData,
  fetchAttestation,
  fetchSchema,
  findAttestationPda,
  findCredentialPda,
  findSchemaPda,
  getCreateAttestationInstructionAsync,
  getCreateCredentialInstructionAsync,
  getCreateSchemaInstructionAsync,
  SchemaDataType,
  serializeAttestationData,
} from "@solana/attestation";
import { solanaRpc } from "@solana/kit-plugin-rpc";
import { payerFromFile } from "@solana/kit-plugin-signer";

import type { SasBackend } from "./backend.js";
import type { AttestationData } from "./schema.js";

const DEVNET_RPC = "https://api.devnet.solana.com";
const MAINNET_NETWORK = "mainnet-beta";

const address = (value: string): Address => value as Address;

const schemaLayout = [
  SchemaDataType.String,
  SchemaDataType.String,
  SchemaDataType.String,
  SchemaDataType.U32,
  SchemaDataType.I32,
  SchemaDataType.I32,
  SchemaDataType.I32,
  SchemaDataType.U32,
  SchemaDataType.String,
  SchemaDataType.VecU8,
  SchemaDataType.String,
];

const serializeData = (data: AttestationData): Uint8Array =>
  serializeAttestationData(
    { layout: schemaLayout, fieldNames: [
      "provider_id", "claimed_model", "verdict", "sample_size", "effect_size_bps",
      "confidence_low_bps", "confidence_high_bps", "noise_level_bps", "methodology_version",
      "audit_id_hash", "audit_timestamp",
    ] } as unknown as Parameters<typeof serializeAttestationData>[0],
    { ...data, audit_id_hash: [...Buffer.from(data.audit_id_hash, "hex")] },
  );

export interface SolanaBackendOptions {
  readonly rpcUrl?: string;
  readonly keypairPath: string;
  readonly network?: string;
  readonly allowMainnet?: boolean;
}

export const createSolanaBackend = async (options: SolanaBackendOptions): Promise<SasBackend> => {
  const network = options.network ?? "devnet";
  if (network === MAINNET_NETWORK && !options.allowMainnet) {
    throw new Error("mainnet is disabled; set ASSAY_ALLOW_MAINNET=1 explicitly");
  }
  if (network !== "devnet" && network !== MAINNET_NETWORK) {
    throw new Error(`unsupported Solana network: ${network}`);
  }
  const client = await createClient()
    .use(payerFromFile(options.keypairPath))
    .use(solanaRpc({
      rpcUrl: options.rpcUrl ?? DEVNET_RPC,
      transactionConfig: { version: 1 },
    }));
  const signer = client.payer;

  const send = async (instruction: Parameters<typeof client.sendTransaction>[0]): Promise<string> => {
    const signature = await client.sendTransaction(instruction);
    return String(signature);
  };

  return {
    async createCredential(name) {
      const [credential] = await findCredentialPda({ authority: signer.address, name });
      const instruction = await getCreateCredentialInstructionAsync({
        payer: signer,
        authority: signer,
        credential,
        name,
        signers: [signer.address],
      });
      return { address: credential, transaction: await send(instruction) };
    },
    async createSchema(credential, name) {
      const [schema] = await findSchemaPda({ credential: address(credential), name, version: 1 });
      const instruction = await getCreateSchemaInstructionAsync({
        payer: signer,
        authority: signer,
        credential: address(credential),
        schema,
        name,
        description: "Assay audit result. Solana records the operator measurement only.",
        layout: schemaLayout,
        fieldNames: [
          "provider_id", "claimed_model", "verdict", "sample_size", "effect_size_bps",
          "confidence_low_bps", "confidence_high_bps", "noise_level_bps", "methodology_version",
          "audit_id_hash", "audit_timestamp",
        ],
      });
      return { address: schema, transaction: await send(instruction) };
    },
    async createNonce() {
      const nonce = await generateKeyPairSigner();
      return nonce.address;
    },
    async isSchemaPaused(schema) {
      const account = await fetchSchema(client.rpc, address(schema));
      return account.data.isPaused;
    },
    async publish(credential, schema, data, expiry, nonce) {
      const [attestation] = await findAttestationPda({
        credential: address(credential), schema: address(schema), nonce: address(nonce),
      });
      const instruction = await getCreateAttestationInstructionAsync({
        payer: signer,
        authority: signer,
        credential: address(credential),
        schema: address(schema),
        attestation,
        nonce: address(nonce),
        data: serializeData(data),
        expiry,
      });
      return { address: attestation, nonce, expiry, transaction: await send(instruction) };
    },
    async read(attestation) {
      const account = await fetchAttestation(client.rpc, address(attestation));
      const schema = await fetchSchema(client.rpc, account.data.schema);
      const data = deserializeAttestationData<AttestationData>(schema.data, account.data.data);
      const hash = data.audit_id_hash;
      return {
        address: attestation,
        data: { ...data, audit_id_hash: Array.isArray(hash) ? Buffer.from(hash).toString("hex") : hash },
        expiry: Number(account.data.expiry),
        signer: account.data.signer,
      };
    },
  };
};

