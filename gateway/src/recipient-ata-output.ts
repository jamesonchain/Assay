export interface RecipientAtaOutputMetadata {
  owner: string;
  mint: string;
  address: string;
  network: string;
}

type RecipientAtaOutcome =
  | { status: "already exists" }
  | { status: "created"; transaction: { context: { signature: string } } };

export type RecipientAtaOutput = RecipientAtaOutputMetadata &
  ({ status: "already exists" } | { status: "created"; signature: string });

export function recipientAtaOutput(
  metadata: RecipientAtaOutputMetadata,
  outcome: RecipientAtaOutcome,
): RecipientAtaOutput {
  if (outcome.status === "already exists") {
    return { ...metadata, status: outcome.status };
  }
  return {
    ...metadata,
    status: outcome.status,
    signature: outcome.transaction.context.signature,
  };
}
