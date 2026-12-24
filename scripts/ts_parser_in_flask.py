"""D3 验收脚本：解析 flask 全部 `.py`，固定种子抽 20 个函数核对起止行与签名。"""

from pathlib import Path
import random

from src.indexing.scanner import scan_repo
from src.indexing.ast_parser import parse_file

repo = Path("repos/flask").resolve()
files = scan_repo(repo)
funcs = []
for f in files:
    funcs.extend(parse_file(f.path, (repo / f.path).read_bytes()))
print(f"files={len(files)} functions={len(funcs)}")

sample = sorted(
    random.Random(2002).sample(funcs, 20),
    key=lambda x: (x.file_path, x.start_line),
)
lines_cache = {}
for i, fn in enumerate(sample, 1):
    lines = lines_cache.setdefault(
        fn.file_path, (repo / fn.file_path).read_text().splitlines()
    )
    print(
        f"{i:02d}. {fn.file_path}:{fn.start_line}-{fn.end_line} | "
        f"{fn.qualified_name} | params={fn.parameters}"
    )
    print(f"    start: {lines[fn.start_line - 1].strip()}")
    print(f"    end:   {lines[fn.end_line - 1].strip()}")
