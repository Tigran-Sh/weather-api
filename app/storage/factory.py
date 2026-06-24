from app.core.settings import AppSettings
from app.storage.base import Storage
from app.storage.local import LocalFileStorage
from app.storage.s3 import S3Storage


def build_storage(settings: AppSettings) -> Storage:
    """Select a storage backend based on ``STORAGE_BACKEND``."""
    if settings.storage_backend == "s3":
        return S3Storage(bucket=settings.s3_bucket, region=settings.s3_region)
    return LocalFileStorage(data_dir=settings.data_dir)
