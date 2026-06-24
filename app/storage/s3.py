from typing import Any

from app.storage.base import Storage


class S3Storage(Storage):
    """S3 swap seam (stub): implement ``save`` with aioboto3, returning the s3:// URL."""

    def __init__(self, bucket: str, region: str) -> None:
        self._bucket = bucket
        self._region = region

    async def save(self, key: str, data: dict[str, Any]) -> str:
        raise NotImplementedError(
            "S3Storage is not implemented yet. Add aioboto3 to upload the object "
            "and return its s3:// URL."
        )
