"""Load settings.json, with an optional device-local override, and check its shape once."""

from __future__ import annotations

import json
import pathlib
from dataclasses import dataclass

from .paths import HUB, state_dir


class SettingsError(ValueError):
    """settings.json or its local override is malformed."""


@dataclass(frozen=True)
class Sprint:
    budget_tokens: int
    clean_stop_share: float
    handoff_reserve_tokens: int


@dataclass(frozen=True)
class Settings:
    models: dict[str, list[str]]
    sprint: Sprint
    omp_dispatch_config: dict
    manual_skills: list[str]

    def models_for(self, role: str | None) -> list[str]:
        """The role's models, primary first; an unknown or missing role uses the default list."""
        return self.models.get(role or "default") or self.models["default"]


def _model_list(name: str, value: object) -> list[str]:
    models = [value] if isinstance(value, str) else value
    if not isinstance(models, list) or not models or not all(isinstance(m, str) and m for m in models):
        raise SettingsError(f"models.{name} must be a model id or a non-empty list of model ids")
    return list(models)


def load(path: pathlib.Path | None = None, local_path: pathlib.Path | None = None) -> Settings:
    path = path or HUB / "settings.json"
    local_path = local_path or state_dir() / "settings.local.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        local = json.loads(local_path.read_text(encoding="utf-8")) if local_path.is_file() else {}
    except (OSError, json.JSONDecodeError) as error:
        raise SettingsError(f"cannot read settings: {error}") from error
    if not isinstance(local, dict):
        raise SettingsError(f"{local_path} must hold a JSON object")

    # A local override replaces single roles, so one machine can try another model without editing the repo.
    raw_models = {**data.get("models", {}), **local.get("models", {})}
    if "default" not in raw_models:
        raise SettingsError("models.default is required")
    models = {name: _model_list(name, value) for name, value in raw_models.items()}

    raw_sprint = {**data.get("sprint", {}), **local.get("sprint", {})}
    try:
        sprint = Sprint(
            budget_tokens=int(raw_sprint["budget_tokens"]),
            clean_stop_share=float(raw_sprint["clean_stop_share"]),
            handoff_reserve_tokens=int(raw_sprint["handoff_reserve_tokens"]),
        )
    except (KeyError, TypeError, ValueError) as error:
        raise SettingsError(f"sprint settings are incomplete or not numbers: {error}") from error
    if sprint.budget_tokens <= 0 or not 0 < sprint.clean_stop_share <= 1 or sprint.handoff_reserve_tokens < 0:
        raise SettingsError("sprint: budget must be positive, share in (0, 1], reserve not negative")

    omp_config = data.get("omp_dispatch_config", {})
    manual = data.get("manual_skills", [])
    if not isinstance(omp_config, dict) or not isinstance(manual, list):
        raise SettingsError("omp_dispatch_config must be an object and manual_skills a list")
    return Settings(models=models, sprint=sprint, omp_dispatch_config=omp_config, manual_skills=manual)
