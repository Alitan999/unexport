from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from ..core import register
from ..models import Item
from .base import find_all, iso_from_micros, read_json


def _keep_body(note: dict) -> str:
    parts: list[str] = []
    text = (note.get("textContent") or "").strip()
    if text:
        parts.append(text)
    for entry in note.get("listContent") or []:
        mark = "x" if entry.get("isChecked") else " "
        parts.append(f"- [{mark}] {entry.get('text', '').strip()}")
    for attachment in note.get("attachments") or []:
        parts.append(f"*attachment: {attachment.get('filePath') or attachment.get('mimetype', 'unknown')}*")
    return "\n\n".join(parts)


@register
class GoogleKeepExtractor:
    name = "google-keep"
    description = "Google Keep notes from a Google Takeout archive (Keep/*.json)"
    homepage = "https://support.google.com/keep/answer/10017062"
    how_to_export = (
        "takeout.google.com → deselect all → select **Keep** → export. "
        "Unzip the archive; notes live in `Takeout/Keep/*.json`. Point unexport at the zip or folder."
    )

    @classmethod
    def detect(cls, path: Path) -> bool:
        return bool(find_all(path, ["Keep/*.json", "*/Keep/*.json", "*/*/Keep/*.json"]))

    @classmethod
    def extract(cls, path: Path) -> Iterator[Item]:
        files = find_all(path, ["Keep/*.json", "*/Keep/*.json", "*/*/Keep/*.json"])
        for file in files:
            try:
                note = read_json(file)
            except Exception:
                continue
            if not isinstance(note, dict) or ("textContent" not in note and "listContent" not in note and "title" not in note):
                continue
            body = _keep_body(note)
            title = (note.get("title") or "").strip() or (body.splitlines()[0][:50] if body else "Untitled note")
            yield Item(
                source="google-keep",
                kind="note",
                title=title,
                body=body or "*(empty note)*",
                created_at=iso_from_micros(note.get("createdTimestampMicroseconds")),
                metadata={
                    "labels": [label.get("name") for label in note.get("labels") or []],
                    "archived": bool(note.get("isArchived")),
                    "pinned": bool(note.get("isPinned")),
                    "color": note.get("color"),
                    "attachments": len(note.get("attachments") or []),
                },
                item_id=file.stem,
            )
