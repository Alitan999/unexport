"""Built-in extractors. Importing this package registers every extractor."""

from __future__ import annotations

import importlib
import pkgutil
from pathlib import Path

for mod in sorted(p.name for p in pkgutil.iter_modules([str(Path(__file__).parent)]) if p.name != "base"):  # noqa: E501
    importlib.import_module(f"{__name__}.{mod}")
