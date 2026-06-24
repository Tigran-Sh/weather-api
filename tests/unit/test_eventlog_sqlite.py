from datetime import datetime, timezone

from app.eventlog.base import WeatherEvent
from app.eventlog.sqlite import SQLiteEventLog


async def test_record_and_list(tmp_path):
    log = SQLiteEventLog(str(tmp_path / "events.db"))
    await log.init()

    event = WeatherEvent(
        city="London",
        timestamp=datetime(2026, 6, 23, 18, 0, tzinfo=timezone.utc),
        location="data/london_x.json",
        source="api",
    )
    await log.record(event)

    rows = await log.list()
    assert len(rows) == 1
    assert rows[0].city == "London"
    assert rows[0].location == "data/london_x.json"
    assert rows[0].source == "api"


async def test_list_orders_newest_first(tmp_path):
    log = SQLiteEventLog(str(tmp_path / "events.db"))
    await log.init()
    now = datetime(2026, 6, 23, 18, 0, tzinfo=timezone.utc)

    for city in ("A", "B", "C"):
        await log.record(WeatherEvent(city=city, timestamp=now, location="x", source="api"))

    rows = await log.list(limit=2)
    assert [r.city for r in rows] == ["C", "B"]
