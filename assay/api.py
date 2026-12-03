from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI

from .scoreboard import read_scoreboard
from .store import AuditStore

app = FastAPI(title="Assay API", version="0.1.0")
store = AuditStore(os.getenv("ASSAY_DATABASE", ":memory:"))
scoreboard_path = Path(os.getenv("ASSAY_SCOREBOARD", "scoreboard.json"))


def _public_audit(row: dict[str, Any]) -> dict[str, Any]:
    payload = row.get("payload")
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except json.JSONDecodeError:
            payload = {}
    if not isinstance(payload, dict):
        payload = {}
    return {
        "id": row.get("id"),
        "provider": row.get("provider"),
        "model": row.get("model"),
        "created_at": row.get("created_at"),
        "verdict": payload.get("verdict", row.get("verdict")),
        "confidence": payload.get("confidence", row.get("confidence")),
        "confidence_interval": payload.get("confidence_interval"),
        "sample_size": payload.get("sample_size", row.get("sample_size")),
        "noise_level": payload.get("noise_level"),
        "methodology_version": payload.get("methodology_version", row.get("assay_version")),
        "evidence": payload.get("evidence"),
    }


@app.get("/v1/health")
def health() -> dict[str, str]:
    return {"status": "ok", "methodology_version": "1"}


@app.get("/v1/audits/latest")
def latest_audits() -> list[dict[str, object]]:
    rows = read_scoreboard(scoreboard_path)
    return rows or [_public_audit(row) for row in store.latest()]


@app.get("/v1/providers")
def providers() -> list[dict[str, object]]:
    rows = read_scoreboard(scoreboard_path)
    return rows or [{"provider": row["provider"]} for row in store.latest()]


@app.get("/v1/providers/{provider_id}/audits")
def provider_audits(provider_id: str) -> list[dict[str, object]]:
    rows = read_scoreboard(scoreboard_path)
    if rows:
        return [row for row in rows if row.get("provider") == provider_id]
    return [_public_audit(row) for row in store.for_provider(provider_id)]
