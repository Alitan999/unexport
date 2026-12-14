# Add an extractor

An extractor teaches `unexport` to read one app's export. It takes about 50–100 lines and one evening. You do not need to understand the rest of the codebase.

## 1. Scaffold

```bash
git clone https://github.com/Wa6m/unexport && cd unexport
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
unexport new-extractor signal
```

You now have:

```
unexport/extractors/signal.py     # the extractor (to fill in)
tests/test_signal.py              # tests (already wired to the fixture dir)
tests/fixtures/signal/            # drop your scrubbed export here
```

## 2. Get your export and scrub it

Download the export from the app, find the one file (or folder) that holds the data, and **do not commit your real data**. Make a tiny fixture by hand or run:

```bash
unexport anonymize ~/Downloads/signal-export/ -o tests/fixtures/signal/
```

Keep the fixture small: 1–3 records/threads is enough. The fixture must be a real sample of the format (same keys, same nesting), just with fake content.

## 3. Fill in `detect()` and `extract()`

`detect(path)` gets a file or folder and returns `True` when it looks like your app's export. Be specific — check a filename and one key in the JSON, so you don't claim unrelated files.

`extract(path)` yields `Item` objects:

```python
from collections.abc import Iterator
from pathlib import Path

from ..core import register
from ..models import Item
from .base import find_first, iso_from_millis, read_json


@register
class SignalExtractor:
    name = "signal"
    description = "Signal Desktop message export"
    homepage = "https://support.signal.org/"
    how_to_export = "Signal Desktop → Settings → Chats → Export. Point unexport at the folder."

    @classmethod
    def detect(cls, path: Path) -> bool:
        return find_first(path, ["signal-export.json", "*/signal-export.json"]) is not None

    @classmethod
    def extract(cls, path: Path) -> Iterator[Item]:
        source = find_first(path, ["signal-export.json", "*/signal-export.json"])
        data = read_json(source)
        for thread in data.get("conversations", []):
            lines = [f"**{m['sender']}** · {iso_from_millis(m['timestamp'])}\n> {m['body']}" for m in thread["messages"]]
            yield Item(
                source=cls.name,
                kind="conversation",
                title=thread.get("name") or "Signal chat",
                body="\n\n".join(lines),
                created_at=iso_from_millis(thread["messages"][0]["timestamp"]),
                metadata={"message_count": len(lines)},
                item_id=str(thread.get("id")) if thread.get("id") is not None else None,
            )
```

### `Item` fields

| field | what it is |
| --- | --- |
| `source` | always `cls.name` |
| `kind` | `"conversation"`, `"note"`, `"post"`, `"repost"`, `"activity"`, `"saved"`, ... — free-form label |
| `title` | human title; becomes the filename (slugified) and the `# heading` |
| `body` | **Markdown** content — the actual data |
| `created_at` | ISO-8601 string or `None` |
| `metadata` | dict of extra JSON-serializable facts (participants, counts, labels...) |
| `item_id` | optional stable id from the source |

Helpers in `extractors/base.py`: `read_json`, `read_text` (encoding-tolerant), `iso_from_unix`, `iso_from_millis`, `iso_from_micros`, `parse_js_assignment`, `find_first`, `find_all`.

## 4. Test

```bash
pytest                      # everything
pytest tests/test_signal.py # just yours
```

The scaffolded test checks that `detect()` is True on your fixture and that at least one non-empty `Item` comes out. Add assertions for the details you care about (message count, participant list, repaired encoding...).

## 5. Open the PR

- One extractor per PR.
- Don't touch `core.py`, `cli.py` or other extractors — if you need a shared helper, say so in the issue.
- The fixture must be fake data. CI does not check it, reviewers do.
- Fill the PR template: which export, how you got it, what the fixture is.

CI runs `pytest` on Python 3.10–3.13. If it's green and a maintainer can run your extractor on the fixture, it gets merged — usually within a day.

## Rules of thumb

- Prefer attributes that exist on every item of your app; skip empty bodies rather than emitting blank notes.
- If the export is a zip, you don't need to unzip it: `unexport` already extracts archives before calling `detect()`, so your paths are relative to the archive root. Use nested globs (`*/data/foo.json`) when the archive has top-level folders.
- Localized app exports change keys (e.g. French "Auteur"). If you can, accept both/several key names, or handle the variants with one dict.
- Decode mojibake when apps export broken UTF-8 (see `instagram.py`).
- Keep it dependency-free — stdlib only.
