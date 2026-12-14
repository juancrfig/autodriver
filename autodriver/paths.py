"""Where autodriver's own files and its runtime state live."""

from __future__ import annotations

import os
import pathlib

HUB = pathlib.Path(__file__).resolve().parents[1]


def state_dir() -> pathlib.Path:
    """Runtime files (omp sessions, handoff notes, locks). Never inside a repository."""
    configured = os.environ.get("AUTODRIVER_STATE")
    base = pathlib.Path(configured) if configured else pathlib.Path.home() / ".local" / "state" / "autodriver"
    return base.expanduser()


def local_prompts_dir() -> pathlib.Path:
    """Device-local prompts: private context that must never enter this repository."""
    configured = os.environ.get("AUTODRIVER_LOCAL_PROMPTS")
    base = pathlib.Path(configured) if configured else pathlib.Path.home() / ".config" / "autodriver" / "prompts"
    return base.expanduser()
