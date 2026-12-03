from fastapi.testclient import TestClient

from assay.api import app


def test_health_and_latest() -> None:
    client = TestClient(app)
    assert client.get("/v1/health").json()["status"] == "ok"
    assert client.get("/v1/audits/latest").status_code == 200
