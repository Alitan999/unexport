from pathlib import Path

from unexport.anonymize import anonymize_text
from unexport.core import detect, extract_all, registry
from unexport.models import Item, slugify
from unexport.writers import write_items

FIXTURES = Path(__file__).parent / "fixtures"


def test_slugify():
    assert slugify("Trip to Lisbon!") == "trip-to-lisbon"
    assert slugify("   ") == "untitled"
    assert slugify("Été 2024 — notes") == "ete-2024-notes"


def test_registry_has_builtins():
    reg = registry()
    for name in ("whatsapp", "chatgpt", "telegram", "google-keep", "instagram", "twitter"):
        assert name in reg
        assert reg[name].description
        assert callable(reg[name].detect)
        assert callable(reg[name].extract)


def test_detect_each_fixture():
    expected = {
        "whatsapp": FIXTURES / "whatsapp",
        "chatgpt": FIXTURES / "chatgpt",
        "telegram": FIXTURES / "telegram",
        "google-keep": FIXTURES / "google_keep",
        "instagram": FIXTURES / "instagram",
        "twitter": FIXTURES / "twitter",
    }
    for name, fixture in expected.items():
        names = [d.extractor.name for d in detect(fixture)]
        assert name in names, f"{name} not detected in {fixture}: {names}"


def test_detect_unknown_returns_empty(tmp_path):
    (tmp_path / "random.txt").write_text("nothing to see here", encoding="utf-8")
    assert detect(tmp_path) == []


def test_extract_all_items():
    for fixture in FIXTURES.iterdir():
        items = list(extract_all(fixture))
        assert items, f"no items from {fixture.name}"
        for item in items:
            assert item.source and item.kind and item.title and item.body.strip()


def test_write_items(tmp_path):
    items = [
        Item(source="demo", kind="note", title="Same title", body="one"),
        Item(source="demo", kind="note", title="Same title", body="two"),
        Item(source="other", kind="note", title="Other", body="three", created_at="2024-01-01T00:00:00+00:00"),
    ]
    written = write_items(items, tmp_path)
    assert len(written) == 3
    names = sorted(p.name for p in (tmp_path / "demo").glob("*.md"))
    assert names == ["same-title-2.md", "same-title.md"]
    text = (tmp_path / "demo" / "same-title.md").read_text(encoding="utf-8")
    assert text.startswith("---\n")
    assert "title: \"Same title\"" in text
    assert "# Same title" in text
    assert (tmp_path / "manifest.jsonl").read_text(encoding="utf-8").count("\n") == 3
    assert (tmp_path / "README.md").exists()


def test_anonymize_text():
    raw = "mail me at alice@example.com or +33 6 12 34 56 78, ip 192.168.1.10, @alice"
    out = anonymize_text(raw)
    assert "alice@example.com" not in out
    assert "192.168.1.10" not in out
    assert "<email>" in out and "<ip>" in out and "<phone>" in out
