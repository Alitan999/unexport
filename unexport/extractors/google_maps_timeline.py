from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterator
from pathlib import Path

from ..core import register
from ..models import Item
from .base import find_first, read_json

_PATTERNS = [
    "Timeline.json",
    "location-history.json",
    "*/Timeline.json",
    "*/location-history.json",
    "*/*/Timeline.json",
    "*/*/location-history.json",
    "Maps/Timeline.json",
    "*/Maps/Timeline.json",
]


def _source(path: Path) -> Path | None:
    if path.is_file() and path.name in ("Timeline.json", "location-history.json"):
        return path
    return find_first(path, _PATTERNS)


def _is_timeline(data: object) -> bool:
    if not isinstance(data, dict):
        return False
    if isinstance(data.get("semanticSegments"), list):
        return True
    locations = data.get("locations")
    return (
        isinstance(locations, list)
        and bool(locations)
        and isinstance(locations[0], dict)
        and ("latitudeE7" in locations[0] or "timestamp" in locations[0])
    )


def _time(value: str | None) -> str:
    return (value or "")[11:16] or "??:??"


def _segment_line(segment: dict) -> str | None:
    start, end = segment.get("startTime"), segment.get("endTime")
    candidate = (segment.get("visit") or {}).get("topCandidate") or {}
    if candidate:
        place = candidate.get("placeLocation", {}).get("latLng", "")
        label = candidate.get("semanticType") or "Place"
        where = f" ({place})" if place else ""
        return f"- {_time(start)}-{_time(end)} · **{label}**{where}"
    activity = (segment.get("activity") or {}).get("topCandidate") or {}
    if activity:
        kind = activity.get("type") or "Activity"
        distance = activity.get("distanceMeters")
        extra = f" · {distance} m" if distance else ""
        return f"- {_time(start)}-{_time(end)} · {kind}{extra}"
    if segment.get("timelinePath"):
        return f"- {_time(start)}-{_time(end)} · Timeline path ({len(segment['timelinePath'])} points)"
    return None


@register
class GoogleMapsTimelineExtractor:
    name = "google-maps-timeline"
    description = "Google Maps Timeline from a Google Takeout archive (Timeline.json)"
    homepage = "https://support.google.com/maps/answer/6258979"
    how_to_export = (
        "takeout.google.com → select **Maps (your places, timeline...)** → JSON format. "
        "The file is `Takeout/Maps/Timeline/Timeline.json` (or `location-history.json`). "
        "Point unexport at the zip or folder."
    )

    @classmethod
    def detect(cls, path: Path) -> bool:
        source = _source(path)
        if source is None:
            return False
        try:
            return _is_timeline(read_json(source))
        except Exception:
            return False

    @classmethod
    def extract(cls, path: Path) -> Iterator[Item]:
        source = _source(path)
        if source is None:
            return
        data = read_json(source)
        days: dict[str, list[str]] = defaultdict(list)
        first_seen: dict[str, str] = {}

        for segment in data.get("semanticSegments") or []:
            start = segment.get("startTime") or ""
            line = _segment_line(segment)
            if not start or not line:
                continue
            day = start[:10]
            days[day].append(line)
            first_seen.setdefault(day, start)

        for location in data.get("locations") or []:
            stamp = location.get("timestamp") or ""
            if not stamp:
                continue
            lat, lng = location.get("latitudeE7"), location.get("longitudeE7")
            coords = f"{lat / 1e7:.6f}, {lng / 1e7:.6f}" if lat is not None and lng is not None else ""
            day = stamp[:10]
            days[day].append(f"- {_time(stamp)} · {coords}".rstrip(" ·"))
            first_seen.setdefault(day, stamp)

        for day in sorted(days):
            lines = days[day]
            yield Item(
                source=cls.name,
                kind="activity",
                title=f"Google Maps Timeline — {day}",
                body="\n".join(lines),
                created_at=first_seen.get(day),
                metadata={"date": day, "entries": len(lines)},
                item_id=day,
            )
