"""Decide whether a failed attempt should move on to the next model in the role's list."""

from __future__ import annotations

import re

_REASONS = (
    (r"\brate_limit_error\b", "rate limit"),
    (r"\bquota_exceeded\b|exceeded your monthly quota|\binsufficient_quota\b", "quota exhausted"),
    (r"\b429\b", "HTTP 429"),
    (r"\b(?:overloaded(?:_error)?|server_overloaded|model_overloaded|529)\b", "overloaded"),
    (r"\b(?:usage.?limit(?:.?reached)?|usage_not_included|resource_exhausted)\b", "usage limit"),
)


def fallback_reason(error: str | None) -> str | None:
    """A provider refusal that another model may not hit; None for every other failure.

    Only capacity refusals fall back. A real failure (bad Brief, broken test) would fail again on another model.
    """
    if not error:
        return None
    lowered = error.lower()
    for pattern, reason in _REASONS:
        if re.search(pattern, lowered):
            return reason
    return None


def rejected_cross_model_resume(error: str | None) -> bool:
    return bool(error and "cannot continue history from a different model" in error.lower())
