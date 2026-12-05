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
