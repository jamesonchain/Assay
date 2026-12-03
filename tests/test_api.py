from fastapi.testclient import TestClient

from assay.api import app, store


def test_health_and_latest() -> None:
    client = TestClient(app)
    assert client.get("/v1/health").json()["status"] == "ok"
    assert client.get("/v1/audits/latest").status_code == 200


def test_audit_response_has_method_fields() -> None:
    store.save(
        "api-provider",
        "model",
        {
            "verdict": "inconclusive",
            "confidence": 0.4,
            "confidence_interval": [-1.0, 1.0],
            "sample_size": 4,
            "noise_level": 2.0,
            "methodology_version": "1",
        },
        ["raw"],
    )
    response = TestClient(app).get("/v1/providers/api-provider/audits").json()[0]
    assert response["verdict"] == "inconclusive"
    assert response["confidence_interval"] == [-1.0, 1.0]
    assert response["sample_size"] == 4
    assert response["noise_level"] == 2.0
    assert response["methodology_version"] == "1"
