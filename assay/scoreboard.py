from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


def canonical_audit_payload(row: dict[str, Any]) -> dict[str, Any]:
    """Return the cross-language, hashable public part of a scoreboard row."""
    interval = row.get("confidence_interval") or [0, 0]
    return {
        "audit_timestamp": str(row.get("audit_timestamp") or row.get("created_at") or ""),
        "claimed_model": str(row.get("model", row.get("claimed_model", ""))),
        "confidence_high_bps": round(float(interval[1]) * 100),
        "confidence_low_bps": round(float(interval[0]) * 100),
        "effect_size_bps": round(float(row.get("effect_size", 0)) * 100),
        "methodology_version": str(row.get("methodology_version", "1")),
        "noise_level_bps": round(float(row.get("noise_level", 0)) * 100),
        "provider_id": str(row.get("provider", row.get("provider_id", ""))),
        "sample_size": int(row.get("sample_size", 0)),
        "verdict": str(row.get("verdict", "inconclusive")),
    }


def audit_id_hash(row: dict[str, Any]) -> str:
    payload = canonical_audit_payload(row)
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def write_scoreboard(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    enriched = []
    for row in rows:
        item = dict(row)
        if not item.get("audit_timestamp"):
            item["audit_timestamp"] = item.get("created_at", "")
        item.setdefault("audit_id_hash", audit_id_hash(item))
        enriched.append(item)
    path.write_text(json.dumps(enriched, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def read_scoreboard(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError(f"scoreboard must contain a JSON list: {path}")
    return [row for row in raw if isinstance(row, dict)]
