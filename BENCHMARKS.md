# Benchmarks

Dataset: real-colab
Dataset version: 2
Date: 2026-12-10
Noise mode: same-hardware
Input files: data/groundtruth/qwen-colab.jsonl, data/groundtruth/qwen-extra-colab.jsonl
Rows: 300

| Type | Model | Setup label | Control type | Detection rate | False positive rate | Prompts needed | Status |
| --- | --- | --- | --- | ---: | ---: | ---: | --- |
| swap | Qwen/Qwen2.5-1.5B-Instruct | 4bit | not applicable | 1.0 | 0.0375 | 3.0 | ready |
| swap | Qwen/Qwen2.5-1.5B-Instruct | 8bit | not applicable | 0.9 | 0.0375 | 3.0 | ready |
| control | Qwen/Qwen2.5-1.5B-Instruct | control-cross-engine-vllm | cross engine vLLM | None | 0.7692307692307693 | None | ready |
| control | Qwen/Qwen2.5-1.5B-Instruct | fp16-repeat-1 | same engine | None | 0.0 | None | ready |
| control | Qwen/Qwen2.5-1.5B-Instruct | fp16-repeat-batch-8 | batch size | None | 0.075 | None | ready |
| swap | TinyLlama/TinyLlama-1.1B-Chat-v1.0 | tinyllama-4bit | not applicable | None | None | None | inconclusive |

## Skipped rows
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p001 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p002 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p003 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p004 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p005 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p006 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p007 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p008 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p009 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p011 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p014 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p017 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p020 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p021 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p022 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p026 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p027 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p028 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p029 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p030 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p031 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p033 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p034 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p036 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p037 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p038 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct
* model Qwen/Qwen2.5-1.5B-Instruct, setup control-cross-engine-vllm: prompt p040 has no matching fp16 reference for model Qwen/Qwen2.5-1.5B-Instruct

## Teacher forced verification

No teacher forced result is included in this file. When produced, its values come only from the recorded output rows and a reference model run. The result measures agreement with the reference argmax and the reference log probability of the recorded tokens. It does not prove model identity, serving intent, or that the reference model is correct.

Limits include tokenizer differences, prompt formatting, output truncation, model version changes, and the trust placed in the reference model. A teacher forced score is not a universal threshold. It must be read with the recorded setup, noise controls, and skipped rows.
