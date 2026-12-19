"""S3 / MinIO ephemeral object storage wrapper (SWE-SEC-001)."""

from __future__ import annotations

import asyncio
from typing import Any

import boto3
from botocore.exceptions import ClientError

from app.config import settings

_NOT_FOUND_CODES = frozenset({"NoSuchKey", "404", "NotFound"})


class S3StorageClient:
    """Async-friendly wrapper around boto3 S3 for Scaleway Object Storage / local MinIO."""

    def __init__(
        self,
        *,
        endpoint_url: str = settings.s3_endpoint_url,
        access_key: str = settings.s3_access_key,
        secret_key: str = settings.s3_secret_key,
        region_name: str = settings.s3_region,
        default_bucket: str = settings.s3_ephemeral_bucket,
    ) -> None:
        self.default_bucket = default_bucket
        self._client: Any = boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region_name,
        )

    async def put_object(
        self,
        key: str,
        data: bytes,
        content_type: str = "application/octet-stream",
        bucket: str | None = None,
    ) -> str:
        """Upload bytes to S3 and return the object key."""
        target_bucket = bucket or self.default_bucket
        await asyncio.to_thread(
            self._client.put_object,
            Bucket=target_bucket,
            Key=key,
            Body=data,
            ContentType=content_type,
        )
        return key

    async def get_object(self, key: str, bucket: str | None = None) -> bytes:
        """Download object bytes from S3."""
        target_bucket = bucket or self.default_bucket

        def _get() -> bytes:
            resp = self._client.get_object(Bucket=target_bucket, Key=key)
            return resp["Body"].read()

        return await asyncio.to_thread(_get)

    async def delete_object(self, key: str, bucket: str | None = None) -> None:
        """Delete an S3 object, treating NoSuchKey / 404 as idempotent success."""
        target_bucket = bucket or self.default_bucket
        try:
            await asyncio.to_thread(
                self._client.delete_object,
                Bucket=target_bucket,
                Key=key,
            )
        except ClientError as exc:
            error_info = exc.response.get("Error", {})
            code = str(error_info.get("Code", ""))
            status = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
            if code in _NOT_FOUND_CODES or status == 404:
                return
            raise

    async def ensure_bucket_exists(
        self,
        bucket: str | None = None,
        *,
        apply_24h_lifecycle: bool = False,
    ) -> None:
        """Create bucket if missing and optionally apply 24h GDPR expiration lifecycle rule."""
        target_bucket = bucket or self.default_bucket

        def _ensure() -> None:
            try:
                self._client.create_bucket(Bucket=target_bucket)
            except ClientError as exc:
                code = str(exc.response.get("Error", {}).get("Code", ""))
                if code not in {"BucketAlreadyOwnedByYou", "BucketAlreadyExists"}:
                    raise

            if apply_24h_lifecycle:
                self._client.put_bucket_lifecycle_configuration(
                    Bucket=target_bucket,
                    LifecycleConfiguration={
                        "Rules": [
                            {
                                "ID": "purge-24h",
                                "Status": "Enabled",
                                "Filter": {"Prefix": ""},
                                "Expiration": {"Days": 1},
                            }
                        ]
                    },
                )

        await asyncio.to_thread(_ensure)
