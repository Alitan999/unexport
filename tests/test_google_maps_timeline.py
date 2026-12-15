from pathlib import Path

from unexport.core import registry
from unexport.extractors.google_maps_timeline import GoogleMapsTimelineExtractor

FIXTURE = Path(__file__).parent / "fixtures" / "google_maps_timeline"


def test_detected():
    assert GoogleMapsTimelineExtractor.detect(FIXTURE)
    assert "google-maps-timeline" in registry()


def test_extracts_items():
    items = list(GoogleMapsTimelineExtractor.extract(FIXTURE))
    assert items, "fixture produced no items"
    first = items[0]
    assert first.source == "google-maps-timeline"
    assert first.title
    assert first.body.strip()
