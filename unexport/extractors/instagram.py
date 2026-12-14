from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from ..core import register
from ..models import Item
from .base import find_all, iso_from_millis, read_json

_THREAD_GLOBS = [
    "your_instagram_activity/messages/inbox/*/message_*.json",
    "*/your_instagram_activity/messages/inbox/*/message_*.json",
    "messages/inbox/*/message_*.json",
    "*/messages/inbox/*/message_*.json",
]


def _decode(value: str) -> str:
    """Instagram exports are mojibake'd latin-1/utf-8; repair when possible."""
    try:
        return value.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return value


@register
class InstagramExtractor:
    name = "instagram"
    description = "Instagram direct message threads from the 'Download your information' archive"
    homepage = "https://help.instagram.com/181231772500920"
    how_to_export = (
        "Instagram → **Accounts Center → Your information and permissions → Download your information**. "
        "Select **Messages**, format **JSON**, then unzip. Threads live in "
        "`your_instagram_activity/messages/inbox/<name>/message_1.json`."
    )

    @classmethod
    def detect(cls, path: Path) -> bool:
        return bool(find_all(path, _THREAD_GLOBS))

    @classmethod
    def extract(cls, path: Path) -> Iterator[Item]:
        files = find_all(path, _THREAD_GLOBS)
        # multi-part threads: message_1.json, message_2.json... belong together
        threads: dict[str, list[Path]] = {}
        for file in files:
            threads.setdefault(str(file.parent), []).append(file)

        for folder, parts in threads.items():
            blocks: list[str] = []
            participants: list[str] = []
            title = ""
            created: str | None = None
            total = 0
            for part in parts:
                try:
                    data = read_json(part)
                except Exception:
                    continue
                participants = [_decode(p.get("name", "")) for p in data.get("participants") or []]
                title = data.get("title") or title
                for message in data.get("messages") or []:
                    sender = _decode(message.get("sender_name", "Unknown"))
                    text = _decode(message.get("content") or "").strip()
                    stamp = iso_from_millis(message.get("timestamp_ms"))
                    if stamp and (created is None or stamp < created):
                        created = stamp
                    extras = []
                    if message.get("photos"):
                        extras.append(f"{len(message['photos'])} photo(s)")
                    if message.get("videos"):
                        extras.append(f"{len(message['videos'])} video(s)")
                    if message.get("audio_files"):
                        extras.append(f"{len(message['audio_files'])} audio")
                    if message.get("share"):
                        link = (message["share"].get("link") or "").strip()
                        if link:
                            extras.append(f"shared link {link}")
                    if not text and not extras:
                        continue
                    line = text
                    if extras:
                        line = (line + "\n" if line else "") + "*(" + ", ".join(extras) + ")*"
                    quoted = "\n".join(f"> {l}" if l.strip() else ">" for l in line.splitlines())
                    blocks.append(f"**{sender}**" + (f" · {stamp}" if stamp else "") + f"\n{quoted}")
                    total += 1
            if not blocks:
                continue
            name = Path(folder).name
            title = title or "Instagram thread"
            yield Item(
                source="instagram",
                kind="conversation",
                title=title,
                body="\n\n".join(blocks),
                created_at=created,
                metadata={
                    "folder": name,
                    "participants": participants,
                    "message_count": total,
                },
                item_id=name,
            )
