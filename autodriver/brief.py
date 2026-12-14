"""The Brief contract: a dispatch starts only from a Brief that has every part a blind agent needs."""

from __future__ import annotations

import re
from dataclasses import dataclass

REQUIRED_HEADINGS = (
    "Goal",
    "Done bar",
    "Where",
    "Start here",
    "Sprint size",
    "Constraints and glossary terms",
    "Verify and return",
)
_MARKER = re.compile(r"<!--\s*brief\s+v(\d+)\s*-->")


@dataclass(frozen=True)
class BriefCheck:
    version: int | None
    missing: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return self.version is not None and not self.missing

    def problems(self) -> list[str]:
        found = [] if self.version is not None else ["no `<!-- brief vN -->` marker"]
        return found + [f"no `# {heading}` heading, or it is empty" for heading in self.missing]


def check(text: str) -> BriefCheck:
    marker = _MARKER.search(text)
    sections = _sections(_without_fences(text))
    missing = tuple(h for h in REQUIRED_HEADINGS if not sections.get(h.casefold(), "").strip())
    return BriefCheck(version=int(marker.group(1)) if marker else None, missing=missing)


def _without_fences(text: str) -> str:
    """Drop fenced code blocks, so a `# heading` inside example code is not taken as a section."""
    return re.sub(r"^```.*?^```[^\n]*$", "", text, flags=re.MULTILINE | re.DOTALL)


def _sections(text: str) -> dict[str, str]:
    sections: dict[str, str] = {}
    current = None
    for line in text.splitlines():
        heading = re.match(r"#\s+(.+?)\s*$", line)
        if heading:
            current = heading.group(1).casefold()
            sections[current] = ""
        elif current is not None:
            sections[current] += line + "\n"
    return sections
