import json
from pathlib import Path
from typing import Any

import aiofiles

from app.storage.base import Storage


class LocalFileStorage(Storage):
    """Writes each payload as a JSON file under ``data_dir``."""

    def __init__(self, data_dir: str) -> None:
        self._data_dir = Path(data_dir)
        self._data_dir.mkdir(parents=True, exist_ok=True)

    async def save(self, key: str, data: dict[str, Any]) -> str:
        path = self._data_dir / key
        async with aiofiles.open(path, "w", encoding="utf-8") as f:
            await f.write(json.dumps(data, ensure_ascii=False, indent=2))
        return str(path)
