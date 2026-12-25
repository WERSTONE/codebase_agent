## D4 · 2026-12-21（周一）· 调用点提取 + 名称索引 + 同文件调用

### 今日任务（来自 plan.md）

- [X] 【手敲】提取 call 节点：取被调表达式表面文本（`foo` / `self.bar` / `mod.fn`），产出 `(caller, callee_raw, file, line)`；过滤内置函数与自调用。
- [X] 【手敲】`src/indexing/name_index.py`：`module → defs` 索引；登记函数/类；解析 `import x as y` 与 `from a import b as c` 别名。
- [X] 【手敲】`src/indexing/call_graph_builder.py`：先解析同文件调用，输出统一三元组 JSONL 到 `data/`（gitignore）。
- [X] 【手敲】精度标注：抽 20 条人工标注，算 precision，把误判原因写入 `docs/decisions.md`。
- [X] 【验收】同文件调用 precision 有数字；能说明过滤规则与漏检原因。
- [X] 收尾：commit + 日志。

> 八股（事务隔离级别、脏读/不可重复读/幻读）与 LeetCode 按用户安排押后集中做，不阻塞今日任务。

### 今日完成

- 任务 4/5（精度标注与验收）已完成：
  - `random.Random(2026).sample(same_file_edges, 20)` 抽样 20 条，逐条对照源码人工标注；
  - 结果 `20/20` 正确，**同文件调用 precision = 1.00**；
  - 样本明细、过滤规则、known risk 与漏检原因写入 `docs/decisions.md` D4 节；
  - 统计口径：flask `src` 24 个 `.py` → 845 条调用记录，其中 `same_file=125`
    （其余 unresolved_attribute=350 / unresolved_cross_file=248 / unresolved_dynamic=70 / unresolved_unknown=52）。
- 代码注释规范化：统一为 `src/indexing/*.py`、`src/config.py`、`src/storage/mysql.py` 与 `scripts/*.py`
  补充模块/类/函数 docstring（用途、参数、返回、副作用）及关键逻辑注释，行为不变（`30 passed`）。
- 任务 3（同文件调用边 + JSONL）已完成：
  - `call_graph_builder.py` 实现 `resolve_call`（动态/self·cls/限定名/裸名解析，返回 `callee, resolution, callee_file`）、
    `parse_current_cls`（最长类前缀匹配）、`build_call_edges`（重组 `NameIndex` + `extract_calls`，跳过自环）、
    `write_jsonl`（自动建父目录、每条记录一行 JSON）；
  - `tests/test_call_graph.py` 9 个 case：直接调用、self 方法、嵌套类最长前缀、cls classmethod、
    显式 `A.m()`、显式自调用跳过、5 类 unresolved 原因保留、内置/自调用过滤不输出、JSONL 写入；
  - flask `src` 包冒烟：24 files → 845 edges（same_file=125, unresolved_attribute=350,
    unresolved_cross_file=248, unresolved_dynamic=70, unresolved_unknown=52），
    输出 `data/d4_call_edges.jsonl`（845 行，已 gitignore）。
- 任务 2（名称索引）已完成：
  - `name_index.py` 实现 `module_name_from_path`（路径转模块名，`__init__.py` 去 `__init__`）、
    `parse_imports`（`import`/`from ... import`/别名/相对导入；跳过 `from x import *` 与 `__future__`）、
    `build_name_index`（复用 `parse_file` + `parse_imports` + CST 类定义收集，组装 `NameIndex`）；
  - `tests/test_name_index.py` 9 个 case：模块名、普通 import/别名、`import a.b` 只绑顶层 a、多名字语句、
    相对导入、包内 `__init__.py` 相对导入、`..` 父包相对导入、不支持导入跳过、整体索引构建；
  - 测试修正：`test_build_name_index` 预期函数集合漏了外层函数 `outer`，已补为 `outer` + `outer.inner`。
- 任务 1（调用点提取）已完成：
  - `ast_parser.py` 新增 `CallSite(caller, callee_raw, file_path, line)` + `extract_calls(file_path, source)`；
  - 用 `(kind, name)` 作用域栈区分 class/function：`function_definition` 只遍历 `body`，嵌套调用递归收集，
    `function`/`class` 帧生成 `qualified_name` 作为 caller；
  - 过滤：`builtins` 裸名（`print` 等）与自调用（`f()` 内 `f()`、`A.m` 内 `self.m` / `cls.m`）；
  - `tests/test_calls.py` 8 个 case：普通/属性/嵌套调用、嵌套函数、装饰器与默认参数、内置与自调用过滤、类方法、函数体外跳过。
  - 已知边界（待完善/记录）：默认参数里的调用被完全跳过（可能漏外层函数的 call）；
    内置同名遮蔽与类方法内裸名 `m()` 的过滤为简化规则。

### 验收记录

- 任务 1 测试（`uv run pytest`）：`12 passed in 0.02s`（`test_calls.py` 8 passed + `test_parser.py` 4 passed）。
  终端显示的 `66%` 是 pytest 按已执行用例数/总用例数的进度显示（8/12≈66%），不是通过率；全部执行完为 `100%`。
