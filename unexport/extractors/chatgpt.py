from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from ..core import register
from ..models import Item
from .base import find_first, iso_from_unix, read_json


def _message_text(message: dict) -> str:
    content = message.get("content") or {}
    if not isinstance(content, dict):
        return ""
    parts = content.get("parts")
    if isinstance(parts, list):
        chunks = []
        for part in parts:
            if isinstance(part, str):
                chunks.append(part)
            elif isinstance(part, dict) and isinstance(part.get("text"), str):
                chunks.append(part["text"])
        text = "\n".join(c for c in chunks if c)
    elif isinstance(content.get("text"), str):
        text = content["text"]
    else:
        text = ""
    if content.get("content_type") == "multimodal_text":
        text += "\n\n*(message contained attachments)*"
    return text.strip()


def _linearize(mapping: dict, current: str) -> list[dict]:
    """Walk the conversation tree from the current node back to the root."""
    chain: list[dict] = []
    seen: set[str] = set()
    while current and current not in seen and current in mapping:
        seen.add(current)
        node = mapping[current]
        message = node.get("message")
        if message:
            chain.append(message)
        current = node.get("parent")
    chain.reverse()
    return chain


@register
class ChatGPTExtractor:
    name = "chatgpt"
    description = "ChatGPT data export (conversations.json)"
    homepage = "https://help.openai.com/en/articles/7260999-how-do-i-export-my-chatgpt-history"
    how_to_export = (
        "ChatGPT → **Settings → Data controls → Export data**. "
        "You receive an email with a zip; the file we need is `conversations.json`."
    )

    @classmethod
    def detect(cls, path: Path) -> bool:
        return find_first(path, ["conversations.json", "*/conversations.json"]) is not None

    @classmethod
    def extract(cls, path: Path) -> Iterator[Item]:
        source = find_first(path, ["conversations.json", "*/conversations.json"])
        data = read_json(source)
        conversations = data if isinstance(data, list) else data.get("conversations", [])
        for conv in conversations:
            mapping = conv.get("mapping") or {}
            if not isinstance(mapping, dict):
                continue
            current = conv.get("current_node")
            if current not in mapping:
                current = next(reversed(mapping), None)
            chain = _linearize(mapping, current) if current else []
            blocks: list[str] = []
            for message in chain:
                author = (message.get("author") or {}).get("role")
                text = _message_text(message)
                if not text or author == "system":
                    continue
                label = {"user": "User", "assistant": "Assistant", "tool": "Tool"}.get(author, author or "Unknown")
                stamp = iso_from_unix(message.get("create_time"))
                header = f"### {label}" + (f" · {stamp}" if stamp else "")
                blocks.append(f"{header}\n\n{text}")
            if not blocks:
                continue
            title = (conv.get("title") or "").strip() or f"Conversation {conv.get('id', '')[:8]}"
            yield Item(
                source=cls.name,
                kind="conversation",
                title=title,
                body="\n\n".join(blocks),
                created_at=iso_from_unix(conv.get("create_time")),
                metadata={
                    "conversation_id": conv.get("id"),
                    "message_count": len(blocks),
                    "model": conv.get("default_model_slug"),
                },
                item_id=conv.get("id"),
            )
