from __future__ import annotations

import json
import shutil
import tempfile
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from .models import Item

_REGISTRY: dict[str, type["Extractor"]] = {}


class Extractor(Protocol):
    name: str
    description: str
    homepage: str
    how_to_export: str

    @classmethod
    def detect(cls, path: Path) -> bool: ...

    @classmethod
    def extract(cls, path: Path) -> Iterator[Item]: ...


def register(cls: type) -> type:
    """Register an Extractor class under its `name`."""
    if not getattr(cls, "name", None):
        raise ValueError(f"{cls.__name__} must define a `name`")
    if cls.name in _REGISTRY:
        raise ValueError(f"duplicate extractor name: {cls.name!r}")
    for attr in ("description", "detect", "extract"):
        if not hasattr(cls, attr):
            raise TypeError(f"{cls.__name__} is missing `{attr}`")
    _REGISTRY[cls.name] = cls
    return cls


def registry() -> dict[str, type]:
    _load_builtin()
    return dict(sorted(_REGISTRY.items()))


def _load_builtin() -> None:
    if getattr(_load_builtin, "done", False):
        return
    from . import extractors  # noqa: F401  (imports register every builtin)

    _load_builtin.done = True


@dataclass
class Detection:
    extractor: type
    root: Path


def _candidate_paths(root: Path) -> list[Path]:
    """Path itself, plus the first two directory levels (exports nest things)."""
    found = [root]
    if root.is_dir():
        for child in sorted(root.iterdir()):
            found.append(child)
            if child.is_dir():
                for grandchild in sorted(child.iterdir()):
                    if grandchild.is_dir():
                        found.append(grandchild)
    return found


def detect(path: Path) -> list[Detection]:
    """Return every extractor that recognises `path` (or something inside it)."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    _load_builtin()

    matches: list[Detection] = []
    candidates = _candidate_paths(path)
    for name, cls in sorted(_REGISTRY.items()):
        for candidate in candidates:
            try:
                ok = cls.detect(candidate)
            except Exception:
                ok = False
            if ok:
                matches.append(Detection(cls, candidate))
                break
    return matches


def extract(path: Path, extractor: type = None) -> Iterator[Item]:
    """Run one extractor (auto-detected if not given) over a file, dir or zip."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    _load_builtin()

    if path.is_file() and zipfile.is_zipfile(path):
        with tempfile.TemporaryDirectory(prefix="unexport-") as tmp:
            with zipfile.ZipFile(path) as zf:
                zf.extractall(tmp)
            tmp_path = Path(tmp)
            if extractor is None:
                matches = detect(tmp_path)
                if not matches:
                    raise LookupError(f"archive {path} does not contain a recognised export")
                root = matches[0].root
                chosen = matches[0].extractor
            else:
                chosen = extractor
                same = [d for d in detect(tmp_path) if d.extractor is extractor]
                root = same[0].root if same else tmp_path
            yield from chosen.extract(root)
        return

    if extractor is None:
        matches = detect(path)
        if not matches:
            raise LookupError(
                f"no extractor recognises {path}. Run `unexport list` to see what is supported."
            )
        extractor = matches[0].extractor
        root = matches[0].root
    else:
        root = path

    yield from extractor.extract(root)


def extract_all(path: Path) -> Iterator[Item]:
    """Run every extractor that detects something in `path`."""
    path = Path(path)
    if is_archive(path):
        root, tmp = unpack(path)
        try:
            for det in detect(root):
                yield from extract(det.root, det.extractor)
        finally:
            cleanup(tmp)
        return
    for det in detect(path):
        yield from extract(det.root, det.extractor)


def is_archive(path: Path) -> bool:
    return path.is_file() and zipfile.is_zipfile(path)


def unpack(path: Path) -> tuple[Path, Path | None]:
    """Unpack a zip to a temp dir. Returns (usable_root, temp_dir_to_cleanup)."""
    path = Path(path)
    if not is_archive(path):
        return path, None
    tmp = Path(tempfile.mkdtemp(prefix="unexport-"))
    with zipfile.ZipFile(path) as zf:
        zf.extractall(tmp)
    return tmp, tmp


def cleanup(temp: Path | None) -> None:
    if temp is not None and temp.exists():
        shutil.rmtree(temp, ignore_errors=True)


def to_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True)
