from __future__ import annotations

from fastapi import FastAPI

from .store import AuditStore

app = FastAPI(title="Assay API", version="0.1.0")
store = AuditStore(":memory:")


@app.get("/v1/health")
def health() -> dict[str, str]:
    return {"status": "ok", "methodology_version": "1"}


@app.get("/v1/audits/latest")
def latest_audits() -> list[dict[str, object]]:
    return store.latest()


@app.get("/v1/providers")
def providers() -> list[dict[str, object]]:
    return []


@app.get("/v1/providers/{provider_id}/audits")
def provider_audits(provider_id: str) -> list[dict[str, object]]:
    return [row for row in store.latest() if row["provider"] == provider_id]
