# Benchmarks

Dataset: real-colab
Dataset version: 4
Date: 2026-12-10
Noise mode: same-hardware
Input files: data/groundtruth/qwen-colab.jsonl, data/groundtruth/qwen-extra-colab-v2.jsonl, data/groundtruth/tinyllama-4bit-colab-v3.jsonl
Rows: 420

| Type | Model | Setup label | Control type | Detection rate | False positive rate | Prompts needed | Status |
| --- | --- | --- | --- | ---: | ---: | ---: | --- |
| swap | Qwen/Qwen2.5-1.5B-Instruct | 4bit | not applicable | 1.0 | 0.0375 | 3.0 | ready |
| swap | Qwen/Qwen2.5-1.5B-Instruct | 8bit | not applicable | 0.9 | 0.0375 | 3.0 | ready |
| control | Qwen/Qwen2.5-1.5B-Instruct | control-cross-engine-vllm | cross engine vLLM | None | 0.075 | None | ready |
| control | Qwen/Qwen2.5-1.5B-Instruct | fp16-repeat-1 | same engine | None | 0.0 | None | ready |
| control | Qwen/Qwen2.5-1.5B-Instruct | fp16-repeat-batch-8 | batch size | None | 0.075 | None | ready |
| swap | TinyLlama/TinyLlama-1.1B-Chat-v1.0 | tinyllama-4bit | not applicable | 0.925 | 0.0125 | 3.0 | ready |
| control | TinyLlama/TinyLlama-1.1B-Chat-v1.0 | tinyllama-fp16-repeat-1 | same engine | None | 0.0 | None | ready |
| control | TinyLlama/TinyLlama-1.1B-Chat-v1.0 | tinyllama-fp16-repeat-batch-8 | batch size | None | 0.025 | None | ready |

## Skipped rows
* excluded: source qwen-extra-colab-v2.jsonl, setup tinyllama-4bit: 40 of 40 outputs are identical to tinyllama-fp16. The run is treated as unverified quantization and is excluded from evaluation.

The file `data/groundtruth/qwen-extra-colab.jsonl` is superseded by `data/groundtruth/qwen-extra-colab-v2.jsonl` and is not used here.

For this same hardware evaluation, false positive rates on swap rows use same engine controls only. Cross engine controls are separate rows.

## Teacher forced verification

No teacher forced result is included in this file. When produced, its values come only from the recorded output rows and a reference model run. The result measures agreement with the reference argmax and the reference log probability of the recorded tokens. It does not prove model identity, serving intent, or that the reference model is correct.

Limits include tokenizer differences, prompt formatting, output truncation, model version changes, and the trust placed in the reference model. A teacher forced score is not a universal threshold. It must be read with the recorded setup, noise controls, and skipped rows.
