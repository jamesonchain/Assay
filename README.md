# Assay

[![CI](https://github.com/jamesonchain/assay/actions/workflows/ci.yml/badge.svg)](https://github.com/jamesonchain/assay/actions/workflows/ci.yml)

Assay checks whether an AI inference provider gives outputs consistent with a trusted reference.

## The problem

A provider can claim to serve one model while serving a different setup. This is hard to check from one response. Assay sends the same prompts to a reference and to the provider. It measures normal noise first. It then reports consistent, different, or inconclusive.

Assay does not say that a provider is cheating. A difference can come from hardware, an engine, quantization, batching, or normal randomness.

## A recorded result

| Type | Setup | Detection rate | False positive rate | Prompts needed | Status |
| --- | --- | ---: | ---: | ---: | --- |
| control | fp16 repeat 1 | not applicable | 0.0 | not applicable | ready |
| control | fp16 batch 8 | not applicable | 0.075 | not applicable | ready |
| swap | 4bit | 1.0 | 0.0375 | 3.0 | ready |

Dataset `real-colab`. Qwen/Qwen2.5-1.5B-Instruct. One Tesla T4. Transformers. 40 prompts. The 160 rows are recorded in `data/groundtruth/qwen-colab.jsonl`. See [BENCHMARKS.md](BENCHMARKS.md) for the generated table and limits.

## Try it in 2 minutes

This demo is local. It needs no GPU, key, funds, or network.

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -e '.[dev]'
assay demo
```

The prompt pool is synthetic. It has 200 prompts. Sampling uses a seed.

## How it works

```text
trusted reference + provider
            | same prompts
            v
       compare outputs
            ^
     noise controls first
            |
            v
   verdict and evidence
```

## What is built

The Python audit engine, async OpenAI compatible client, prompt pool, noise controls, SQLite store, API, evaluator, and terminal demo are tested locally. Tests use mock servers and synthetic fixtures. The committed ground truth file is recorded data from one Colab T4 run.

The Solana attestation publisher is implemented. Its automated tests use mocked RPC and mocked responses. A Devnet run is optional and is not claimed here as completed. The signer is the Assay operator. Solana records the submitted measurement. Solana does not verify model execution.

The OpenAI compatible gateway and x402 payment flow are implemented. Tests use mock providers and a mock facilitator. The gateway has not been presented as a production payment service. Provider payouts and revenue sharing are not built.

## What is not built or not proven

1. Assay does not prove model identity or provider intent.
2. The benchmark does not cover every GPU, engine, model, batch size, or subtle quantization setting.
3. The gateway cannot stop a provider from changing after an audit.
4. Solana does not verify the model output.
5. Production custody, provider payouts, staking, and a provider registry are not built.

## Honest limits

There is no universal threshold.

A reference is a trust choice.

Noise differs between hardware and engines.

Subtle swaps and small samples are harder to detect.

A consistent result does not prove the model is the same.

## More information

1. [Method](docs/METHOD.md)
2. [Limits](docs/LIMITS.md)
3. [Data provenance](docs/DATA_PROVENANCE.md)
4. [Recording guide](docs/RECORDING.md)
5. [Threat model](docs/THREAT_MODEL.md)
6. [Contributing](CONTRIBUTING.md)
7. [License](LICENSE)

## Optional Colab recording

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/jamesonchain/assay/blob/main/notebooks/record_groundtruth.ipynb)

The notebook needs a free Colab T4. It creates a new real dataset. It does not claim that a new run has happened until its file is reviewed and committed.
