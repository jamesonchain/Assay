import { mkdtemp, mkdir, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";

import { afterEach, describe, expect, it, vi } from "vitest";

import { loadConfig } from "../src/config.js";
import { resolveInvocationPath } from "../src/paths.js";

afterEach(() => vi.unstubAllEnvs());

describe("invocation-relative paths", () => {
  it("resolves gateway config and scoreboard from INIT_CWD", async () => {
    const invocationDirectory = await mkdtemp(join(tmpdir(), "assay-invocation-"));
    const workspaceDirectory = join(invocationDirectory, "gateway");
    await mkdir(workspaceDirectory);
    await writeFile(
      join(invocationDirectory, "gateway.yaml"),
      "scoreboard: scoreboard.json\nproviders:\n  - id: demo\n    base_url: http://localhost/v1\n    models: [synthetic-mock]\n    assay_provider_id: demo\n",
    );
    vi.stubEnv("INIT_CWD", invocationDirectory);

    try {
      const configPath = resolveInvocationPath("gateway.yaml", undefined, workspaceDirectory);
      const config = await loadConfig(configPath);

      expect(configPath).toBe(join(invocationDirectory, "gateway.yaml"));
      expect(config.scoreboard).toBe(join(invocationDirectory, "scoreboard.json"));
    } finally {
      await rm(invocationDirectory, { recursive: true, force: true });
    }
  });

  it("falls back to cwd when INIT_CWD is unset", () => {
    vi.stubEnv("INIT_CWD", "");
    expect(resolveInvocationPath("scoreboard.json", undefined, "/workspace/gateway")).toBe(
      "/workspace/gateway/scoreboard.json",
    );
  });
});
