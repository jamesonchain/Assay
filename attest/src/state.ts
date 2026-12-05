import { readFile, writeFile } from "node:fs/promises";

import type { PublishedAttestation } from "./backend.js";

export interface AttestState {
  readonly credential?: string;
  readonly schema?: string;
  readonly published: Record<string, PublishedAttestation>;
}

const emptyState = (): AttestState => ({ published: {} });

export const loadState = async (path: string): Promise<AttestState> => {
  try {
    const parsed: unknown = JSON.parse(await readFile(path, "utf8"));
    if (!parsed || typeof parsed !== "object" || !("published" in parsed)) {
      throw new Error("state file must contain a published object");
    }
    return parsed as AttestState;
  } catch (error) {
    if (error instanceof Error && "code" in error && error.code === "ENOENT") return emptyState();
    throw error;
  }
};

export const saveState = async (path: string, state: AttestState): Promise<void> => {
  await writeFile(path, `${JSON.stringify(state, null, 2)}\n`, "utf8");
};

