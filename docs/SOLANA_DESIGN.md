# Solana layers design

Assay has two optional Solana layers. Layer B publishes an attestation. Layer C accepts a paid request and routes it using the public scoreboard.

Neither layer verifies model execution. Solana records the result Assay measured. A gateway route based on `consistent` reduces one risk. It does not guarantee which model answered.

## Attested data

The Assay operator signs a compact attestation with these fields:

| Field | Stored type | Meaning |
| --- | --- | --- |
| `provider_id` | String | Provider id from the scoreboard. |
| `claimed_model` | String | Claimed model name. |
| `verdict` | String | `consistent`, `different`, or `inconclusive`. |
| `sample_size` | U32 | Number of prompts in the audit. |
| `effect_size_bps` | I32 | Effect size multiplied by 100. |
| `confidence_low_bps` | I32 | Lower interval bound multiplied by 100. |
| `confidence_high_bps` | I32 | Upper interval bound multiplied by 100. |
| `noise_level_bps` | U32 | Noise level multiplied by 100. |
| `methodology_version` | String | Assay methodology version. |
| `audit_id_hash` | VecU8 | 32 byte SHA 256 hash of canonical public audit data. |
| `audit_timestamp` | String | ISO 8601 audit timestamp. |

The scaled integer fields avoid floating point values in the schema. The schema uses SAS compact layout types. Strings remain variable length, so readers must apply normal size limits.

## Canonical audit id

The canonical JSON uses the ten public fields below in sorted key order. It has no spaces and is encoded as UTF 8. Numeric values are integer basis points where stated.

```json
{"audit_timestamp":"2026-12-05T00:00:00Z","claimed_model":"model","confidence_high_bps":100,"confidence_low_bps":-100,"effect_size_bps":0,"methodology_version":"1","noise_level_bps":0,"provider_id":"provider","sample_size":12,"verdict":"consistent"}
```

`audit_id_hash` is the lowercase hexadecimal SHA 256 digest of those exact bytes. The scoreboard may already contain old rows without `audit_id_hash`. Readers compute it from the other fields. New scoreboard writes add both `audit_timestamp` and `audit_id_hash` without removing old fields.

## Trust model

The signer is the Assay operator. The attestation is only as trustworthy as that operator, the reference endpoint, and the audit method. Anyone can read the public attestation. Anyone can recompute the audit id from the public scoreboard data.

Credentials authorize signers. Schemas define the data layout. Attestations contain the data, a unique nonce, and an expiry. A paused schema must reject new publications. An expired attestation is not current evidence.

## Costs and networks

The demo defaults to Solana Devnet. The payer needs Devnet SOL for transaction fees and rent. Exact costs depend on transaction size, account state, and network conditions. This project does not claim a fixed cost. Mainnet is disabled unless an explicit environment flag enables it. Never use a demo key for production custody.

## x402 boundary

x402 V2 protects the gateway resource with an exact fixed payment. Payment goes to the gateway operator. Provider payouts and revenue sharing are not built. Payment verification does not verify model execution.

