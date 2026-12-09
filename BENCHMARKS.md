# Benchmarks

Dataset: real-colab
Dataset version: 1
Date: 2026-12-09
Noise mode: same-hardware

| Type | Setup label | Control kind | Detection rate | False positive rate | Prompts needed | Status |
| --- | --- | --- | ---: | ---: | ---: | --- |
| control | fp16-repeat-1 | same-engine | None | 0.0 | None | ready |
| control | fp16-repeat-batch-8 | same-engine | None | 0.075 | None | ready |
| swap | 4bit | not-applicable | 1.0 | 0.0375 | 3.0 | ready |

This result covers one model (Qwen2.5 1.5B Instruct), one GPU (Tesla T4), one engine (transformers), one swap type (4 bit), and 40 prompts. The two controls are same-engine Transformers runs. Changing only the batch size caused some false flags.

Limits: the extra recording notebook has not been run here, so this benchmark contains no recorded vLLM cross-engine control, no recorded Qwen 8bit result, and no recorded second-model result. These results come from one Colab environment and are not universal evidence about other GPUs, engines, models, quantization settings, or prompt samples. The benchmark reports measured output differences. It does not prove model identity or intent.
