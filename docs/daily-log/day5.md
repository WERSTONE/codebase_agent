## D5 · 2026-12-22（周二）· 跨文件解析 + M1

### 今日任务（来自 plan.md）

- [X] 【手敲】跨文件解析：只处理 `from m import f; f()` 与 `import m; m.f()`；其余记入 unresolved。
- [X] 【手敲】统计：`resolved / total` 覆盖率；输出 unresolved 原因分布；统计结果写 `data/index_stats.json`。
- [X] 【验收 · M1】对 `flask` 生成函数表 + 调用三元组 JSONL；脚本能按函数名查调用者与被调用者；记录 precision 与覆盖率。
- [X] 【半手敲】更新 `docs/decisions.md`：解析范围、指标口径、limitations。
- [X] 【辅助】代码审查：检查 `indexing/` 依赖方向。

> 八股（MVCC）与 LeetCode 按用户安排押后集中做，不阻塞今日任务。

### 今日完成

#### 1. 跨文件解析（手敲）

- `src/indexing/name_index.py`：
  - 新增 `is_within_root(file_path, root)`（`Path.resolve()` + `is_relative_to`）与 `module_name_from_path` 越界抛 `ValueError` 的保护；
  - 新增 `indexed_top_packages(index)`：返回索引顶层包集合，用于区分 `unresolved_external` 与 `unresolved_import_missing`。
- `src/indexing/call_graph_builder.py`：
  - 新增 `lookup_import_target(index, target_module, target_symbol, resolution)`：模块/符号查找与 4 类出口（成功 / `unresolved_not_function` / `unresolved_import_missing` / `unresolved_external`，含子模块判断 `f"{target_module}.{target_symbol}" in index.modules`）；
  - 新增 `resolve_cross_file(call, entry, index)`：按 `callee_raw.split(".")` 段数分流
    - 1 段（裸名）：`from m import f [as g]` → `lookup(..., "cross_file_import")`；`binding.target_symbol is None`（`import m` 直接调 `m()`）→ `unresolved_cross_file`；
    - 2 段：模块别名 `m.f()`/`alias.f()` → `lookup(..., parts[1], "cross_file_module_attr")`；符号后再取属性 → `unresolved_attribute`；本地对象 → `unresolved_attribute`；
    - ≥3 段：`import a.b` 后 `a.b.f()` 或模块别名多级 → `unresolved_chain`；符号后的属性链 → `unresolved_attribute`；
  - `resolve_call`（D4 同文件层）原样保留，D4 判 `unresolved_cross_file` 时才进跨文件层（同文件优先不变）；
  - `build_call_edges(root, files, index=None)`：`index` 可选（不传自建）；记录新增 `callee_module`（same_file 填当前模块、cross_file 填目标模块、unresolved 为 `None`）；自环过滤改为「同一模块内 `callee == caller`」才跳过（不误杀跨模块同名调用）。
- 测试（AI 代写，用户 review）：`tests/test_cross_file.py` 11 个 case（from import、别名、模块别名两段、三段 chain、相对导入、外部库、类实例化 not_function、符号缺失、同包模块缺失、同文件优先、跨模块同名保留）+ `tests/test_call_graph.py` 3 处预期同步（补 `callee_module`、`os`→`unresolved_external`、`.other`→`unresolved_import_missing`）。

#### 2. 覆盖率统计（手敲）

- `call_graph_builder.compute_stats(edges)`：`Counter` 统计 `resolution`；输出 `total / resolved / unresolved / coverage / internal_coverage / same_file / cross_file / resolution_counts / unresolved_counts / unresolved_share`；
  - `coverage = resolved / total`；`internal_coverage = resolved / (total - unresolved_external)`（零分母保护返回 `0.0`）；
  - `unresolved_share` 分母为 `total`，`round(..., 4)`。
- 测试：`tests/test_stats.py` 2 个 case（4 类边计数与 2/3=0.6667、空列表/全外部不抛除零）。

#### 3. M1 验收：flask 产物 + 查询（手敲）

- `src/indexing/query.py`：`load_edges` / `find_callers(callee==name)` / `find_callees(caller==name)`；CLI
  `python -m src.indexing.query --edges data/call_edges.jsonl --function X --direction callers|callees`，无结果打印 `no matches`，每条输出 `file:line  caller -> callee_raw => callee (resolution)`；未解析的 callee 打印 `?`。
- `src/indexing/build_index.py`：M1 一键生成入口（`python -m src.indexing.build_index`，放 `src/indexing/` 规避 `scripts/xxx.py` 直接运行 `import src` 报错）：
  - `collect_package_files`（`scan_repo` 83 个 → 过滤出包根 24 个，`skipped_outside_package=59`）；
  - `export_functions`（双重循环导出 7 字段函数表，按 `(file, start_line)` 排序）；
  - `build_index_artifacts`（写 `functions.jsonl` / `call_edges.jsonl` / `index_stats.json` 并返回 payload）；
  - `main`（`--repo` 默认 `repos/flask`、`--root` 默认 `<repo>/src`、`--out-dir` 默认 `data`）。
