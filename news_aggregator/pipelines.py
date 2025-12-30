from __future__ import annotations

from typing import Any


class NormalizeItemPipeline:
    """Normalize and lightly clean extracted fields.

    Keep this pipeline conservative: it should not guess missing values.
    """

    def process_item(self, item: Any, spider):
        for key in ("title", "url", "summary", "published_at", "category", "source"):
            if key in item and isinstance(item.get(key), str):
                item[key] = " ".join(item[key].split())

        if item.get("summary") in ("", None):
            item["summary"] = None

        if item.get("published_at") in ("", None):
            item["published_at"] = None

        if item.get("category") in ("", None):
            item["category"] = None

        return item
