# x402 payments

The gateway uses x402 V2 with the official exact scheme for Solana. The price is flat per request. The configured recipient is the gateway operator. Provider payouts and revenue sharing are not built.

Devnet is the default. The network and token mint are configuration values. The example configuration uses the Devnet USDC mint from the official Solana x402 guide. Mainnet needs an explicit `ASSAY_ALLOW_MAINNET=1` setting and a separate review of the recipient, mint, facilitator, key custody, and spending limits.

The paying example accepts only the configured Devnet network and mint. It also enforces a local amount cap and a total spending cap. Its private key must come from `ASSAY_DISPOSABLE_DEVNET_PRIVATE_KEY`. Use a disposable funded Devnet key. This is not production custody.

Payment proves that the facilitator accepted a token transfer. It does not prove which model answered. The gateway routes using Assay's public audit result, but routing does not guarantee model execution.

The server creates no provider payout. A payment goes to the gateway operator. Use the official x402 documentation for the current protocol headers and facilitator behavior:

https://solana.com/docs/payments/agentic-payments/intro-to-x402
