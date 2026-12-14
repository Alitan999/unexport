from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

from .models import Item


def _frontmatter(item: Item, rel_path: str) -> str:
    meta = {
        "title": item.title,
        "source": item.source,
        "kind": item.kind,
        "created_at": item.created_at,
        "item_id": item.item_id,
        **item.metadata,
    }
    lines = ["---"]
    for key, value in meta.items():
        if value is None:
            continue
        lines.append(f"{key}: {json.dumps(value, ensure_ascii=False)}")
    lines.append(f"path: {json.dumps(rel_path)}")
    lines.append("---")
    return "\n".join(lines)


def write_items(items: Iterable[Item], outdir: Path) -> list[Path]:
    """Write items as <outdir>/<source>/<slug>.md plus a manifest."""
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    taken: dict[str, set[str]] = {}
    manifest: list[dict] = []

    for item in items:
        source_dir = outdir / item.source
        source_dir.mkdir(parents=True, exist_ok=True)
        names = taken.setdefault(item.source, set())
        slug = item.slug(names)
        while slug in names:
            slug = item.slug(names)
        names.add(slug)
        rel = f"{item.source}/{slug}.md"
        path = outdir / rel
        fm = _frontmatter(item, rel)
        body = item.body.rstrip() + "\n"
        path.write_text(f"{fm}\n\n# {item.title}\n\n{body}", encoding="utf-8")
        written.append(path)
        manifest.append(
            {
                "path": rel,
                "source": item.source,
                "kind": item.kind,
                "title": item.title,
                "created_at": item.created_at,
                "item_id": item.item_id,
            }
        )

    manifest_path = outdir / "manifest.jsonl"
    with open(manifest_path, "w", encoding="utf-8") as fh:
        for row in manifest:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    _write_indexes(outdir, manifest)
    return written


def _write_indexes(outdir: Path, manifest: list[dict]) -> None:
    by_source: dict[str, list[dict]] = {}
    for row in manifest:
        by_source.setdefault(row["source"], []).append(row)

    lines = ["# Your unexported data", ""]
    for source in sorted(by_source):
        rows = sorted(by_source[source], key=lambda r: r.get("created_at") or "", reverse=True)
        lines.append(f"## {source} ({len(rows)})")
        lines.append("")
        for row in rows:
            title = row["title"].replace("\n", " ").replace("[", "(").replace("]", ")")
            folder = Path(row["path"]).parent.name
            lines.append(f"- [{title}]({folder}/{Path(row['path']).name})")
        lines.append("")
    (outdir / "README.md").write_text("\n".join(lines), encoding="utf-8")
