from datetime import datetime
from pathlib import Path

import aiosqlite

from app.eventlog.base import EventLog, WeatherEvent

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    city TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    location TEXT NOT NULL,
    source TEXT NOT NULL
)
"""


class SQLiteEventLog(EventLog):
    """Async SQLite-backed event log (local equivalent of DynamoDB)."""

    def __init__(self, db_path: str) -> None:
        self._db_path = db_path
        parent = Path(db_path).parent
        if parent and not parent.exists():
            parent.mkdir(parents=True, exist_ok=True)

    async def init(self) -> None:
        async with aiosqlite.connect(self._db_path) as db:
            await db.execute(_CREATE_TABLE)
            await db.commit()

    async def record(self, event: WeatherEvent) -> None:
        async with aiosqlite.connect(self._db_path) as db:
            await db.execute(
                "INSERT INTO events (city, timestamp, location, source) VALUES (?, ?, ?, ?)",
                (event.city, event.timestamp.isoformat(), event.location, event.source),
            )
            await db.commit()

    async def list(self, limit: int = 50) -> list[WeatherEvent]:
        async with aiosqlite.connect(self._db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT city, timestamp, location, source "
                "FROM events ORDER BY id DESC LIMIT ?",
                (limit,),
            )
            rows = await cursor.fetchall()
        return [
            WeatherEvent(
                city=row["city"],
                timestamp=datetime.fromisoformat(row["timestamp"]),
                location=row["location"],
                source=row["source"],
            )
            for row in rows
        ]
