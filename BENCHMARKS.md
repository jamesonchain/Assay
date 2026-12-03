# Benchmarks

No real ground truth dataset has been committed yet. The optional GPU scripts create labeled rows with provenance. Benchmark numbers must be generated from those recorded rows and must not be invented.

Use `assay evaluate path/to/records.jsonl --dataset-label real-colab --dataset-version 1` after recording data. Use `--noise-mode different-engine` for a control made by another serving engine. A missing control makes the result inconclusive.

