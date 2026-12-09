import os
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import mkstemp

from sqlalchemy import URL


def sqlite_url(instance_path):
    backend = Path(__file__).resolve().parents[1]
    directory = Path(os.getenv("ACIP_DATABASE_DIR") or backend.parent / "database")
    directory = directory.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / "acip.sqlite3"
    legacy_paths = (backend / "database" / destination.name, Path(instance_path) / destination.name)
    legacy = next((path for path in legacy_paths if path.is_file()), None)
    if legacy is not None and not destination.exists():
        descriptor, filename = mkstemp(dir=directory, prefix=".acip-migrate-", suffix=".sqlite3")
        os.close(descriptor)
        snapshot = Path(filename)
        try:
            with closing(sqlite3.connect(legacy.resolve().as_uri() + "?mode=ro", uri=True)) as source:
                with closing(sqlite3.connect(snapshot)) as target:
                    source.backup(target)
            try:
                os.link(snapshot, destination)
            except FileExistsError:
                pass
        finally:
            snapshot.unlink(missing_ok=True)
    return URL.create("sqlite", database=str(destination))
