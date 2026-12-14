from pathlib import Path

from unexport.core import detect, extract, extract_all
from unexport.extractors.chatgpt import ChatGPTExtractor
from unexport.extractors.google_keep import GoogleKeepExtractor
from unexport.extractors.instagram import InstagramExtractor
from unexport.extractors.telegram import TelegramExtractor
from unexport.extractors.twitter import TwitterExtractor
from unexport.extractors.whatsapp import WhatsAppExtractor, parse_chat

FIXTURES = Path(__file__).parent / "fixtures"


def test_whatsapp():
    items = list(WhatsAppExtractor.extract(FIXTURES / "whatsapp"))
    assert len(items) == 1
    item = items[0]
    assert item.title == "Alice"
    assert "Alice" in item.metadata["participants"]
    assert item.metadata["message_count"] == 4
    assert "> Hey! Did you get the files?" in item.body


def test_whatsapp_multiline_and_android():
    text = "12/03/2024, 14:22 - Bob: line one\ncontinuation\n12/03/2024, 14:23 - You: ok\n"
    messages = parse_chat(text)
    assert messages[0]["text"] == "line one\ncontinuation"
    assert messages[0]["sender"] == "Bob"
    assert len(messages) == 2


def test_chatgpt():
    items = list(ChatGPTExtractor.extract(FIXTURES / "chatgpt"))
    assert len(items) == 1
    assert items[0].title == "Trip to Lisbon"
    assert "### User" in items[0].body
    assert "### Assistant" in items[0].body
    assert "Alfama" in items[0].body
    assert items[0].metadata["message_count"] == 3


def test_telegram():
    items = list(TelegramExtractor.extract(FIXTURES / "telegram"))
    assert len(items) == 1
    assert items[0].title == "Dev Group"
    assert "**Bob**" in items[0].body
    assert "Looks good" in items[0].body
    assert items[0].metadata["message_count"] == 2


def test_google_keep():
    items = list(GoogleKeepExtractor.extract(FIXTURES / "google_keep"))
    assert len(items) == 1
    item = items[0]
    assert item.title == "Groceries"
    assert "- [ ] bread" in item.body
    assert "- [x] eggs" in item.body
    assert item.metadata["labels"] == ["home"]


def test_instagram():
    items = list(InstagramExtractor.extract(FIXTURES / "instagram"))
    assert len(items) == 1
    item = items[0]
    assert item.title == "Alice"
    assert "Salut !" in item.body
    assert "1 photo(s)" in item.body
    assert "Regarde ça" in item.body  # mojibake repaired
    assert item.metadata["message_count"] == 3


def test_twitter():
    items = list(TwitterExtractor.extract(FIXTURES / "twitter"))
    assert len(items) == 1
    item = items[0]
    assert item.title == "Hello world, my first post"
    assert item.kind == "post"
    assert item.created_at == "2024-03-12T14:22:01+00:00"
    assert item.metadata["favorite_count"] == 12


def test_zip_roundtrip(tmp_path):
    import shutil
    import zipfile

    src = FIXTURES / "chatgpt"
    archive = tmp_path / "export.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.write(src / "conversations.json", "conversations.json")
    items = list(extract(archive))
    assert len(items) == 1
    assert items[0].title == "Trip to Lisbon"
    assert list(extract_all(archive))
    shutil.rmtree(tmp_path, ignore_errors=True)
