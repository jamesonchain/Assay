# Assay 0.1.0 release notes

This file is a draft. No GitHub release has been created.

## Included

1. A Python audit engine for OpenAI compatible providers.
2. Reproducible prompt sampling and noise controls.
3. Ground truth validation and evaluation commands.
4. A recorded Qwen/Qwen2.5-1.5B-Instruct file from one Colab Tesla T4 run.
5. A local terminal demo that needs no GPU or key.
6. A FastAPI JSON API and SQLite audit store.
7. Solana attestation and x402 gateway packages with mocked automated tests.

## Limits

The recorded benchmark covers one model, one GPU, one engine, one swap type, and 40 prompts. It does not prove model identity or provider intent.

The Solana tests do not prove that a Devnet transaction was run. Solana does not verify model execution. The gateway routes by a public audit result and does not guarantee which model answered.

This is not a production custody, payout, staking, or provider registry release.
