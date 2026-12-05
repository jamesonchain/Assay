import { HTTPFacilitatorClient } from "@x402/core/server";
import { paymentMiddleware, x402ResourceServer } from "@x402/express";
import { ExactSvmScheme } from "@x402/svm/exact/server";
import type { PaymentConfig } from "./types.js";

export const DEVNET_NETWORK = "solana:EtWTRABZaYq6iMfeYKouRu166VU2xqa1";
export const DEVNET_USDC = "4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDU";

function usdcAmount(price: string): string {
  const match = /^\$(\d+)(?:\.(\d{1,6}))?$/.exec(price.trim());
  if (!match) throw new Error("payment.price_usd must use a dollar value with at most six decimal places");
  return `${match[1]}${(match[2] ?? "").padEnd(6, "0")}`.replace(/^0+(?=\d)/, "");
}

export function createPaymentMiddleware(payment: PaymentConfig) {
  if (payment.network === "solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp" && process.env.ASSAY_ALLOW_MAINNET !== "1") {
    throw new Error("mainnet payments require ASSAY_ALLOW_MAINNET=1");
  }
  const facilitator = new HTTPFacilitatorClient({ url: payment.facilitatorUrl });
  const network = payment.network as `${string}:${string}`;
  const server = new x402ResourceServer(facilitator).register(network, new ExactSvmScheme());
  const middleware = paymentMiddleware({
    "POST /v1/chat/completions": {
      accepts: [{ scheme: "exact", price: { amount: usdcAmount(payment.priceUsd), asset: payment.asset }, network, payTo: payment.payTo }],
      description: "Assay OpenAI compatible inference request",
      mimeType: "application/json",
    },
  }, server, undefined, undefined, false);
  let initialized: Promise<void> | undefined;
  return async (...args: Parameters<typeof middleware>) => {
    initialized ??= server.initialize();
    await initialized;
    return middleware(...args);
  };
}
