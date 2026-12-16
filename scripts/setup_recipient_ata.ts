import {
  findAssociatedTokenPda,
  getCreateAssociatedTokenIdempotentInstructionAsync,
  TOKEN_PROGRAM_ADDRESS,
} from "@solana-program/token";
import { createClient, type Address } from "@solana/kit";
import { solanaRpc } from "@solana/kit-plugin-rpc";
import { payerFromFile } from "@solana/kit-plugin-signer";

import { recipientAtaOutput } from "../gateway/src/recipient-ata-output.js";

const network = process.env.ASSAY_SOLANA_NETWORK ?? "devnet";
if (network !== "devnet" || process.env.ASSAY_ALLOW_MAINNET === "1") throw new Error("recipient ATA setup is limited to Devnet");
const keypairPath = process.env.ASSAY_SOLANA_KEYPAIR;
const owner = process.env.ASSAY_GATEWAY_PAY_TO;
const mint = process.env.ASSAY_PAYMENT_MINT ?? "4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDU";
if (!keypairPath || !owner) throw new Error("ASSAY_SOLANA_KEYPAIR and ASSAY_GATEWAY_PAY_TO are required");

const client = await createClient().use(payerFromFile(keypairPath)).use(solanaRpc({ rpcUrl: process.env.ASSAY_SOLANA_RPC_URL ?? "https://api.devnet.solana.com", transactionConfig: { version: 1 } }));
const [ata] = await findAssociatedTokenPda({
  owner: owner as Address,
  mint: mint as Address,
  tokenProgram: TOKEN_PROGRAM_ADDRESS,
});
const metadata = { owner, mint, address: ata, network };
const existingAccount = await client.rpc.getAccountInfo(ata).send();
if (existingAccount.value) {
  console.log(JSON.stringify(recipientAtaOutput(metadata, { status: "already exists" }), null, 2));
} else {
  const instruction = await getCreateAssociatedTokenIdempotentInstructionAsync({
    payer: client.payer,
    ata,
    owner: owner as Address,
    mint: mint as Address,
  });
  const transaction = await client.sendTransaction(instruction);
  console.log(
    JSON.stringify(
      recipientAtaOutput(metadata, { status: "created", transaction }),
      null,
      2,
    ),
  );
}
