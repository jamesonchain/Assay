# Benchmarks

Dataset: real-colab
Dataset version: 1
Date: 2026-12-09
Noise mode: same-hardware

| Type | Setup label | Detection rate | False positive rate | Prompts needed | Status |
| --- | --- | ---: | ---: | ---: | --- |
| control | fp16-repeat-1 | None | 0.0 | None | ready |
| control | fp16-repeat-batch-8 | None | 0.075 | None | ready |
| swap | 4bit | 1.0 | 0.0375 | 3.0 | ready |

This result covers one model (Qwen2.5 1.5B Instruct), one GPU (Tesla T4), one engine (transformers), one swap type (4 bit), and 40 prompts. Changing only the batch size caused some false flags.
