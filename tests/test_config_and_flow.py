from pathlib import Path

import httpx
import pytest

from assay.audit import execute_audit
from assay.config import ConfigError, load_provider_configs
from assay.mock_server import create_mock_app
from assay.models import Prompt, ProviderConfig
from assay.providers import OpenAICompatibleClient
from assay.scoreboard import read_scoreboard, write_scoreboard
from assay.store import AuditStore


def test_yaml_config_requires_reference(tmp_path: Path) -> None:
    path = tmp_path / "providers.yaml"
    path.write_text("provider:\n  base_url: http://test\n  model: m\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="reference"):
        load_provider_configs(path)


@pytest.mark.asyncio
async def test_audit_flow_covers_exact_noisy_and_different() -> None:
    prompts = [Prompt(id=f"p{i}", category="test", text=f"question {i}") for i in range(8)]
    reference_transport = httpx.ASGITransport(app=create_mock_app("exact"))
    async with httpx.AsyncClient(
        transport=reference_transport, base_url="http://reference"
    ) as ref_http:
        async with OpenAICompatibleClient(
            ProviderConfig(name="reference", base_url="http://reference", model="m"), ref_http
        ) as reference:
            for mode, expected in [
                ("exact", "consistent"),
                ("noisy", None),
                ("different", "different"),
            ]:
                provider_transport = httpx.ASGITransport(app=create_mock_app(mode))
                async with httpx.AsyncClient(
                    transport=provider_transport, base_url="http://provider"
                ) as provider_http:
                    async with OpenAICompatibleClient(
                        ProviderConfig(name=mode, base_url="http://provider", model="m"),
                        provider_http,
                    ) as provider:
                        execution = await execute_audit(
                            reference, provider, prompts, baseline_runs=1
                        )
                assert len(execution.provider_records) == 8
                if expected:
                    assert execution.result.verdict == expected


def test_store_and_scoreboard_round_trip(tmp_path: Path) -> None:
    store = AuditStore(str(tmp_path / "assay.db"))
    result = {
        "verdict": "consistent",
        "confidence": 0.9,
        "sample_size": 8,
        "confidence_interval": [0.0, 0.1],
        "noise_level": 0.0,
        "methodology_version": "1",
    }
    store.save("provider", "m", result, ["raw"])
    assert store.for_provider("provider")[0]["verdict"] == "consistent"
    path = tmp_path / "scoreboard.json"
    write_scoreboard(path, [{"provider": "provider", **result}])
    assert read_scoreboard(path)[0]["provider"] == "provider"
