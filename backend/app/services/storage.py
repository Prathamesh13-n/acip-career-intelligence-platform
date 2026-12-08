import hashlib
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from flask import current_app
from sqlalchemy.exc import IntegrityError

from ..models import db
from ..models.candidate import StoredFile


class StorageUnavailable(RuntimeError):
    pass


def storage():
    return current_app.extensions["acip_storage"]


class ObjectStore:
    def __init__(self, config, local_path):
        self.local_path = local_path
        self.bucket = config.get("ACIP_BUCKET") or "acip-files"
        endpoint = config.get("ACIP_MINIO_ENDPOINT")
        self.client = None
        if endpoint:
            import urllib3
            from minio import Minio
            self.client = Minio(
                endpoint, access_key=config["ACIP_MINIO_ACCESS_KEY"],
                secret_key=config["ACIP_MINIO_SECRET_KEY"], secure=config["ACIP_MINIO_TLS"],
                http_client=urllib3.PoolManager(timeout=urllib3.Timeout(connect=3, read=8), retries=False),
            )

    def _put(self, key, content, mime):
        if self.client:
            from minio.error import S3Error
            if not self.client.bucket_exists(self.bucket):
                try:
                    self.client.make_bucket(self.bucket)
                except S3Error as error:
                    if error.code not in {"BucketAlreadyOwnedByYou", "BucketAlreadyExists"}:
                        raise
            self.client.put_object(self.bucket, key, BytesIO(content), len(content), content_type=mime)
            return
        directory = self.local_path / Path(key).parent
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        with (self.local_path / key).open("xb") as destination:
            destination.write(content)

    def delete(self, key):
        try:
            if self.client:
                self.client.remove_object(self.bucket, key)
            else:
                (self.local_path / key).unlink(missing_ok=True)
        except Exception as error:
            raise StorageUnavailable("File storage is unavailable. Try again shortly.") from error

    def read(self, key):
        try:
            if not self.client:
                return (self.local_path / key).read_bytes()
            response = self.client.get_object(self.bucket, key)
            try:
                return response.read()
            finally:
                response.close()
                response.release_conn()
        except Exception as error:
            raise StorageUnavailable("This file could not be retrieved. Try again shortly.") from error

    def store(self, user_id, purpose, filename, content, mime):
        digest = hashlib.sha256(content).hexdigest()
        files = StoredFile.query.filter_by(user_id=user_id, purpose=purpose, digest=digest)
        existing = files.first()
        if existing:
            return existing
        key = f"{user_id}/{uuid4()}"
        try:
            self._put(key, content, mime)
        except Exception as error:
            raise StorageUnavailable("File storage is unavailable. Try again shortly.") from error
        record = StoredFile(user_id=user_id, data={
            "object_key": key, "name": filename[:255], "mime": mime,
            "size": len(content), "purpose": purpose, "digest": digest,
        })
        db.session.add(record)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            self.delete(key)
            existing = files.first()
            if existing:
                return existing
            raise
        except Exception:
            db.session.rollback()
            self.delete(key)
            raise
        return record
