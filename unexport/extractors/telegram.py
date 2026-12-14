from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from ..core import register
from ..models import Item
from .base import find_first, iso_from_unix, read_json

_TEXT_TYPES = {"message", "reply", "title", "pinned_message"}


def _flatten_text(value) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        parts = []
        for chunk in value:
            if isinstance(chunk, str):
                parts.append(chunk)
            elif isinstance(chunk, dict):
                parts.append(str(chunk.get("text", "")))
        return "".join(parts)
    if isinstance(value, dict):
        return str(value.get("text", ""))
    return ""


@register
class TelegramExtractor:
    name = "telegram"
    description = "Telegram Desktop chat export (result.json)"
    homepage = "https://telegram.org/blog/export-and-more"
    how_to_export = (
        "Telegram Desktop → **Settings → Advanced → Export Telegram data**. "
        "Pick **Machine-readable JSON** and personal chats or channels. "
        "We read `result.json` (and any `chats/chat_*/result.json` when split)."
    )

    @classmethod
    def detect(cls, path: Path) -> bool:
        return find_first(path, ["result.json", "*/result.json", "*/*/result.json"]) is not None

    @classmethod
    def extract(cls, path: Path) -> Iterator[Item]:
        files = []
        for pattern in ("result.json", "*/result.json", "*/*/result.json"):
            for hit in sorted(path.glob(pattern)):
                if hit not in files:
                    files.append(hit)
        seen_ids: set[str] = set()
        for file in files:
            data = read_json(file)
            if isinstance(data, dict) and "chats" in data:
                chats = data["chats"].get("list", [])
                for chat in chats:
                    item = cls._chat_to_item(chat)
                    if item and (item.item_id or item.title) not in seen_ids:
                        seen_ids.add(item.item_id or item.title)
                        yield item
            elif isinstance(data, dict) and "messages" in data:
                item = cls._chat_to_item(data)
                if item:
                    yield item

    @classmethod
    def _chat_to_item(cls, chat: dict) -> Item | None:
        messages = chat.get("messages") or []
        blocks: list[str] = []
        dates: list[str] = []
        for message in messages:
            if message.get("type") not in _TEXT_TYPES:
                continue
            text = _flatten_text(message.get("text")).strip()
            if not text:
                continue
            stamp = iso_from_unix(message.get("date_unixtime") or message.get("date"))
            if stamp:
                dates.append(stamp)
            sender = message.get("from") or message.get("actor") or "Unknown"
            header = f"**{sender}**" + (f" · {stamp}" if stamp else "")
            quoted = "\n".join(f"> {line}" if line.strip() else ">" for line in text.splitlines())
            blocks.append(f"{header}\n{quoted}")
        if not blocks:
            return None
        title = (chat.get("name") or "").strip() or "Telegram chat"
        chat_id = chat.get("id")
        return Item(
            source="telegram",
            kind="conversation",
            title=title,
            body="\n\n".join(blocks),
            created_at=min(dates) if dates else None,
            metadata={
                "chat_id": str(chat_id) if chat_id is not None else None,
                "chat_type": chat.get("type"),
                "message_count": len(blocks),
            },
            item_id=str(chat_id) if chat_id is not None else None,
        )
