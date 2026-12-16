import { describe, expect, it } from "vitest";

import { recipientAtaOutput } from "../src/recipient-ata-output.js";

const metadata = {
  owner: "owner",
  mint: "mint",
  address: "associated-token-account",
  network: "devnet",
};

describe("recipient ATA output", () => {
  it("prints the base58 signature string from the send result context", () => {
    const signature = "5".repeat(88);
    const output = recipientAtaOutput(metadata, {
      status: "created",
      transaction: { context: { signature } },
    });

    expect(output).toEqual({ ...metadata, status: "created", signature });
    expect(JSON.stringify(output)).not.toContain("[object Object]");
  });

  it("reports an existing account with its address", () => {
    expect(recipientAtaOutput(metadata, { status: "already exists" })).toEqual({
      ...metadata,
      status: "already exists",
    });
  });
});
