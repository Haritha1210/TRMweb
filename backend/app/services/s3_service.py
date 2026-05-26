import os
import uuid
import json
import logging
from pathlib import Path

from app.config import get_settings

settings = get_settings()
logger = logging.getLogger("trms")


class S3Service:
    """AWS S3 file storage service with local fallback for development."""

    def __init__(self):
        self.local_upload_dir = Path("uploads")
        self.local_upload_dir.mkdir(exist_ok=True)
        self._client = None

    @property
    def client(self):
        if self._client is None and settings.aws_access_key_id:
            import boto3
            self._client = boto3.client(
                "s3",
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
                region_name=settings.aws_region,
            )
        return self._client

    def upload_file(self, file_content: bytes, filename: str, content_type: str) -> tuple[str, str]:
        ext = Path(filename).suffix
        key = f"resumes/{uuid.uuid4()}{ext}"

        if self.client:
            self.client.put_object(
                Bucket=settings.aws_s3_bucket,
                Key=key,
                Body=file_content,
                ContentType=content_type,
            )
            return key, f"s3://{settings.aws_s3_bucket}/{key}"

        local_path = self.local_upload_dir / key.replace("/", "_")
        local_path.parent.mkdir(parents=True, exist_ok=True)
        local_path.write_bytes(file_content)
        return key, str(local_path)

    def get_file_url(self, key: str) -> str:
        if self.client:
            return self.client.generate_presigned_url(
                "get_object",
                Params={"Bucket": settings.aws_s3_bucket, "Key": key},
                ExpiresIn=3600,
            )
        return f"/uploads/{key.replace('/', '_')}"

    def download_file(self, key: str) -> bytes | None:
        if self.client:
            response = self.client.get_object(Bucket=settings.aws_s3_bucket, Key=key)
            return response["Body"].read()

        local_path = self.local_upload_dir / key.replace("/", "_")
        if local_path.exists():
            return local_path.read_bytes()
        return None


s3_service = S3Service()
