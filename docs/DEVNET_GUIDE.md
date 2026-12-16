# Devnet gateway demo

This four-terminal demo routes a paid request to a local synthetic mock provider using the synthetic audit in `scoreboard.json`. It does not use a real inference provider or prove model execution. Payments use Solana Devnet USDC and are real Devnet transactions.

Use a disposable, funded Devnet key. Never use a production key. From the repository root, install the project and create a disposable key if you do not already have one:

```sh
python3 -m pip install -e .
npm install
npm run build
solana-keygen new --no-bip39-passphrase --outfile "$HOME/.config/solana/assay-devnet.json"
solana config set --url devnet
solana airdrop 1 "$(solana address -k "$HOME/.config/solana/assay-devnet.json")"
```

The key-generation command is only needed once. Create the demo gateway config:

```sh
cp gateway.demo.yaml.example gateway.demo.yaml
```

## Terminal 1: set up the recipient and synthetic scoreboard

```sh
export ASSAY_SOLANA_NETWORK=devnet
export ASSAY_SOLANA_RPC_URL=https://api.devnet.solana.com
export ASSAY_SOLANA_KEYPAIR="$HOME/.config/solana/assay-devnet.json"
export ASSAY_GATEWAY_PAY_TO="$(solana address -k "$ASSAY_SOLANA_KEYPAIR")"
export ASSAY_SCOREBOARD=scoreboard.json
assay demo-scoreboard --scoreboard "$ASSAY_SCOREBOARD"
npm run devnet:recipient-ata
```

The scoreboard row is explicitly labeled as a synthetic mock provider. ATA setup creates the recipient's Devnet USDC account if it does not exist.

## Terminal 2: start the gateway

Use the same Devnet wallet address printed by `solana address` in Terminal 1.

```sh
export ASSAY_GATEWAY_CONFIG=gateway.demo.yaml
export ASSAY_SOLANA_KEYPAIR="$HOME/.config/solana/assay-devnet.json"
export ASSAY_GATEWAY_PAY_TO="$(solana address -k "$ASSAY_SOLANA_KEYPAIR")"
npm run start --workspace @assay/gateway
```

The gateway resolves its config and scoreboard paths relative to the directory where `npm` was invoked.

## Terminal 3: start the synthetic mock provider

```sh
assay mock-provider --port 9100
```

It exposes `/v1/models` and `/v1/chat/completions` on localhost, including streaming responses. It always identifies its fixed reply as a synthetic mock provider.

## Terminal 4: send a paid request

Load the disposable Devnet key's base58 value securely; do not put it in a source file or commit it.

```sh
printf "Disposable Devnet private key: "
read -s ASSAY_DISPOSABLE_DEVNET_PRIVATE_KEY
printf "\n"
export ASSAY_DISPOSABLE_DEVNET_PRIVATE_KEY
export ASSAY_GATEWAY_URL=http://127.0.0.1:8787
export ASSAY_DEMO_MODEL=synthetic-mock
npx tsx examples/paying_client.ts
```

The client has a spending cap and prints the gateway response with the settlement transaction signature. The payment goes to the configured Devnet recipient. Do not set `ASSAY_ALLOW_MAINNET=1`; mainnet is disabled by default.