- 任务 2 测试（`.venv/bin/python -m pytest tests/test_name_index.py -q`）：`9 passed in 0.03s`；
  全部测试：`21 passed in 0.02s`（test_calls 8 + test_parser 4 + test_name_index 9）。
- 任务 3 测试（`.venv/bin/python -m pytest tests/test_call_graph.py -q`）：`9 passed in 0.03s`；全部测试 `30 passed in 0.04s`。
- 任务 4/5 验收：`data/d4_call_edges.jsonl` 共 845 条，`same_file=125`；固定种子 2026 抽 20 条人工核对
  **20/20 正确，precision=1.00**；过滤规则与漏检原因见 `docs/decisions.md` D4 节。
- 任务 2 flask 包冒烟（root=`repos/flask/src`）：`files=24 modules=24 functions=363 classes=53 imports=294`；
  `flask.app` imports 抽取示例：`t -> (typing, None)`、`g -> (flask.globals, g)`。
  注：整仓 scanner 扫到 83 个 `.py`，其中 `src` 包内 24 个；D5 接入整仓时需处理包外文件（不要直接对 src root 外路径 `relative_to`）。

### 今日知识沉淀

- [tree-sitter Python 里常见节点有哪些？D3/D4 到底在树里找什么](../knowledge/python/01-basics/02-python-cst-node-types.md)
- [D4 从调用点到调用边：总体拆解、所需 Python 语法与易错点](../knowledge/python/03-engineering/05-d4-call-extraction-pipeline.md)
- [`obj.method()` 能静态解析吗？类型推导的分层实现与代价](../knowledge/python/03-engineering/05-d4-call-extraction-pipeline.md)
- [pytest 输出里的 66% 是什么？](../knowledge/python/03-engineering/04-pytest-basics.md)
- [pytest 测试函数的 `tmp_path` 参数为什么不用手动传？fixture 注入机制](../knowledge/python/03-engineering/04-pytest-basics.md)
- [fixture 是什么？pytest 测试资源工厂、依赖注入、yield 清理与作用域](../knowledge/python/03-engineering/04-pytest-basics.md)
- [模块、包与 import 绑定语义：多种 import 写法、相对导入、import * 为什么先跳过](../knowledge/python/02-mechanism/04-module-package-and-import-binding.md)
- [IDE 报「函数必须在所有代码路径上返回值」是什么问题？](../knowledge/python/04-troubleshooting/02-function-must-return-on-all-paths.md)

### 遇到的问题与解决

- `parse_calls` 首版把 `child_by_field_name("name")` 当成递归开关，导致 `block` / `expression_statement` / `call`
  拿不到 `name` 字段就不再往下走，全部返回 0 条；修正：默认分支无条件递归 `named_children`，字段只用于特定节点取字段。
- `call` 分支曾把 `("function", node_func)` 压栈，且只在 `node_name` 存在时递归，导致 `outer(inner())`
  漏掉内层调用；修正：call 是表达式不改变作用域栈，记录/过滤后继续递归它的 `named_children`。
- 补充内置函数与自调用过滤后，`test_self_builtin` / `test_class_method` 通过（12 passed）。
- `module_name_from_path` 误把 `r = Path(file_path)`（应为 `Path(root)`），导致 `relative_to` 自己得到 `.` 后 `with_suffix` 报错。
- `parse_imports` 首版把 `child_by_field_name("name")` 当节点类型判断，且把 `import_from_statement` 当成 `import_statement` 的子节点；
  修正：用 `node.type` 判断类型、顶层 `if/elif` 分别处理两类语句、`from` 先算来源模块再统一遍历导入项；
  另外补齐 `return bindings` 与 `alias.text.decode()`（漏括号会拿到方法对象）。
- `parse_current_cls` 首版在循环内提前 `return ""` 且从完整 caller 开始试；修正：找到才 return，全部试完再返回空，按从长到短类前缀取最长匹配。
- `resolve_call` 的 unresolved 分类曾全写成 `unresolved_attribute`，漏区分 `unresolved_cross_file`（import 别名/跨文件）、`unresolved_unknown`（同文件找不到）。
- IDE 报「函数必须在所有代码路径上返回值」：`if/elif` 链最后是 `elif "." not in callee_raw:` 没有 `else` 兜底，
  静态类型检查器认为可能 fallthrough 返回 `None`；改成 `else:` 后消除（见知识文档）。
- `test_build_name_index` 预期集合漏了函数 `outer` 本身（只写了 `outer.inner`），已修正测试预期。
- `from __future__ import annotations` 在 tree-sitter 中是 `future_import_statement`，不是 `import_from_statement`；
  因此 import 别名解析自然跳过它，测试也能保持 `{}`。

### 八股主题

- 事务隔离级别、脏读/不可重复读/幻读（押后）

### LeetCode 题目

- （押后）

### 今日 commit

- `5b71e08 D4: 调用点提取 + 名称索引 + 同文件调用图`
