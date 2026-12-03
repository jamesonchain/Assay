from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def write_scoreboard(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def read_scoreboard(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError(f"scoreboard must contain a JSON list: {path}")
    return [row for row in raw if isinstance(row, dict)]
