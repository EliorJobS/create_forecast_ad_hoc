"""S3 staging adapter. Not imported by core forecast modules."""

from __future__ import annotations

from pathlib import Path


class S3StorageAdapter:
    def __init__(self, bucket: str, prefix: str | None = None, client=None):
        if not bucket:
            raise ValueError("s3_bucket is required for the S3 storage backend")
        self.bucket = bucket
        self.prefix = (prefix or "").strip("/")
        if client is None:
            import boto3

            client = boto3.client("s3")
        self.client = client

    def _key(self, *parts: str) -> str:
        joined = "/".join(part.strip("/") for part in parts if part)
        if self.prefix:
            return f"{self.prefix}/{joined}" if joined else self.prefix
        return joined

    def stage_inputs(self, source: Path, dest: Path) -> Path:
        dest = Path(dest)
        dest.mkdir(parents=True, exist_ok=True)
        prefix = str(source).replace("\\", "/").lstrip("/")
        paginator = self.client.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=self.bucket, Prefix=self._key(prefix)):
            for obj in page.get("Contents", []):
                key = obj["Key"]
                relative = key[len(self._key(prefix)) :].lstrip("/")
                if not relative:
                    continue
                target = dest / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                self.client.download_file(self.bucket, key, str(target))
        return dest

    def publish_outputs(self, source: Path, dest: Path) -> Path:
        source = Path(source)
        dest_prefix = str(dest).replace("\\", "/").strip("/")
        for item in source.rglob("*"):
            if item.is_file():
                relative = item.relative_to(source).as_posix()
                key = self._key(dest_prefix, relative)
                self.client.upload_file(str(item), self.bucket, key)
        return dest
