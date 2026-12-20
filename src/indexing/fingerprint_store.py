from src.indexing.scanner import ScannedFile
from datetime import datetime
from dataclasses import dataclass


@dataclass
class FingerprintRecord:
    path: str
    sha256: str
    size_bytes: int
    mtime: datetime
    status: str
    error_message: str | None = None
    last_indexed_at: datetime | None = None
    id: int | None = None

    @classmethod
    def from_row(cls, r):
        return cls(
            path=r["path"],
            sha256=r["sha256"],
            size_bytes=r["size_bytes"],
            mtime=r["mtime"],
            status=r["status"],
            error_message=r["error_message"],
            last_indexed_at=r["last_indexed_at"],
            id=r["id"],
        )


@dataclass
class DiffResult:
    added: list[ScannedFile]
    changed: list[ScannedFile]
    deleted: list[str]
    unchanged: list[ScannedFile]


def compute_diff(
        scanned: list[ScannedFile],
        records: dict[str, FingerprintRecord]
)  -> DiffResult:
    diff = DiffResult(
        added=[],
        changed=[],
        deleted=[],
        unchanged=[]
    )

    for file in scanned:
        if file.path in records:
            rec = records[file.path]
            if file.sha256 == rec.sha256 and rec.status == "indexed":
                diff.unchanged.append(file)
            elif file.sha256 != rec.sha256:
                diff.changed.append(file)
            elif rec.status == "failed":
                diff.changed.append(file)
            elif rec.status == "deleted":
                diff.changed.append(file)        
        else:
            diff.added.append(file)

    scanned_paths = {f.path for f in scanned}

    for path in records:
        if path not in scanned_paths:
            diff.deleted.append(path)

    return diff


def list_records(conn) -> dict[str, FingerprintRecord]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, path, sha256, size_bytes, mtime, last_indexed_at, status, error_message
            FROM files
            """
        )
        rows = cur.fetchall()
        return {r["path"]: FingerprintRecord.from_row(r) for r in rows}


def upsert_success(conn, file: ScannedFile) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO files (path, sha256, size_bytes, mtime, last_indexed_at, status, error_message)
            VALUES (%s, %s, %s, %s, %s, 'indexed', NULL)
            ON DUPLICATE KEY UPDATE
            sha256 = VALUES(sha256),
            size_bytes = VALUES(size_bytes),
            mtime = VALUES(mtime),
            last_indexed_at = VALUES(last_indexed_at),
            status = 'indexed',
            error_message = NULL
            """,
            (file.path, file.sha256, file.size_bytes, file.mtime, datetime.now())
        )
        conn.commit()

def mark_failed(conn, file: ScannedFile, error_message: str) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE files
            SET sha256 = %s, size_bytes = %s, mtime = %s,
            status = 'failed', error_message = %s
            WHERE path = %s
            """,
            (file.sha256, file.size_bytes, file.mtime, error_message, file.path)
        )
        conn.commit()

def mark_deleted(conn, path: str) -> None:
    with conn.cursor()  as cur:
        cur.execute(
            """
            UPDATE files SET status = 'deleted' WHERE path = %s
            """,
            (path, )
        )
        conn.commit()

def delete_record(conn, path: str) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            DELETE FROM files WHERE path = %s
            """,
            (path, )
        )
        conn.commit()

