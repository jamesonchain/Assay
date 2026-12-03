from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI

from .scoreboard import read_scoreboard
from .store import AuditStore

app = FastAPI(title="Assay API", version="0.1.0")
store = AuditStore(os.getenv("ASSAY_DATABASE", ":memory:"))
scoreboard_path = Path(os.getenv("ASSAY_SCOREBOARD", "scoreboard.json"))


@app.get("/v1/health")
def health() -> dict[str, str]:
    return {"status": "ok", "methodology_version": "1"}


@app.get("/v1/audits/latest")
def latest_audits() -> list[dict[str, object]]:
    return read_scoreboard(scoreboard_path) or store.latest()


@app.get("/v1/providers")
def providers() -> list[dict[str, object]]:
    return read_scoreboard(scoreboard_path)


@app.get("/v1/providers/{provider_id}/audits")
def provider_audits(provider_id: str) -> list[dict[str, object]]:
    return [
        row
        for row in store.for_provider(provider_id) or read_scoreboard(scoreboard_path)
        if row["provider"] == provider_id
    ]
