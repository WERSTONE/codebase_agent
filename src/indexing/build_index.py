"""M1 全量生成入口：导出函数表、调用边 JSONL 与覆盖率统计。"""

import argparse
import json
from pathlib import Path

from src.indexing.call_graph_builder import build_call_edges, compute_stats, write_jsonl
from src.indexing.name_index import NameIndex, build_name_index, is_within_root
from src.indexing.scanner import scan_repo

def collect_package_files(repo_root: Path, pkg_root: Path) -> tuple[list[str], int]:
    """扫描仓库并筛选出位于包根 `pkg_root` 下的 `.py` 文件。

    Args:
        repo_root: 仓库根目录（如 `repos/flask`）。
        pkg_root: 可导入包根（如 `repos/flask/src`）。

    Returns:
        `(包内文件绝对路径列表, 被过滤的包外文件数)`。
    """
    scanned = scan_repo(repo_root)
    skip = 0
    res = []
    for file in scanned:
        abs_path = (repo_root / file.path).resolve()
        if is_within_root(str(abs_path), str(pkg_root)):
            res.append(str(abs_path))
        else:
            skip += 1
    res.sort()
    return (res, skip)


def export_functions(index: NameIndex) -> list[dict]:
    """把名称索引中的全部函数展开为 JSONL 记录列表。

    Args:
        index: 全部模块的名称索引。

    Returns:
        函数记录列表（已按 file、start_line 排序），每条含 qualified_name /
        module / file / start_line / end_line / parameters / docstring。
    """
    records: list[dict] = []
    for entry in index.modules.values():
        for qname, fn in entry.functions.items():
            records.append(
                {
                    "qualified_name": qname,
                    "module": entry.module_name,
                    "file": fn.file_path,
                    "start_line": fn.start_line,
                    "end_line": fn.end_line,
                    "parameters": fn.parameters,
                    "docstring": fn.docstring,
                }
            )
    records.sort(key=lambda r: (r["file"], r["start_line"]))
    return records


def build_index_artifacts(repo_root: Path, pkg_root: Path, out_dir: Path) -> dict:
    """生成 M1 产物：函数表、调用边 JSONL 与覆盖率统计 JSON。

    Args:
        repo_root: 仓库根目录（如 `repos/flask`）。
        pkg_root: 可导入包根（如 `repos/flask/src`）。
        out_dir: 输出目录（通常为 `data`）。

    Returns:
        写入 `index_stats.json` 的统计字典（含规模与覆盖率字段）。
    """
    files, skipped = collect_package_files(repo_root, pkg_root)
    index = build_name_index(root=str(pkg_root), files=files)
    functions = export_functions(index)
    edges = build_call_edges(root=str(pkg_root), files=files, index=index)
    stats = compute_stats(edges)

    payload = {
        "repo": repo_root.name,
        "root": str(pkg_root),
        "files": len(files),
        "skipped_outside_package": skipped,
        "modules": len(index.modules),
        "functions": len(functions),
        "classes": sum(len(entry.classes) for entry in index.modules.values()),
        **stats,
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    write_jsonl(functions, str(out_dir / "functions.jsonl"))
    write_jsonl(edges, str(out_dir / "call_edges.jsonl"))
    with (out_dir / "index_stats.json").open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write("\n")

    return payload


def main() -> None:
    """解析命令行参数并执行全量索引产物生成。"""
    parser = argparse.ArgumentParser(description="M1 全量生成：函数表 + 调用边 + 覆盖率统计")
    parser.add_argument("--repo", default="repos/flask", help="仓库根目录")
    parser.add_argument("--root", default=None, help="可导入包根，默认 <repo>/src")
    parser.add_argument("--out-dir", default="data", help="输出目录")
    args = parser.parse_args()

    repo_root = Path(args.repo).resolve()
    pkg_root = Path(args.root).resolve() if args.root else repo_root / "src"
    out_dir = Path(args.out_dir).resolve()

    p = build_index_artifacts(repo_root, pkg_root, out_dir)
    print(
        f"files={p['files']} skipped_outside_package={p['skipped_outside_package']} "
        f"modules={p['modules']} functions={p['functions']} classes={p['classes']}"
    )
    print(
        f"edges={p['total']} resolved={p['resolved']} same_file={p['same_file']} "
        f"cross_file={p['cross_file']} coverage={p['coverage']} "
        f"internal_coverage={p['internal_coverage']}"
    )


if __name__ == "__main__":
    main()
