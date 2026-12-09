# Terminal demo

This is a local demo of the audit result. It takes about 90 seconds when read aloud. It needs no GPU, key, funds, or network.

## 1. Install Assay

Run:

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -e '.[dev]'
```

You should see the package install without an error.

Say: “Assay is now installed in a local virtual environment.”

## 2. Run the offline demo

Run:

```sh
assay demo
```

The first section shows prompt `p083`. The recorded fp16 output starts with `Sure!`. The recorded 4 bit output starts with `1.`. The first differing token is token 1.

Say: “This is one visible example of a 4 bit output splitting from the fp16 reference immediately.”

## 3. Show the controls

The next section prints:

```text
fp16-repeat-1: 0/40 prompts differed
fp16-repeat-batch-8: 3/40 prompts differed
```

Say: “The repeated fp16 run matched. Changing only the batch size produced three different prompts in this recorded run.”

## 4. Show the evaluation

The evaluation section prints:

```text
Swap type | Detection rate | False positive rate | Prompts needed
4bit | 1.0 | 0.0375 | 3.0
```

Say: “This result is for one model, one Tesla T4, one Transformers engine, one swap type, and 40 prompts.”

The final section prints the dataset note and this exact limit:

```text
One model, one GPU, one swap type. See LIMITS.md.
```

Say: “A consistent result does not prove model identity. Assay reports measured evidence.”

For a screen recording with pauses, run `scripts/demo.sh`. For the plain version, run `scripts/demo_plain.sh`.

## Only after the Devnet run works

The following steps need a disposable funded Devnet key, network access, a scoreboard, and the tools in [docs/DEVNET_GUIDE.md](docs/DEVNET_GUIDE.md). They have not been run by CI.

Prepare the key and environment:

```sh
solana-keygen new --no-bip39-passphrase --outfile "$HOME/.config/solana/assay-devnet.json"
solana config set --url devnet
solana address -k "$HOME/.config/solana/assay-devnet.json"
solana airdrop 1 "$(solana address -k "$HOME/.config/solana/assay-devnet.json")"
export ASSAY_SOLANA_NETWORK=devnet
export ASSAY_SOLANA_RPC_URL=https://api.devnet.solana.com
export ASSAY_SOLANA_KEYPAIR="$HOME/.config/solana/assay-devnet.json"
export ASSAY_SCOREBOARD=scoreboard.json
```

Create the attestation state:

```sh
npm install
npm run build
export ASSAY_ATTEST_STATE=.assay-attest.json
node attest/dist/src/cli.js create-credential assay-auditor
export ASSAY_SAS_CREDENTIAL=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(".assay-attest.json")).credential)')
node attest/dist/src/cli.js create-schema assay-audit-v1
export ASSAY_SAS_SCHEMA=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(".assay-attest.json")).schema)')
export ASSAY_PROVIDER_ID=provider
export ASSAY_ATTESTATION=$(node attest/dist/src/cli.js publish --scoreboard "$ASSAY_SCOREBOARD")
node attest/dist/src/cli.js verify --scoreboard "$ASSAY_SCOREBOARD"
```

Start the gateway and make a paid request:

```sh
cp gateway.yaml.example gateway.yaml
export ASSAY_GATEWAY_CONFIG=gateway.yaml
export ASSAY_GATEWAY_PAY_TO="$(solana address -k "$ASSAY_SOLANA_KEYPAIR")"
npm run devnet:recipient-ata
npm run build
npm run start --workspace @assay/gateway
```

In another terminal, set the disposable private key and run:

```sh
export ASSAY_DISPOSABLE_DEVNET_PRIVATE_KEY=the_external_base58_key
npx tsx examples/paying_client.ts
```

The attestation records what Assay measured. Solana does not verify model execution. Payment goes to the gateway operator. Provider payouts are not built.
