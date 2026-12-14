"""Sprint budget arithmetic. Pure functions, so the rules are easy to test and to read."""

from __future__ import annotations

import math


def clean_stop_threshold(budget: int, share: float, reserve: int) -> int:
    """Ingested tokens at which the agent is asked to commit and write a handoff note.

    The share of the budget, moved earlier when needed so a fixed reserve is left for the handoff,
    and never earlier than half the budget.
    """
    return max(math.ceil(budget * 0.5), min(math.ceil(budget * share), budget - reserve))


def ingested(usage: dict) -> tuple[int, int] | None:
    """Split one assistant call's usage into (input + cacheWrite, output).

    Cache reads are not counted: they were paid for when written. Output is returned separately
    because the next call's input already carries it; only the last call's output is added at the end.
    Returns None when the usage is missing or malformed.
    """
    values = {}
    for field in ("input", "cacheWrite", "output"):
        value = usage.get(field, 0)
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            return None
        values[field] = value
    return values["input"] + values["cacheWrite"], values["output"]
