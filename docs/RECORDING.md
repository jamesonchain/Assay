# Record ground truth data

The repository does not contain a real ground truth dataset. The fixture data in tests is synthetic. The notebook below creates real rows only when you run it on a real GPU.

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

The extra notebook records a separate file named `qwen-extra-colab.jsonl`. It does not edit `qwen-colab.jsonl`.

[![Open extra recording notebook in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/jamesonchain/assay/blob/main/notebooks/record_groundtruth_extra.ipynb)

1. Open the extra notebook with the button above and choose a free T4 GPU runtime.
2. Run the cells from top to bottom. The first cell installs Transformers, Accelerate, bitsandbytes, and vLLM. No paid key is needed.
3. The notebook samples the same 40 prompt texts with seed 7. The vLLM run uses Qwen/Qwen2.5-1.5B-Instruct, greedy decoding, and 48 tokens. It is labeled `control-cross-engine-vllm` with engine `vllm`.
4. The notebook then records a 20 prompt 8 bit Transformers run for Qwen/Qwen2.5-1.5B-Instruct. It uses the first 20 prompts from the same seeded set so the run is shorter.
5. It records fp16 and 4bit Transformers runs for TinyLlama/TinyLlama-1.1B-Chat-v1.0. This is an open model and does not need a gated login.
6. The output is validated, summarized, and downloaded. Review the GPU, engine, model, setup labels, timestamps, and row counts.
7. If the run completed on a real GPU, put the downloaded file in `data/groundtruth/` as `qwen-extra-colab.jsonl`. Do not edit the existing Qwen file or invent rows.
8. Run `assay validate-data data/groundtruth/qwen-extra-colab.jsonl`. Evaluate the vLLM label as a cross-engine control and the Transformers repeat labels as same-engine controls. The extra 8 bit and TinyLlama rows are separate model or setup records, not proof about the Qwen swap result.
