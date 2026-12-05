import { base58 } from "@scure/base";
import { createKeyPairSignerFromBytes } from "@solana/kit";
import { wrapFetchWithPaymentFromConfig } from "@x402/fetch";
import { toClientSvmSigner, ExactSvmScheme } from "@x402/svm";

const network = "solana:EtWTRABZaYq6iMfeYKouRu166VU2xqa1";
const asset = "4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDU";
const endpoint = process.env.ASSAY_GATEWAY_URL ?? "http://127.0.0.1:8787/v1/chat/completions";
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
  body: JSON.stringify({ model: process.env.ASSAY_MODEL ?? "Qwen/Qwen2.5-1.5B-Instruct", messages: [{ role: "user", content: "Say hello" }] }),
});
console.log(await response.text());
