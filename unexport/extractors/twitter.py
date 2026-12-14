from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path

from ..core import register
from ..models import Item
from .base import find_all, parse_js_assignment, read_text

_TWEET_GLOBS = ["data/tweets.js", "*/data/tweets.js", "tweets.js", "*/tweets.js", "data/tweets-part1.js", "*/data/tweets-part1.js"]


def _twitter_time(value: str | None) -> str | None:
    if not value:
        return None
    try:
        dt = datetime.strptime(value, "%a %b %d %H:%M:%S %z %Y")
        return dt.astimezone(timezone.utc).isoformat()
    except ValueError:
        return None


@register
class TwitterExtractor:
    name = "twitter"
    description = "Your posts from an X/Twitter archive (data/tweets.js)"
    homepage = "https://help.x.com/en/managing-your-account/how-to-download-your-x-archive"
    how_to_export = (
        "X → **Settings → Your account → Download an archive of your data**. "
        "Unzip it; posts are in `data/tweets.js` (a `window.YTD.tweets.part0 = [...]` file)."
    )

    @classmethod
    def detect(cls, path: Path) -> bool:
        return bool(find_all(path, _TWEET_GLOBS))

    @classmethod
    def extract(cls, path: Path) -> Iterator[Item]:
        for file in find_all(path, _TWEET_GLOBS):
            try:
                payload = parse_js_assignment(read_text(file))
            except json.JSONDecodeError:
                continue
            for entry in payload:
                tweet = entry.get("tweet", entry)
                text = (tweet.get("full_text") or tweet.get("text") or "").strip()
                if not text:
                    continue
                tweet_id = str(tweet.get("id_str") or tweet.get("id") or "")
                created = _twitter_time(tweet.get("created_at"))
                body = text
                if tweet.get("in_reply_to_screen_name"):
                    body += f"\n\n*replying to @{tweet['in_reply_to_screen_name']}*"
                if tweet.get("retweeted_status_result") or text.startswith("RT @"):
                    kind = "repost"
                else:
                    kind = "post"
                yield Item(
                    source="twitter",
                    kind=kind,
                    title=text.splitlines()[0][:80] if text.splitlines() else tweet_id,
                    body=body,
                    created_at=created,
                    metadata={
                        "tweet_id": tweet_id,
                        "favorite_count": int(tweet.get("favorite_count") or 0),
                        "retweet_count": int(tweet.get("retweet_count") or 0),
                        "lang": tweet.get("lang"),
                    },
                    item_id=tweet_id or None,
                )
