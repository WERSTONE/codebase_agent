"""增量索引入口：扫描仓库 -> 指纹 diff -> 更新状态机（解析与下游清理暂为占位）。"""

import argparse
from pathlib import Path

from src.indexing.fingerprint_store import (
    compute_diff,
    delete_record,
    list_records,
    mark_deleted,
    mark_failed,
    upsert_success,
)
from src.indexing.scanner import ScannedFile, scan_repo
from src.storage.mysql import get_connection, init_db


def process_file(file: ScannedFile, simulate_fail: str | None = None) -> None:
    """处理单个新增/变更文件的占位实现。

    Args:
        file: 需要处理的文件快照。
        simulate_fail: 当该值与 `file.path` 相等时抛出异常，用于验证失败状态流转。
    """
    if simulate_fail == file.path:
        raise RuntimeError(f"simulated failure: {file.path}")


def clean_deleted(path: str) -> None:
    """清理已删除文件下游数据的占位函数（后续 D6/D9 接入 Neo4j/Qdrant）。"""
    return None


def main() -> None:
    """命令行入口：解析参数、执行增量 diff 并更新 MySQL 指纹状态。"""
    parser = argparse.ArgumentParser(description="增量索引入口，扫描+指纹diff")
    parser.add_argument("--repo", required=True, help="仓库入口")
    parser.add_argument("--simulate-fail", default=None, help="模拟该相对路径处理失败")
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    conn = get_connection()
    try:
        init_db(conn)
        scanned = scan_repo(repo)
        records = list_records(conn)
        diff = compute_diff(scanned, records)

        for f in diff.added + diff.changed:
            try:
                process_file(f, args.simulate_fail)
            except Exception as e:
                mark_failed(conn, f, str(e))
                print(f"FAILED{f.path}: {e}")
            else:
                upsert_success(conn, f)

        for path in diff.deleted:
            mark_deleted(conn, path)
            try:
                clean_deleted(path)
            except Exception as e:
                print(f"CLEANUP FAILED{path}: {e}")
            else:
                delete_record(conn, path)

        print(
            f"added={len(diff.added)} changed={len(diff.changed)} "
            f"deleted={len(diff.deleted)} unchanged={len(diff.unchanged)}"
        )
    finally:
        conn.close()


if __name__ == "__main__":
    main()
