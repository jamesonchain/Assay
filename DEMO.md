# Two minute demo

This demo uses local providers. Devnet is used only when you choose to run the optional transaction steps. It has not been run by CI.

First run Layer A and create a scoreboard. This optional live-provider step needs two OpenAI compatible endpoints. Create the private config from the example and fill in real endpoint details before running it.

```sh
cp providers.example.yaml providers.yaml
pip install -e '.[dev]'
assay run-scheduled --config providers.yaml --scoreboard scoreboard.json
```

Create and publish the Devnet attestation using `docs/DEVNET_GUIDE.md`. Create the recipient token account, enable payment in `gateway.yaml`, then start the gateway.

```sh
npm run devnet:recipient-ata
npm run build
npm run start --workspace @assay/gateway
```

Pay for one request with the disposable client.

```sh
npx tsx examples/paying_client.ts
```

The gateway routes to the provider with a recent `consistent` audit. Change that provider row to `different` and refresh the scoreboard. The same request is refused when `routing.mode` is `require-consistent`.

Read the attestation back.

```sh
npx assay-attest verify --scoreboard scoreboard.json
```

The attestation records an Assay measurement. It does not prove that a model ran. The x402 payment goes to the gateway operator. Provider payouts are not built.