- 产物：`data/functions.jsonl`（363 行）、`data/call_edges.jsonl`（845 行）、`data/index_stats.json`（含 meta + stats）。
- 查询验证：`--function get_debug_flag --direction callers` → 4 条（`app.py:723`、`cli.py:369/972`、`sansio/app.py:493`，均 `cross_file_import`）；
  `--function Flask.run --direction callees` → 13 条（含跨文件与未解析边，未解析正常保留）。

#### 4. 文档与审查（半手敲 / 辅助）

- `docs/decisions.md` D5 节：索引范围（包根 24 vs 整仓 83）、resolution 分类与判定顺序、`callee_module` 标识口径（D6 Neo4j 用 `module:qualified_name`）、覆盖率双口径（`coverage` / `internal_coverage`）、D5 验证结果与已知限制；
- 依赖方向审查：`src/indexing/*` 只 import `src.indexing.*` 与 `src.storage.mysql`（`run.py`，allowed）；`build_index.py`/`query.py` 无 storage/graph/services 反向依赖；`storage` 不 import 业务模块 ✅。

### 验收记录

- `uv run pytest -q`（`.venv/bin/python -m pytest -q`）：**46 passed**（D4 30 + `test_cross_file` 11 + `test_stats` 2 + `test_query` 3）。
- 生成命令：`.venv/bin/python -m src.indexing.build_index --repo repos/flask --root repos/flask/src --out-dir data`
  ```text
  files=24 skipped_outside_package=59 modules=24 functions=363 classes=53
  edges=845 resolved=141 same_file=125 cross_file=16 coverage=0.1669 internal_coverage=0.1924
  ```
- `data/index_stats.json`：`total=845, resolved=141, unresolved=704`；`coverage=0.1669`，`internal_coverage=0.1924`；
  分布：`unresolved_attribute=408 (48.28%)`、`unresolved_external=112 (13.25%)`、`unresolved_dynamic=70 (8.28%)`、
  `unresolved_chain=55 (6.51%)`、`unresolved_unknown=52 (6.15%)`、`unresolved_not_function=7 (0.83%)`、
  `unresolved_import_missing=0`；`cross_file_import=16`（`cross_file_module_attr=0`）。
- D4→D5 账目：原 248 条 `unresolved_cross_file` 拆为 16 resolved + 112 external + 55 chain + 7 not_function + 58 attribute。
- precision：`same_file` 沿用 D4 抽样 20/20 = **1.00**；`cross_file` 16 条**全量人工核对**（文件:行 → 源码 → 目标函数存在）**16/16 = 1.00**。
- 已知限制：范围仅 `src/flask` 24 文件（包外 59 跳过）；不做类型推导/别名链/星号导入/动态 import；`unresolved_chain` 55 条全为外部库链式调用（`os.path.join` 等），仓内链为 0。

### 今日知识沉淀

- [list.sort() 为什么返回 None？sorted / sort / key 与元组排序](../knowledge/python/03-engineering/06-sort-in-place-vs-sorted-and-key.md)（新）
- 关联已有：[python -m 与 sys.path（为何 build_index 放 src/indexing 而非 scripts/）](../knowledge/python/02-mechanism/01-python-m-flag-and-sys-path.md)
- 关联已有：[模块、包与 import 绑定语义（跨文件解析的 import 形态）](../knowledge/python/02-mechanism/04-module-package-and-import-binding.md)

### 遇到的问题与解决

- `build_call_edges` 的跨文件测试初期红灯：`compute_stats` / `query.py` 未写，collection ImportError；按 Step 2 → 3 → 4 顺序写完后转绿。
- `resolve_cross_file` 2 段分支写到一半（半截三元表达式 + 用了 `binding.target_symbol` + 错误的 `cross_file_import` 标签），补成 `lookup_import_target(index, binding.target_module, parts[1], "cross_file_module_attr")`。
- `lookup_import_target` 第 4 步漏了子模块判断，补 `or f"{target_module}.{target_symbol}" in index.modules`（`from flask import json` 场景）。
- `collect_package_files` 返回 `(res.sort(), skip)` 导致 IDE 报 `tuple[None, int]` 不可分配：`list.sort()` 原地排序返回 `None`，改为先 `res.sort()` 再 `return (res, skip)`。
- 包外文件 `relative_to` 会抛 ValueError：新增 `is_within_root` 先过滤/保护，并显式传 `--root repos/flask/src`（不用自动探测包根，避免 `tests/test_apps` 干扰）。

### 八股主题

- MVCC（隐藏字段、undo log、ReadView）（押后）

### LeetCode 题目

- （押后）

### 今日 commit

- 待提交：`D5: 跨文件调用解析 + 覆盖率统计 + M1 验收`
