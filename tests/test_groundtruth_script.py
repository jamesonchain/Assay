import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.generate_groundtruth import (
    _load_kwargs,
    _quantization_from_label,
    _verified_quantization,
)
from scripts.generate_groundtruth_vllm import _load_prompt_entries


class FakeBitsAndBytesConfig:
    def __init__(self, **values: object) -> None:
        self.values = values


def test_load_kwargs_uses_quantization_config_for_4bit() -> None:
    torch = SimpleNamespace(float16="float16")

    result = _load_kwargs(torch, "4bit", FakeBitsAndBytesConfig)

    config = result["quantization_config"]
    assert isinstance(config, FakeBitsAndBytesConfig)
    assert config.values == {
        "load_in_4bit": True,
        "bnb_4bit_compute_dtype": "float16",
        "bnb_4bit_quant_type": "nf4",
    }


def test_label_containing_4bit_selects_quantization() -> None:
    assert _quantization_from_label("tinyllama-4bit") == "4bit"
    result = _load_kwargs(
        SimpleNamespace(float16="float16"), "tinyllama-4bit", FakeBitsAndBytesConfig
    )
    assert result["quantization_config"].values["load_in_4bit"] is True


def test_load_kwargs_uses_dtype_for_fp16_without_quantization() -> None:
    torch = SimpleNamespace(float16="float16")

    result = _load_kwargs(torch, "fp16")

    assert result == {"dtype": "float16"}
    assert "quantization_config" not in result


def test_load_kwargs_uses_quantization_config_for_8bit() -> None:
    result = _load_kwargs(SimpleNamespace(float16="float16"), "8bit", FakeBitsAndBytesConfig)

    config = result["quantization_config"]
    assert isinstance(config, FakeBitsAndBytesConfig)
    assert config.values == {"load_in_8bit": True}


class FakeQuantizedModel:
    name_or_path = "synthetic/model"

    def modules(self) -> object:
        class Linear4bit:
            __module__ = "bitsandbytes.nn"

        yield Linear4bit()


def test_failed_quantization_verification_stops() -> None:
    with pytest.raises(RuntimeError, match="no matching bitsandbytes"):
        _verified_quantization(object(), "4bit")


def test_successful_quantization_verification_is_synthetic() -> None:
    assert _verified_quantization(FakeQuantizedModel(), "4bit") == "4bit"


def test_vllm_prompt_file_preserves_prompt_ids(tmp_path: Path) -> None:
    path = tmp_path / "prompts.jsonl"
    path.write_text(
        json.dumps({"id": "p083", "text": "first"})
        + "\n"
        + json.dumps({"id": "p039", "text": "second"})
        + "\n"
    )

    assert _load_prompt_entries(path) == [("p083", "first"), ("p039", "second")]
