"""Scrub personal data from text files before sharing them as test fixtures."""

from __future__ import annotations

import re

_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
_IPV4 = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
_PHONE = re.compile(r"(?<!\w)(?:\+|00)\d[\d\s().-]{7,}\d(?!\w)")
_CARD = re.compile(r"\b(?:\d[ -]?){13,19}\b")
_LONG_TOKEN = re.compile(r"\b[A-Za-z0-9_\-]{28,}\b")
_MENTION = re.compile(r"(?<![\w.])@[A-Za-z0-9_.]{2,30}\b")


def anonymize_text(text: str) -> str:
    """Replace emails, phone numbers, IPs, card-like and token-like strings."""
    text = _EMAIL.sub("<email>", text)
    text = _IPV4.sub("<ip>", text)
    text = _PHONE.sub("<phone>", text)
    text = _CARD.sub("<number>", text)
    text = _LONG_TOKEN.sub("<token>", text)
    text = _MENTION.sub("@<handle>", text)
    return text


def anonymize_file(src, dst) -> None:
    data = src.read_bytes()
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        dst.write_bytes(data)
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(anonymize_text(text), encoding="utf-8")
