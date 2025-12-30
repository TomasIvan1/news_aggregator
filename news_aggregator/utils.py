from __future__ import annotations

import json
from typing import Any, Optional


def first_non_empty(*values: Optional[str]) -> Optional[str]:
    for v in values:
        if v is None:
            continue
        v = v.strip()
        if v:
            return v
    return None


def parse_json_ld_blocks(text_blocks: list[str]) -> list[dict[str, Any]]:
    """Parse JSON-LD blocks defensively.

    BBC pages sometimes embed multiple JSON-LD scripts. Some can be arrays.
    """

    parsed: list[dict[str, Any]] = []
    for raw in text_blocks:
        raw = (raw or "").strip()
        if not raw:
            continue

        try:
            data = json.loads(raw)
        except Exception:
            continue

        if isinstance(data, dict):
            parsed.append(data)
        elif isinstance(data, list):
            parsed.extend([x for x in data if isinstance(x, dict)])

    return parsed


def pick_newsarticle_json_ld(blocks: list[dict[str, Any]]) -> Optional[dict[str, Any]]:
    """Return the first JSON-LD block that looks like a NewsArticle."""

    for b in blocks:
        t = b.get("@type")
        if t == "NewsArticle":
            return b
        if isinstance(t, list) and "NewsArticle" in t:
            return b
    return None
