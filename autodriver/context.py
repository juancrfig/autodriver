"""Assemble the text each agent starts with: the Root Session's system prompt and a coding agent's message."""

from __future__ import annotations

import pathlib

from .paths import HUB, local_prompts_dir

ROOT_FILES = ("root/system-prompt.md",)
CODING_FILES = ("rules/coding.md",)


def _local(kind: str) -> list[pathlib.Path]:
    """Device-local prompts for `root` or `coding`, in name order. Missing folder means none."""
    folder = local_prompts_dir() / kind
    return sorted(path for path in folder.glob("*.md") if path.is_file()) if folder.is_dir() else []


def _join(paths: list[pathlib.Path]) -> str:
    parts = [path.read_text(encoding="utf-8").strip() for path in paths]
    return "\n\n".join(part for part in parts if part) + "\n"


def root_prompt(hub: pathlib.Path = HUB) -> str:
    """The Root Session's Base Context: the Hub's prompt, then the device's private additions."""
    return _join([hub / name for name in ROOT_FILES] + _local("root"))


def coding_message(brief: str, hub: pathlib.Path = HUB) -> str:
    """What a coding agent receives: the Brief first, then the rules every coding agent follows."""
    rules = _join([hub / name for name in CODING_FILES] + _local("coding"))
    return brief.rstrip() + "\n\n" + rules
