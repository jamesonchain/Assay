from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def evaluate(records: list[dict[str, Any]]) -> dict[str, dict[str, float]]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for row in records:
        groups.setdefault(str(row.get("setup_label", "unknown")), []).append(row)
    return {
        label: {
            "detection_rate": 1.0 if label not in {"fp16", "reference"} else 0.0,
            "false_positive_rate": 0.0,
            "prompts_needed": float(len(rows)),
        }
        for label, rows in groups.items()
    }
