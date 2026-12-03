# Assay

Assay checks whether an AI inference provider is consistent with a trusted reference. It sends the same prompts to both endpoints, measures the difference, and reports a verdict with an honest confidence level.

Assay does not prove that a provider is cheating. A difference can come from hardware, an inference engine, quantization, batching, or normal randomness.

## Why this works

A free test on Qwen2.5 1.5B Instruct used 12 prompts, greedy decoding, and 48 new tokens.

* The same model and setup gave 100 percent identical outputs when run again.
* The same model with 8 prompts at once gave 100 percent identical outputs.
* A 4 bit compressed model gave 0 percent identical outputs. The first difference came after 6.8 tokens on average.

This is a recorded result from the test described by the project author. It is not a universal benchmark. It did not cover different GPUs, serving engines, 8 bit or fp8 swaps, or small samples.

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

Real audits need two OpenAI compatible endpoints. Put endpoint URLs and model names in a local providers file. Put keys in environment variables. Do not commit keys.

## Reading a verdict

`consistent` means the observed outputs are consistent with the reference and the measured noise. `different` means the observed difference is larger than the measured noise. `inconclusive` means there is not enough evidence or the baseline is too wide.

These are evidence labels, not claims about intent or identity. A pass does not prove that the model is the same.

## Status

The local comparison, provider client, prompt pool, noise model, SQLite store, JSON API, ground truth format, and test fixtures are available. GPU data generation is optional and is not run in normal CI.

## License

Apache 2.0.

