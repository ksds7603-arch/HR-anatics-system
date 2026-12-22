import hashlib
from pathlib import Path
from uuid import uuid4
from app.core.config import get_settings


class ObjectStorage:
    """Local disk file storage (with optional S3 support if configured)."""

    def __init__(self):
        self.settings = get_settings()
        self.root = self.settings.resolved_storage_dir
        self.root.mkdir(parents=True, exist_ok=True)

    def _s3_client(self):
        import boto3

        return boto3.client(
            "s3",
            endpoint_url=self.settings.s3_endpoint_url or None,
            aws_access_key_id=self.settings.s3_access_key or None,
            aws_secret_access_key=self.settings.s3_secret_key or None,
        )

    def save_bytes(self, company_id: int, folder: str, filename: str, data: bytes) -> tuple[str, str]:
        safe_name = Path(filename).name.replace(" ", "_")
        key = f"company_{company_id}/{folder}/{uuid4().hex}_{safe_name}"
        file_hash = hashlib.sha256(data).hexdigest()
        if self.settings.storage_backend == "s3" and self.settings.s3_bucket:
            self._s3_client().put_object(Bucket=self.settings.s3_bucket, Key=key, Body=data)
            return key, file_hash
        target = (self.root / key).resolve()
        if not str(target).startswith(str(self.root)):
            raise ValueError("Invalid storage key")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return key, file_hash

    def read_bytes(self, key: str) -> bytes:
        if self.settings.storage_backend == "s3" and self.settings.s3_bucket:
            obj = self._s3_client().get_object(Bucket=self.settings.s3_bucket, Key=key)
            return obj["Body"].read()
        target = (self.root / key).resolve()
        if not str(target).startswith(str(self.root)) or not target.exists():
            raise FileNotFoundError(key)
        return target.read_bytes()


storage = ObjectStorage()
