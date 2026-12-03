# Recording data

The repository does not include a real ground truth dataset. These steps create one. Run them only when the output rows and setup details are real.

## Free Colab path

1. Open a free Google Colab notebook with a GPU runtime.
2. Clone this repository.
3. Install the optional dependencies with `pip install -e '.[gpu]'`.
4. Run `python scripts/generate_groundtruth.py --output data/groundtruth/qwen-colab.jsonl --model Qwen/Qwen2.5-1.5B-Instruct --limit 12`.
5. Check the rows with `assay validate-data data/groundtruth/qwen-colab.jsonl`.
6. Review the model name, GPU name, timestamps, and source script before committing the file.

The script uses greedy decoding and 48 new tokens. It records fp16, 8 bit, and 4 bit rows. The output is real only if the command completed on a real GPU.

## vLLM or Ollama path

1. Start a local vLLM or Ollama server with an OpenAI compatible chat endpoint.
2. Prepare one prompt per line in a text file.
3. Run the recorder. For example:

```sh
python scripts/generate_groundtruth_vllm.py \
  --base-url http://127.0.0.1:8000/v1 \
  --model your-local-model \
  --prompt-file prompts.txt \
  --output data/groundtruth/local-server.jsonl \
  --setup-label fp16-vllm \
  --engine-name vllm \
  --gpu-type 'write-the-real-GPU-name'
```

4. Run `assay validate-data data/groundtruth/local-server.jsonl`.
5. Review the output and provenance before committing it.

If the server does not return log probabilities, the field is null. Assay still compares text.

