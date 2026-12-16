# Devnet guide

This guide covers the Assay attestation demo. It does not claim that the attestation verifies model execution. It records the result measured by the Assay operator.

The `assay demo-scoreboard` demo attestation is for a mock provider, not a real provider.

The demo uses Solana Devnet. It has not been run by this repository's CI. A demo key is disposable and is never production custody. The attestation and payment commands are optional. They need a funded Devnet key, a scoreboard, and network access.

## Prepare a key

Install the Solana CLI, then create a disposable key outside the repository.

```sh
solana-keygen new --no-bip39-passphrase --outfile "$HOME/.config/solana/assay-devnet.json"
solana config set --url devnet
solana address -k "$HOME/.config/solana/assay-devnet.json"
solana airdrop 1 "$(solana address -k "$HOME/.config/solana/assay-devnet.json")"
```

Set the key path and the scoreboard path.

```sh
export ASSAY_SOLANA_NETWORK=devnet
export ASSAY_SOLANA_RPC_URL=https://api.devnet.solana.com
export ASSAY_SOLANA_KEYPAIR="$HOME/.config/solana/assay-devnet.json"
export ASSAY_SCOREBOARD=scoreboard.json
```

The scoreboard must contain at least one audit row. It can be produced by `assay run-scheduled`. Old rows without `audit_id_hash` remain usable because the publisher recomputes the hash.

## Create the credential and schema

```sh
npm install
npm run build
export ASSAY_ATTEST_STATE=.assay-attest.json
node attest/dist/src/cli.js create-credential assay-auditor
export ASSAY_SAS_CREDENTIAL=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(".assay-attest.json")).credential)')
node attest/dist/src/cli.js create-schema assay-audit-v1
export ASSAY_SAS_SCHEMA=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(".assay-attest.json")).schema)')
```

## Publish and verify

Set the provider id to one row in the scoreboard.

```sh
export ASSAY_PROVIDER_ID=provider
export ASSAY_ATTESTATION=$(node attest/dist/src/cli.js publish --scoreboard "$ASSAY_SCOREBOARD")
node attest/dist/src/cli.js verify --scoreboard "$ASSAY_SCOREBOARD"
```

The published data is signed by the Assay operator key. It is not a Solana proof that a model ran. It is a public record of an Assay measurement.

## Mainnet warning

Mainnet is disabled by default. Do not set `ASSAY_ALLOW_MAINNET=1` unless you have reviewed the transaction, payer, expiry, and key custody. The demo key setup is not production custody.

Official references: [Solana Attestations](https://solana.com/docs/tools/attestations), [Create Schema](https://solana.com/docs/tools/attestations/instructions/create-schema), and [Create Attestation](https://solana.com/docs/tools/attestations/instructions/create-attestation).

## Start the paid gateway

Copy the example gateway config. Set `pay_to` to the public address of the disposable Devnet wallet. Keep `enabled: false` until the provider routing works.

```sh
cp gateway.yaml.example gateway.yaml
export ASSAY_GATEWAY_CONFIG=gateway.yaml
```

Create the recipient token account with the idempotent setup command. This sends a Devnet transaction and is not run by CI.

```sh
export ASSAY_GATEWAY_PAY_TO="$(solana address -k "$ASSAY_SOLANA_KEYPAIR")"
npm run devnet:recipient-ata
```

Set `payment.enabled` to `true`, set the same public address in `gateway.yaml`, and start the gateway.

```sh
npm run build
npm run start --workspace @assay/gateway
```

In another terminal, set the disposable private key in base58 form and run the paying example.

```sh
export ASSAY_DISPOSABLE_DEVNET_PRIVATE_KEY=the_external_base58_key
npx tsx examples/paying_client.ts
```

The example accepts only the configured Devnet network and USDC mint and has a spending cap. A payment goes to the gateway operator. It does not verify model execution. Read the attestation with `npx assay-attest verify --scoreboard "$ASSAY_SCOREBOARD"`.
