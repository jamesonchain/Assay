# Assay

Assay is an open source audit engine for AI inference providers. It sends the same prompts to a trusted reference and a provider, measures the difference, and reports a verdict with an evidence based confidence level.

Assay does not prove that a provider is cheating. A difference can come from hardware, an inference engine, quantization, batching, or normal randomness.

## Observed result

In the owner's Colab run, a test of Qwen2.5 1.5B Instruct used 12 prompts, greedy decoding, and 48 new tokens.

* The same model and setup produced 100 percent identical outputs in a repeat run.
* The same model with 8 prompts in one batch produced 100 percent identical outputs.
* A 4 bit compressed model produced 0 percent identical outputs. The first difference appeared after 6.8 tokens on average.

These are results from that run, not a universal benchmark. The test did not cover different GPUs, serving engines, 8 bit or fp8 swaps, or small samples.

## Quickstart

```sh
python -m venv .venv
. .venv/bin/activate
pip install -e '.[dev]'
ruff check .
pytest
assay sample --count 3 --seed 7
```

The prompt pool is synthetic. It has 200 prompts and can grow without changing the sampling interface.

Real audits need two OpenAI compatible endpoints. Put endpoint URLs and model names in a local provider configuration file. Put keys in environment variables. Never commit keys.

## Record a real GPU dataset

The repository does not contain a real ground truth dataset. Use the free Colab notebook to create one on a T4. The notebook downloads the JSONL file to your computer. Review it before committing it.

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/jamesonchain/assay/blob/main/notebooks/record_groundtruth.ipynb)

## Solana layers

Layer B publishes an Assay audit result as a Solana Attestation Service record. The Assay operator signs it. Solana records what Assay measured. It does not verify model execution.

Layer C is an OpenAI compatible gateway. It reads the scoreboard and routes to a provider with a `consistent` result by default. It can require an exact x402 payment in Devnet USDC.

```text
reference and provider
          |
        Assay  ->  scoreboard JSON  ->  Solana attestation
          |                 |
          +------------> gateway  <--- x402 payment
                              |
                         provider response
```

Routing reduces risk. It does not guarantee which model answered. Payment goes to the gateway operator. Provider payouts are not built. See `docs/DEVNET_GUIDE.md`, `docs/GATEWAY.md`, and `docs/PAYMENTS.md`.

## Reading a verdict

`consistent` means the observed outputs are consistent with the reference and the measured noise. `different` means the observed difference is larger than the measured noise. `inconclusive` means there is not enough evidence or the baseline is too wide.

These are evidence labels, not claims about intent or identity. A pass does not prove that the model is the same.

## Status

The local comparison, provider client, prompt pool, noise model, SQLite store, JSON API, ground truth format, and test fixtures are available. GPU data generation is optional and is not run in normal CI.

## License

Apache 2.0.

