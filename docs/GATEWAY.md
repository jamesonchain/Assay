# Gateway

The gateway accepts the OpenAI chat completion shape. It reads the public Assay scoreboard before each request. It selects the lowest priority number among providers that serve the requested model and pass the configured verdict rule.

The default rule requires `consistent`. `allow-inconclusive` also permits an inconclusive audit. `allow-all` is for testing and removes the verdict filter. An audit older than the configured limit is treated as inconclusive.

The gateway adds `x-assay-provider`, `x-assay-audit-id`, `x-assay-verdict`, and `x-assay-audit-age-seconds` to successful responses. It falls back after an upstream error and opens a small circuit after repeated failures.

This routing reduces risk. It does not prove which model answered. Solana attestations do not verify model execution. A provider can change behavior after an audit or detect audit traffic. See `docs/THREAT_MODEL.md`.

Copy `gateway.yaml.example` to a private file. Put only environment variable names in it. Put API keys in the environment.
