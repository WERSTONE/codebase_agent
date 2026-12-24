"""递归扫描仓库中的 Python 文件并计算 SHA-256 内容指纹。"""

import hashlib
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterator


SKIP_DIRS: frozenset[str] = frozenset({".git", ".venv", "venv", "__pycache__", "node_modules"})
CHUNK_SIZE = 65536


@dataclass
class ScannedFile:
    """一次扫描得到的文件快照信息（路径为相对仓库根的 POSIX 路径）。"""

    path: str
    size_bytes: int
    mtime: datetime
    sha256: str


def file_sha256(path: Path, chunk_size: int = CHUNK_SIZE) -> str:
    """分块读取文件并返回 SHA-256 十六进制摘要。

    Args:
        path: 要计算指纹的文件路径。
        chunk_size: 每次读取的字节数，避免大文件一次性读入内存。

    Returns:
        64 位十六进制 SHA-256 字符串。
    """
    hash_object = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if chunk:
                hash_object.update(chunk)
            else:
                break
    return hash_object.hexdigest()


def iter_py_files(repo_path: Path) -> Iterator[Path]:
    """递归产出 `repo_path` 下所有 `.py` 文件路径，跳过 `SKIP_DIRS`。"""
    for p in repo_path.iterdir():
        if p.is_dir():
            if p.name in SKIP_DIRS:
                continue
            yield from iter_py_files(p)
        elif p.is_file() and p.suffix == ".py":
            yield p


def scan_repo(repo_path: Path) -> list[ScannedFile]:
    """扫描仓库并返回按相对路径排序的 `ScannedFile` 列表。

    读取失败直接抛 `OSError`，不静默跳过，避免把“读取失败”误判成文件已删除。
    """
    out = []
    for file in iter_py_files(repo_path):
        st = file.stat()
        digest = file_sha256(file)
        out.append(
            ScannedFile(
                path=file.relative_to(repo_path).as_posix(),
                size_bytes=st.st_size,
                mtime=datetime.fromtimestamp(st.st_mtime),
                sha256=digest,
            )
        )
    out.sort(key=lambda f: f.path)
    return out
