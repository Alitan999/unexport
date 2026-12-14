from __future__ import annotations

import re
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

from ..core import register
from ..models import Item
from .base import read_text

_ISO = re.compile(r"^\[?(\d{1,2}/\d{1,2}/\d{2,4}),?\s+(\d{1,2}:\d{2}(?::\d{2})?)\]?\s*(?:-\s*)?(.*)$")
_SENDER = re.compile(r"^([^:]{1,64}?):\s(.*)$")
_DATE_FORMATS = ("%d/%m/%Y", "%d/%m/%y", "%m/%d/%Y", "%m/%d/%y")


def _parse_date(date_part: str, time_part: str) -> str | None:
    for fmt in _DATE_FORMATS:
        try:
            dt = datetime.strptime(f"{date_part} {time_part}", f"{fmt} %H:%M:%S")
            return dt.isoformat()
        except ValueError:
            try:
                dt = datetime.strptime(f"{date_part} {time_part}", f"{fmt} %H:%M")
                return dt.isoformat()
            except ValueError:
                continue
    return None


def parse_chat(text: str) -> list[dict]:
    """Parse a WhatsApp .txt export into [{date, sender, text, system}]."""
    messages: list[dict] = []
    for raw_line in text.splitlines():
        match = _ISO.match(raw_line)
        if match:
            date_part, time_part, rest = match.groups()
            sender_match = _SENDER.match(rest)
            iso = _parse_date(date_part, time_part)
            if sender_match:
                sender, body = sender_match.groups()
                messages.append(
                    {"date": iso, "raw_date": f"{date_part} {time_part}", "sender": sender.strip(), "text": body, "system": False}
                )
            else:
                messages.append({"date": iso, "raw_date": f"{date_part} {time_part}", "sender": None, "text": rest, "system": True})
        elif messages:
            messages[-1]["text"] += "\n" + raw_line
    return messages


def _emoji_clean(text: str) -> str:
    return re.sub(r"[\u200e\u200f\u202a-\u202e]", "", text)


@register
class WhatsAppExtractor:
    name = "whatsapp"
    description = "WhatsApp chat exports (.txt, one file per conversation)"
    homepage = "https://faq.whatsapp.com/1180414079177245"
    how_to_export = (
        "Open the chat → ⋮ / contact name → **Export chat** → **Without media**. "
        "You get a `.txt` file (one per chat). Drop it in a folder and run `unexport convert <folder>`."
    )

    @classmethod
    def detect(cls, path: Path) -> bool:
        if not path.is_file() or path.suffix.lower() != ".txt":
            return False
        try:
            head = read_text(path)[:20000]
        except OSError:
            return False
        lines = head.splitlines()[:60]
        hits = sum(1 for line in lines if _ISO.match(line))
        return hits >= 2 and (" - " in head or "] " in head or "\u200e" in head)

    @classmethod
    def extract(cls, path: Path) -> Iterator[Item]:
        files = [path] if path.is_file() else sorted(path.glob("*.txt"))
        for file in files:
            if not cls.detect(file):
                continue
            messages = parse_chat(_emoji_clean(read_text(file)))
            if not messages:
                continue
            title = file.stem
            title = re.sub(r"^(?:WhatsApp\s+)?Chat(?:\s+with)?\s*[-–]?\s*", "", title, flags=re.I) or file.stem
            participants = sorted({m["sender"] for m in messages if m["sender"]})
            blocks: list[str] = []
            for m in messages:
                stamp = m["raw_date"]
                if m["system"]:
                    blocks.append(f"*{stamp} — {m['text'].strip()}*")
                else:
                    quoted = "\n".join(f"> {line}" if line.strip() else ">" for line in m["text"].splitlines())
                    blocks.append(f"**{m['sender']}** · {stamp}\n{quoted}")
            yield Item(
                source=cls.name,
                kind="conversation",
                title=title,
                body="\n\n".join(blocks),
                created_at=messages[0]["date"],
                metadata={
                    "file": file.name,
                    "participants": participants,
                    "message_count": len(messages),
                },
                item_id=file.name,
            )
