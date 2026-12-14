"""Helpers shared by extractors.

An extractor is a small class with three things:

    name          short id, lowercase, no spaces (becomes the output folder)
    description   one line, shown in `unexport list`
    how_to_export a short markdown paragraph explaining how to get the export
    detect(path)  -> bool: does this file/dir look like your export?
    extract(path) -> Iterator[Item]: yield normalized items

See docs/ADD_EXTRACTOR.md for a walkthrough with a real example.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def read_json(path: Path) -> Any:
    with open(path, "r", encoding="utf-8-sig") as fh:
        return json.load(fh)


def read_text(path: Path) -> str:
    """Read a text file, trying utf-8 then common legacy encodings."""
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "utf-8", "utf-16"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1", errors="replace")


def iso_from_unix(value: float | int | None) -> str | None:
    """Convert a unix timestamp (seconds) to an ISO-8601 UTC string."""
    if value is None:
        return None
    try:
        return datetime.fromtimestamp(float(value), tz=timezone.utc).isoformat()
    except (OverflowError, OSError, ValueError):
        return None


def iso_from_millis(value: float | int | None) -> str | None:
    if value is None:
        return None
    return iso_from_unix(float(value) / 1000.0)


def iso_from_micros(value: float | int | None) -> str | None:
    if value is None:
        return None
    return iso_from_unix(float(value) / 1_000_000.0)


def parse_js_assignment(text: str) -> Any:
    """Parse the `window.YTD.foo.part0 = [...]` files found in X/Twitter archives."""
    text = text.strip()
    if "=" not in text:
        return json.loads(text)
    payload = text.split("=", 1)[1].strip().rstrip(";").strip()
    return json.loads(payload)


def find_first(root: Path, patterns: list[str]) -> Path | None:
    """Return the first path matching any glob pattern, relative to `root`."""
    for pattern in patterns:
        hits = sorted(root.glob(pattern))
        if hits:
            return hits[0]
    return None


def find_all(root: Path, patterns: list[str]) -> list[Path]:
    seen: list[Path] = []
    for pattern in patterns:
        for hit in sorted(root.glob(pattern)):
            if hit not in seen:
                seen.append(hit)
    return seen
