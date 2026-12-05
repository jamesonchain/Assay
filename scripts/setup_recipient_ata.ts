import { getCreateAssociatedTokenIdempotentInstructionAsync } from "@solana-program/token";
import { createClient, type Address } from "@solana/kit";
import { solanaRpc } from "@solana/kit-plugin-rpc";
import { payerFromFile } from "@solana/kit-plugin-signer";

const network = process.env.ASSAY_SOLANA_NETWORK ?? "devnet";
if (network !== "devnet" || process.env.ASSAY_ALLOW_MAINNET === "1") throw new Error("recipient ATA setup is limited to Devnet");
const keypairPath = process.env.ASSAY_SOLANA_KEYPAIR;
const owner = process.env.ASSAY_GATEWAY_PAY_TO;
const mint = process.env.ASSAY_PAYMENT_MINT ?? "4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDU";
if (!keypairPath || !owner) throw new Error("ASSAY_SOLANA_KEYPAIR and ASSAY_GATEWAY_PAY_TO are required");

const client = await createClient().use(payerFromFile(keypairPath)).use(solanaRpc({ rpcUrl: process.env.ASSAY_SOLANA_RPC_URL ?? "https://api.devnet.solana.com", transactionConfig: { version: 1 } }));
const instruction = await getCreateAssociatedTokenIdempotentInstructionAsync({ payer: client.payer, owner: owner as Address, mint: mint as Address });
const signature = await client.sendTransaction(instruction);
console.log(JSON.stringify({ owner, mint, signature: String(signature), network }, null, 2));
