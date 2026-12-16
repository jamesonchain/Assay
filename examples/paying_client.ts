import { base58 } from "@scure/base";
import { createKeyPairSignerFromBytes } from "@solana/kit";
import { decodePaymentResponseHeader } from "@x402/core/http";
import { wrapFetchWithPaymentFromConfig } from "@x402/fetch";
import { toClientSvmSigner, ExactSvmScheme } from "@x402/svm";

const network = "solana:EtWTRABZaYq6iMfeYKouRu166VU2xqa1";
const asset = "4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDU";
const gatewayUrl = process.env.ASSAY_GATEWAY_URL ?? "http://127.0.0.1:8787";
const endpoint = new URL("/v1/chat/completions", gatewayUrl).toString();
const model = process.env.ASSAY_DEMO_MODEL ?? "synthetic-mock";
const privateKey = process.env.ASSAY_DISPOSABLE_DEVNET_PRIVATE_KEY;
if (!privateKey) throw new Error("ASSAY_DISPOSABLE_DEVNET_PRIVATE_KEY is required and must be a disposable Devnet key");

const signer = toClientSvmSigner(await createKeyPairSignerFromBytes(base58.decode(privateKey)));
const maxRequestAmount = 1000n;
let spent = 0n;
const fetchWithPayment = wrapFetchWithPaymentFromConfig(fetch, {
  schemes: [{ network, client: new ExactSvmScheme(signer) }],
  paymentRequirementsSelector: (_version, accepts) => {
    const selected = accepts.find((requirement) => requirement.network === network && requirement.asset === asset);
    if (!selected) throw new Error("gateway did not offer the configured Devnet USDC payment");
    if (BigInt(selected.amount) > maxRequestAmount) throw new Error("request amount exceeds the client cap");
    if (spent + BigInt(selected.amount) > maxRequestAmount) throw new Error("spending cap exceeded");
    spent += BigInt(selected.amount);
    return selected;
  },
});

const response = await fetchWithPayment(endpoint, {
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify({ model, messages: [{ role: "user", content: "Say hello" }] }),
});
const body = await response.json();
const paymentResponseHeader = response.headers.get("payment-response");
if (!paymentResponseHeader) throw new Error("gateway response did not include settlement details");
const settlement = decodePaymentResponseHeader(paymentResponseHeader);
if (typeof settlement.transaction !== "string" || settlement.transaction.length === 0) {
  throw new Error("gateway settlement did not include a transaction signature");
}
console.log(JSON.stringify({ response: body, settlement_signature: settlement.transaction }, null, 2));
