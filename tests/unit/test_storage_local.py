import json
from datetime import datetime, timezone

from app.storage.base import Storage
from app.storage.local import LocalFileStorage


def test_build_key_is_filesystem_safe():
    when = datetime(2026, 6, 23, 18, 5, 30, tzinfo=timezone.utc)
    key = Storage.build_key("New York!", when)
    assert key == "new-york_20260623T180530Z.json"


def test_build_key_handles_empty_city():
    when = datetime(2026, 6, 23, 18, 5, 30, tzinfo=timezone.utc)
    assert Storage.build_key("   ", when) == "unknown_20260623T180530Z.json"


async def test_save_writes_json_file(tmp_path):
    storage = LocalFileStorage(str(tmp_path))
    payload = {"city": "London", "temp": 14.2}

    location = await storage.save("london_test.json", payload)

    assert location.endswith("london_test.json")
    with open(location, encoding="utf-8") as f:
        assert json.load(f) == payload
