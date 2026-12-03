from __future__ import annotations

import json
import random
from pathlib import Path

from .models import Prompt

DEFAULT_POOL = Path(__file__).parent / "data" / "prompts.jsonl"


def load_prompts(path: Path = DEFAULT_POOL) -> list[Prompt]:
    with path.open(encoding="utf-8") as handle:
        return [Prompt.model_validate_json(line) for line in handle if line.strip()]


def sample_prompts(count: int, seed: int, path: Path = DEFAULT_POOL) -> list[Prompt]:
    prompts = load_prompts(path)
    if count > len(prompts):
        raise ValueError(f"requested {count} prompts, but pool has {len(prompts)}")
    chooser = random.Random(seed)
    return chooser.sample(prompts, count)


def write_prompt_pool(path: Path = DEFAULT_POOL, count: int = 200) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    categories = ["question", "code", "reasoning", "translation", "summary", "creative", "tool"]
    rows = []
    for index in range(count):
        category = categories[index % len(categories)]
        text = (
            f"Synthetic {category} prompt {index + 1}: "
            "explain one useful fact in two short sentences."
        )
        rows.append(
            json.dumps(Prompt(id=f"p{index + 1:03d}", category=category, text=text).model_dump())
        )
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
