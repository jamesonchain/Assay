from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import UTC, datetime
from typing import Any


class AuditStore:
    def __init__(self, path: str = "assay.db") -> None:
        self.connection = sqlite3.connect(path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS audits ("
            "id INTEGER PRIMARY KEY, provider TEXT, model TEXT, created_at TEXT, "
            "sample_size INTEGER, verdict TEXT, confidence REAL, payload TEXT, "
            "response_hashes TEXT, assay_version TEXT)"
        )
        self.connection.commit()

    def save(
        self, provider: str, model: str, result: dict[str, Any], raw_responses: list[str]
    ) -> int:
        hashes = [hashlib.sha256(item.encode()).hexdigest() for item in raw_responses]
        cur = self.connection.execute(
            "INSERT INTO audits(provider, model, created_at, sample_size, verdict, "
            "confidence, payload, response_hashes, assay_version) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                provider,
                model,
                datetime.now(UTC).isoformat(),
                result.get("sample_size", 0),
                result.get("verdict"),
                result.get("confidence", 0.0),
                json.dumps(result),
                json.dumps(hashes),
                "0.1.0",
            ),
        )
        self.connection.commit()
        return int(cur.lastrowid)

    def latest(self, limit: int = 20) -> list[dict[str, Any]]:
        rows = self.connection.execute(
            "SELECT * FROM audits ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(row) for row in rows]

    def for_provider(self, provider: str, limit: int = 20) -> list[dict[str, Any]]:
        rows = self.connection.execute(
            "SELECT * FROM audits WHERE provider = ? ORDER BY id DESC LIMIT ?", (provider, limit)
        ).fetchall()
        return [dict(row) for row in rows]
