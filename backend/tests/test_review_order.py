from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

from app.evaluation import api


def test_review_timestamp_advances_when_clock_repeats_or_moves_back(monkeypatch):
    stamp = datetime(2026, 12, 30, tzinfo=UTC)
    monkeypatch.setattr(api, "now", lambda: stamp)
    assert api.next_review_time(None) == stamp
    assert api.next_review_time(SimpleNamespace(created_at=stamp)) == stamp + timedelta(
        microseconds=1
    )
    future = stamp + timedelta(seconds=1)
    assert api.next_review_time(SimpleNamespace(created_at=future)) == future + timedelta(
        microseconds=1
    )
