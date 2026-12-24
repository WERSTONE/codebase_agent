## D3 · 2026-12-20（周日）· tree-sitter 解析函数元信息

### 今日任务（来自 plan.md）

- [X] 【手敲】写最简 tree-sitter 示例：打印 CST 根节点与 `function_definition` 范围。
- [X] 【手敲】`src/indexing/ast_parser.py`：遍历 CST，用栈维护当前函数；提取 `name`、`qualified_name`（含 `Class.method`）、`file_path`、`start_line`、`end_line`、参数、docstring。
- [X] 【手敲】`tests/test_parser.py`：至少 4 个基础 case（普通函数、嵌套函数、类方法、语法错误容忍）。
- [X] 【验收】解析 `flask`，人工抽查 20 个函数的名称与起止行，记录准确率。
- [X] 收尾：commit + 日志。

> 八股（索引失效场景）与 LeetCode 按用户安排押后集中做，不阻塞今日任务。

### 今日完成

- 最简 tree-sitter 示例：`scripts/test_parser.py` 解析样例 `scripts/test_cst_assets.py`，
  递归遍历 `named_children`，输出 10 个 `function_definition` 的 name / 起止行 / 参数 / 父链；
  样例含装饰器类方法、`@staticmethod`、嵌套函数 `outer.inner`、语法错误 `def broken(:`。
- `src/indexing/ast_parser.py`：`FunctionInfo` dataclass + `parse_file(file_path, source: bytes)`
  + 内部 `walk(node, stack, results, file_path)`；类/函数名入栈，递归子节点后出栈；
  `extract_docstring` 用 `ast.literal_eval` 去引号/前缀（f-string 返回 None）。
- `tests/test_parser.py`：4 个测试（普通函数、嵌套函数、带装饰器类方法、语法错误容忍），
  覆盖 docstring / 参数 / 起止行 / qualified_name / file_path 断言。
- 验收脚本 `scripts/ts_parser_in_flask.py`：对 `repos/flask` 83 个 `.py` 解析出 1462 个函数，
  固定 `random.Random(2002)` 抽 20 条，输出起止行与首尾源码行供人工核对。

### 验收记录

- 任务 1 冒烟（`.venv/bin/python scripts/test_parser.py`）：共输出 10 个函数：
  `change(11-16, cls,a,b,c)`、`r_add(18-19)`、`outer(21-24)`、`inner(22-23, 父链含 function_definition)`、
  `broken(26-27, 语法错误)`、`__init__(31-32)`、`__init__(39-40)`、`add_cls(43-44)`、
  `add_stat(47-48)`、`add_obj(50-51)`；`root.has_error=True` 且解析不抛异常。
- 任务 2 冒烟（`parse_file("test_cst_assets.py", 源码)`）：返回 10 条 `FunctionInfo`，
  `TestClass.change`、`outer.inner`、`TestParent.__init__`、`Test.__init__`、`Test.add_cls`、
  `Test.add_stat`、`Test.add_obj` 均正确；broken 条目 parameters 为 `(`。
  额外验证 docstring：`"""doc line"""` → `"doc line"`、`r"raw\n"` 保留字面量、
  `f"x {1}"` → `None`、普通转义字符串正确解码。
- 任务 3 测试（`.venv/bin/python -m pytest tests/test_parser.py -q`）：`4 passed in 0.01s`。
- 任务 4 验收（`uv run -m scripts.ts_parser_in_flask`，seed=2002）：
  `files=83 functions=1462`，全部解析无异常；抽样 20 条函数名称与起止行全部正确（`20/20 = 100%`），
  另用 Python `ast` 对同一批 20 条独立复核，20/20 一致。

### 今日知识沉淀

- [AST / CST 是什么？tree-sitter 如何把 Python 源码变成可查询的树](../knowledge/python/01-basics/01-ast-cst-and-tree-sitter.md)
- [tree-sitter 怎么用：从字节到 CST、再到读取节点的五步](../knowledge/python/03-engineering/03-tree-sitter-basic-usage.md)
- [tree-sitter 的 node.text 运行时能解码，Pylance 却提示 decode 不是 None 的属性](../knowledge/python/04-troubleshooting/01-tree-sitter-node-text-optional.md)
- [没写过测试，pytest 入门：怎么给 parse_file 写 4 个基础 case](../knowledge/python/03-engineering/04-pytest-basics.md)
- [绝对导入与相对导入：from src... 和 from .scanner... 什么时候能用](../knowledge/python/02-mechanism/03-absolute-vs-relative-imports.md)
- [python -m 与 sys.path（补充：scripts/ 下脚本怎么跑）](../knowledge/python/02-mechanism/01-python-m-flag-and-sys-path.md)

### 遇到的问题与解决

- `scripts/test_cst.py` 里样例代码直接写在模块顶层被 Python 执行，而 `parser.parse(source_bytes)` 的
  `source_bytes` 未定义（NameError）。原因：tree-sitter 只读文本字节，不解析已执行的类；
  解决：用 `Path(__file__).read_bytes()` 或把样例放进三引号字符串后 `.encode()`。
- Python 代码写在 `.py` 文件顶层时，`parser.parse()` 不会自动解析它；解析对象需用 `read_bytes()` 或字符串 `.encode()` 提供。
- `scripts/test_cst_assets.py` 含语法错误且带 `test_` 前缀，若被 pytest 扫到会在 collection 阶段报错；
  已在 `pyproject.toml` 增加 `[tool.pytest.ini_options] testpaths = ["tests"]` + `pythonpath = ["."]`，
  后续 `pytest` 默认只收集 `tests/`。
- ast_parser review 修复记录：`walk(root, stack=[], results, ...)` 位置参数跟在关键字后（SyntaxError）；
  `list(FunctionInfo)` 应为 `list[FunctionInfo]`；字段拼写 `qulified_name`；
  `node.type == "function_definition" or "async..."` 恒真（async def 仍是 function_definition）；
  取错 `body` 字段；递归传 `stack=[]` 新列表导致 qualified_name 只剩函数名；
  未压入函数名/类名未 pop；`parameters` 兜底为 `"()"` 后仍调 `.text`；
  docstring 改为 `ast.literal_eval`（避免 string_content 不反转义、f-string 误判）。
- 测试第一次跑 `F...`：`test_plain_function` 的 `SRC_PLAIN` 里 `"""sum"""` 顶格写了（缺 4 空格缩进），
  tree-sitter 把函数解析成空 body（1–1 行）、`"""sum"""` 成为模块级语句，导致 `end_line=1`、docstring=None；
  修正：三引号测试源码里函数体必须保持缩进。
- `uv run scripts/ts_parser_in_flask.py` 报 `ModuleNotFoundError: No module named 'src'`：
  直接跑文件时 `sys.path[0]` 是 `scripts/`，仓库根不在搜索路径；改用
  `uv run python -m scripts.ts_parser_in_flask`（或 `PYTHONPATH=.`）。
  另脚本中 `Path("repo/flask")` 目录名写错，应为 `repos/flask`。
- 曾误认为 `uv run -m ...` 一定不行；实测本环境 uv 0.13.15 自身提供 `-m/--module`
  （`uv run --help` 可见），`uv run -m scripts.ts_parser_in_flask` 与 `uv run python -m ...` 均可用，
  已在知识文档 `01-python-m-flag-and-sys-path.md` 更正。

### 八股主题

- 索引失效场景（押后）

### LeetCode 题目

- （押后）

### 今日 commit

- `8fb4a4b D3: tree-sitter 解析函数元信息`（已 push）
