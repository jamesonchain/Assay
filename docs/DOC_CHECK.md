# Documentation check

Date: 2026-12-09

I checked the documented local commands in a fresh clone at `/private/tmp/assay-doc-check.sCHDfj/assay` with a new virtual environment and fresh `node_modules`.

## Results

| Area | Result | Finding or fix |
| --- | --- | --- |
| Python editable install | passed | `pip install -e '.[dev]'` built the editable package. |
| Ruff check and format | passed | No changes were needed in the clean clone. |
| Python tests | failed before fix | `tests/test_groundtruth_script.py` could not import `scripts.generate_groundtruth` because `scripts` had no package marker. Added `scripts/__init__.py`. |
| `assay sample --count 3 --seed 7` | passed | Printed three synthetic prompts. |
| TypeScript install, check, build, and tests | passed | `npm install`, `npm run check`, `npm run build`, and `npm run test` passed. npm printed a Node engine warning for the local Node 25 runtime. Node 22 is the documented runtime. |
| `npx assay-attest ...` | failed before fix | npm looked for a public package named `assay-attest` and returned 404. Devnet docs now use `node attest/dist/src/cli.js` after `npm run build`. |
| `assay run-scheduled --config providers.yaml` | failed without user setup | `providers.yaml` is intentionally local and is not committed. The demo docs now say to create it from `providers.example.yaml` and fill in real endpoint details. This step needs live provider endpoints. |
| `gateway.yaml` | not missing in the instructions | The Devnet guide first copies `gateway.yaml.example`. |
| Solana key, Devnet SOL, and Devnet USDC | not run | These steps need an external key, funds, and network access. They are optional and are marked as such in the Devnet guide. |
| Colab recording notebooks | not run | These steps need a free Colab T4 GPU. They are optional and do not claim data was created by the documentation check. |

The fresh clone contained the recorded `data/groundtruth/qwen-colab.jsonl` file. It was not edited. No command in this check regenerated or changed it.
