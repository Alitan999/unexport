from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any


def slugify(value: str, max_len: int = 60) -> str:
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    value = re.sub(r"[^\w\s-]", "", value).strip().lower()
    value = re.sub(r"[-\s_]+", "-", value).strip("-")
    return (value or "untitled")[:max_len].rstrip("-")


@dataclass
class Item:
    """One normalized unit of data: a note, a chat, a post, an activity...

    Every extractor yields Items. The core takes care of writing them out,
    so an extractor never touches the filesystem.
    """

    source: str
    kind: str
    title: str
    body: str
    created_at: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    item_id: str | None = None

    def slug(self, taken: set[str] | None = None) -> str:
        base = slugify(f"{self.title}") if self.title else "untitled"
        if taken is None or base not in taken:
            return base
        n = 2
        while f"{base}-{n}" in taken:
            n += 1
        return f"{base}-{n}"
