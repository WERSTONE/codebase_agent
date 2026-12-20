import hashlib
from pathlib import Path
from typing import Iterator
from dataclasses import dataclass
from datetime import datetime


SKIP_DIRS: frozenset[str] = frozenset({".git", ".venv", "venv", "__pycache__", "node_modules"})
CHUNK_SIZE = 65536


@dataclass
class ScannedFile:
    path: str
    size_bytes: int
    mtime: datetime
    sha256: str


def file_sha256(path: Path, chunk_size: int = CHUNK_SIZE) -> str:
    """分块读取文件，返回sha256十六进制字符串（64位）"""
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
    """遍历repo_path下所有.py文件路径，跳过SKIP_DIRS"""
    for p in repo_path.iterdir():
        if p.is_dir():
            if p.name in SKIP_DIRS:
                continue
            yield from iter_py_files(p)     
        elif p.is_file() and p.suffix == ".py":
            yield p                         
            

def scan_repo(repo_path: Path) -> list[ScannedFile]:
    """扫描仓库，返回按 Path 排序的 ScannedFile 列表"""
    out = []
    for file in iter_py_files(repo_path):
        st = file.stat()
        digest = file_sha256(file)
        out.append(
            ScannedFile(path=file.relative_to(repo_path).as_posix(),
                        size_bytes=st.st_size,
                        mtime=datetime.fromtimestamp(st.st_mtime),
                        sha256=digest)
        )
    out.sort(key=lambda f: f.path)
    return out

        



    
