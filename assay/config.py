from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from .models import ProviderConfig


class ConfigError(ValueError):
    """A provider configuration is missing or invalid."""


def load_provider_configs(path: Path) -> dict[str, ProviderConfig]:
    if not path.exists():
        raise ConfigError(f"providers config not found: {path}")
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ConfigError(f"invalid YAML in {path}: {exc}") from exc
    if not isinstance(raw, dict) or not raw:
        raise ConfigError("providers config must be a non-empty mapping")
    configs: dict[str, ProviderConfig] = {}
    for name, value in raw.items():
        if not isinstance(name, str) or not isinstance(value, dict):
            raise ConfigError("each provider must be a named mapping")
        data: dict[str, Any] = {**value, "name": value.get("name", name)}
        try:
            config = ProviderConfig.model_validate(data)
        except ValidationError as exc:
            raise ConfigError(f"invalid provider '{name}': {exc}") from exc
        if config.name != name:
            raise ConfigError(f"provider key '{name}' does not match name '{config.name}'")
        configs[name] = config
    if "reference" not in configs:
        raise ConfigError("providers config must contain a 'reference' provider")
    return configs


def get_provider(configs: dict[str, ProviderConfig], name: str) -> ProviderConfig:
    try:
        return configs[name]
    except KeyError as exc:
        choices = ", ".join(sorted(configs))
        raise ConfigError(f"unknown provider '{name}'. Available providers: {choices}") from exc
