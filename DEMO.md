# Terminal demo

This is a local demo. It needs no GPU, key, funds, or network.

## 1. Install

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -e '.[dev]'
```

Say: “Assay is installed locally.”

## 2. Run the demo

```sh
assay demo
```

The command reads `qwen-colab.jsonl`, `qwen-extra-colab-v2.jsonl`, and
`tinyllama-4bit-colab-v3.jsonl`. It does not use the network.

## 3. Prompt comparison

The first section prints the prompt text for `p010`, followed by the fp16 and 4bit outputs.
It says that the first difference is token 17 and that 4bit differed on 40 of 40 prompts.

Say: “This is one example chosen by a fixed rule. The count covers all 40 prompts.”

## 4. Noise controls

The second section prints the fp16 repeat, batch size 8, and vLLM cross engine controls for
each model. The TinyLlama vLLM control is marked not recorded because that run is not in the
data.

Say: “These controls show the recorded spread. They do not prove a model identity.”

## 5. Evaluation

The third section prints the full table. It includes the sample size for each row. It also
prints the skipped old TinyLlama 4bit rows from `qwen-extra-colab-v2.jsonl`.

Say: “The skipped rows stay visible. The verified TinyLlama 4bit rows from the v3 file are
evaluated separately.”

## 6. Dataset note

The final section names both models, the Tesla T4, the Transformers and vLLM engines, the
prompt counts, dataset label `real-colab`, and dataset version 4.

Say: “Two small models, one T4 GPU. See LIMITS.md.”

For a recording with one second between sections, run:

```sh
scripts/demo.sh
```

The demo reports measured evidence. It does not prove model execution, provider intent, or
that a provider is using the claimed model now.

## Only after the Devnet run works

The gateway, payment, and attestation steps need a disposable funded Devnet key, network
access, and the tools in [docs/DEVNET_GUIDE.md](docs/DEVNET_GUIDE.md). They are optional and
are not part of this offline demo.
