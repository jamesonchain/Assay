# Record ground truth data

The repository can contain recorded ground truth files. Test fixture data is synthetic. A notebook output is recorded only after it finishes on a real GPU and the file is reviewed.

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/jamesonchain/assay/blob/main/notebooks/record_groundtruth.ipynb)

## Free Google Colab path

1. Open the notebook with the Open in Colab button above.

2. In Colab, choose `Runtime`, then `Change runtime type`, then choose `T4 GPU`.

3. Run the cells from top to bottom. The first cell installs Transformers and bitsandbytes. No paid API key is needed.

4. The next cell clones `github.com/jamesonchain/assay` and installs the repository with its GPU dependencies.

5. The recording cell downloads `Qwen/Qwen2.5-1.5B-Instruct` from Hugging Face. It samples 40 prompts from the synthetic prompt pool with seed 7. It uses greedy decoding and 48 new tokens.

6. The recording cell writes four setups to `data/groundtruth/qwen-colab.jsonl`. They are `fp16`, `4bit`, `fp16-repeat-1`, and `fp16-repeat-batch-8`. The last setup uses batch size 8. The notebook skips 8 bit because it is too slow for this free run.

7. The validation cell checks every row. The summary cell prints the row count, setup counts, prompt counts, model, and GPU name. The final cell downloads the JSONL file to your computer.

8. Keep the downloaded file only if the notebook completed on a real GPU. Check the recorded GPU name, setup labels, timestamps, model name, and row count. The repository still has no real dataset until you add this reviewed file.

## Add the reviewed file

Put the downloaded file in the repository at `data/groundtruth/qwen-colab.jsonl`. Do not change recorded rows by hand. If you need to fix a run, run the notebook again.

The source script records `logprobs` as null because this Transformers path does not request provider log probabilities. Text and token fields are still recorded.

The setup labels are measurements from one Colab environment. They do not prove that every T4, GPU, or serving engine behaves the same way.

Put the file in `data/`, run `assay validate-data` and `assay evaluate` with dataset label `real-colab`, and commit.

## Extra cross-engine and model path

The extra notebook records a separate file named `qwen-extra-colab-v2.jsonl`. It does not edit or overwrite `qwen-colab.jsonl` or the older `qwen-extra-colab.jsonl` file.

[![Open extra recording notebook in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/jamesonchain/assay/blob/main/notebooks/record_groundtruth_extra.ipynb)

1. Open the extra notebook with the button above and choose a free T4 GPU runtime.
2. Run the cells from top to bottom. The first cell installs Transformers, Accelerate, bitsandbytes, and vLLM. No paid key is needed.
3. The notebook samples the same 40 prompt IDs with seed 7. The vLLM run uses Qwen/Qwen2.5-1.5B-Instruct, greedy decoding, and 48 tokens. It is labeled `control-cross-engine-vllm` with engine `vllm`. The prompt file preserves the IDs from the seeded sample.
4. The notebook then records a 20 prompt 8 bit Transformers run for Qwen/Qwen2.5-1.5B-Instruct. It uses the first 20 prompts from the same seeded set so the run is shorter.
5. It records fp16, 4bit, fp16 repeat, and fp16 batch size 8 Transformers runs for TinyLlama/TinyLlama-1.1B-Chat-v1.0. This is an open model and does not need a gated login.
6. The output is validated, summarized, and downloaded. Review the GPU, engine, model, setup labels, timestamps, and row counts.
7. If the run completed on a real GPU, put the downloaded file in `data/groundtruth/` as `qwen-extra-colab-v2.jsonl`. Do not edit the existing Qwen file, the older extra file, or invent rows.
8. Run `assay validate-data data/groundtruth/qwen-extra-colab-v2.jsonl`.

9. Evaluate both recorded files together. The evaluator groups rows by model. It uses each model's fp16 Transformers rows as its reference. It matches only equal model names and equal prompt IDs. It prints every skipped row and the reason when a prompt ID has no matching reference.

```sh
assay evaluate \
  data/groundtruth/qwen-colab.jsonl \
  data/groundtruth/qwen-extra-colab-v2.jsonl \
  --dataset-label real-colab \
  --dataset-version 2 \
  --noise-mode same-hardware
```

The table includes the model, setup, control type, sample size, detection rate, false positive rate, prompts needed, and status. The vLLM row is reported as a cross engine control. The repeat batch runs are reported as batch size controls. A model without a matching noise control is marked inconclusive. Do not edit recorded rows to make prompt IDs match.

## Teacher forced verification

Open the [teacher forced notebook](https://colab.research.google.com/github/jamesonchain/assay/blob/main/notebooks/verify_teacher_forced.ipynb) in a free T4 runtime. It loads Qwen/Qwen2.5-1.5B-Instruct in fp16. For each recorded output, it feeds the prompt and that output back to the reference model in one forward pass. It reports token agreement, average reference log probability, spread, sample size, and skipped rows.

The result is a measurement of the recorded runs. It does not prove model identity. It depends on the reference model, tokenizer, prompt formatting, and output text. Do not present a result as real until the notebook has run on the recorded files and the JSON file has been reviewed.

## Corrected TinyLlama 4bit recording

The old TinyLlama 4bit rows are excluded because all 40 outputs match TinyLlama fp16. Open the [corrected recording notebook](https://colab.research.google.com/github/jamesonchain/assay/blob/main/notebooks/record_tinyllama_4bit_fix.ipynb) on a free T4. It writes `tinyllama-4bit-colab-v3.jsonl`, uses the 40 prompts selected with seed 7, and passes `--quantization 4bit` to the fixed recorder. The recorder checks for a bitsandbytes 4bit layer before writing rows.

The notebook removes only its new output path before recording. It never removes or edits a file under the repository ground truth directory.
