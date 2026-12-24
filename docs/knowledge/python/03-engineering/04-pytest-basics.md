# 标题：没写过测试，pytest 入门：怎么给 `parse_file` 写 4 个基础 case

> 领域/分类：`python / 03-engineering` ｜ 来源问题：2026-12-20（2026-12-21 补充输出百分比） ｜ 难度：入门 ｜ 状态：待复习
> 前置知识：[tree-sitter 怎么用](03-tree-sitter-basic-usage.md)

## 1. 我当时的问题

- 原问题：之前没写过测试，pytest 是什么、测试文件怎么写、怎么运行、失败怎么看？
- 为什么问它（项目场景）：D3 任务 3 要给 `src/indexing/ast_parser.py` 写 `tests/test_parser.py`
  （普通函数、嵌套函数、类方法、语法错误容忍）。

## 2. 一句话结论

pytest 的测试就是一个**以 `test_` 开头的普通函数**，里面调用被测代码、用 `assert` 断言结果；
文件名 `test_*.py`、函数名 `test_*`，在项目根目录运行 `pytest` 自动发现并执行，
断言失败就显示期望值与实际值——不需要继承类、不需要 `unittest` 样板。

## 3. 原理展开

### 3.1 最小例子

```python
# tests/test_demo.py
from src.indexing.ast_parser import parse_file


def test_empty_source():
    assert parse_file("x.py", b"") == []
```

- 文件名 `test_demo.py`、函数名 `test_empty_source` 都以 `test_` 开头才会被发现；
- 函数里不需要参数（后面才学 fixture）；
- 用 `assert 条件` 判断，不满足就抛 `AssertionError`，pytest 捕获并标记 `FAILED`；
- 通过时函数正常返回，pytest 标记 `PASSED`。

### 3.2 如何运行

```bash
# 跑全部（pyproject.toml 已配置 testpaths=["tests"]，不会扫 scripts/ 和 repos/）
.venv/bin/python -m pytest -q

# 只跑某个文件
.venv/bin/python -m pytest tests/test_parser.py -q

# 只跑某个函数
.venv/bin/python -m pytest tests/test_parser.py::test_plain_function -q

# -v 显示每条用例名字，-x 遇到第一个失败就停
```

`python -m pytest` 会把当前目录加入 `sys.path`，`from src...` 才能导入；
项目也配置了 `pythonpath = ["."]`，用 `.venv/bin/pytest` 也可以。

### 3.3 测试结构：准备 → 执行 → 断言

```text
1. 准备输入（源码字符串 → encode 成 bytes、传 file_path）
2. 调用 parse_file 得到结果
3. 断言字段（名称、限定名、起止行、参数、docstring）
```

针对纯函数 `parse_file(file_path, source)`，建议在测试文件里写一个辅助函数：

```python
def _parse(source: str, file_path: str = "sample.py"):
    return parse_file(file_path, source.encode("utf-8"))
```

这样每个测试只需要关注源码字符串和断言，不用重复写 `.encode()`。

### 3.4 源码字符串与行号陷阱

测试里的多行源码如果用三引号字符串写在函数内部，**缩进会被算进字符串**；
`textwrap.dedent` 可以去掉共同缩进，但**开头多一个换行会让第 1 行变成空行**，行号断言就错了。
两种推荐写法：

- 在 `tests/test_parser.py` 顶部（顶格）定义模块级字符串常量：
  ```python
  SRC_PLAIN = '''def add(a, b=1):
      """sum"""
      return a + b
  '''
  ```
- 或者在测试里用显式 `\n` 拼接：
  ```python
  source = "def add(a, b=1):\n    \"\"\"sum\"\"\"\n    return a + b\n"
  ```

注意 docstring 的三引号与外层三引号不要冲突（外层 `'''` 内层用 `"""`）。

### 3.5 怎么断言更好

- 对 dataclass 可以逐字段断言，失败信息更直观：
  ```python
  assert fn.name == "add"
  assert fn.qualified_name == "add"
  assert fn.start_line == 1
  ```
- 不确定预期数量时先用 `assert len(result) == 1` 卡住；
- 容忍型用例不要写死脆弱细节：例如语法错误文件不应依赖 `broken` 条目是否存在，
  应断言「不抛异常 + `good` 一定在结果里」；
- 一次测试只验证一类行为；名字写清楚（`test_nested_function_qualified_name`）。

### 3.6 读失败输出

`assert fn.qualified_name == "TestClass.change"` 失败时 pytest 会打印：

```text
E   assert 'change' == 'TestClass.change'
```

左边是实际值，右边是期望值；先看哪条 assert、再看实际值，回到 `ast_parser.py` 对应逻辑排查。

### 3.7 pytest 输出里的百分比是什么

运行 `uv run pytest` 时出现：

```text
tests/test_calls.py ........                                     [ 66%]
tests/test_parser.py ....                                        [100%]
```

这里的 `66%` 是 pytest 的**执行进度百分比**，不是通过率：

- 本次共收集 12 个用例；
- `test_calls.py` 有 8 个，跑完时 `8 / 12 ≈ 66.7%`，显示 `66%`；
- 接着跑 `test_parser.py` 的 4 个，`12 / 12 = 100%`。

只要最终有失败，pytest 会单独列 `FAILED` 并返回非零退出码；全部通过时显示 `12 passed`。
所以 `66%` 只是“跑完到哪里了”，不是“只有 66% 通过”。

### 3.8 测试函数的 `tmp_path` 参数为什么不用自己传？

例如测试写：

```python
def test_build_name_index(tmp_path):
    repo = tmp_path / "repo"
    ...
```

运行 `pytest` 时并没有人手动给 `tmp_path` 传参数，但测试能运行。原因是：

- pytest 收集到测试函数后，会检查它的**参数签名**；
- 参数名 `tmp_path` 匹配 pytest 内置 **fixture** 的名字；
- pytest 在调用测试函数前先创建这个 fixture 的值，再按参数名注入进去，等价于：
  ```text
  pytest 内部调用：test_build_name_index(tmp_path=Path("/tmp/pytest-of-.../test_build_name_index0"))
  ```
- 所以测试函数签名里的参数不是让调用方传的，而是 fixture 名；
- fixture 默认作用域是 `function`：每个测试拿到独立临时目录，互不污染；
- `tmp_path` 返回的是 `pathlib.Path`，目录已存在，可直接 `/` 拼文件路径；
- 普通辅助函数（如 `_parse(source)`）不是测试函数，pytest 不会注入，得由测试自己调用并传参；
- 除 `tmp_path` 外还可以用 `@pytest.fixture` 自定义 fixture。

如果自己在 Python 里直接写 `test_build_name_index()` 调用而不传参，就会 `TypeError: missing 1 required positional argument`；
但 pytest 运行不是直接无参调用，而是先解析 fixture 再注入。

### 3.9 fixture 是什么？

#### 最浅版（先只看这一小段）

1. Python 普通函数要几个参数，调用时就要传几个：
   `def f(x): ...` 必须写 `f(123)` 才能跑。
2. pytest 的测试函数本来不带参数：`def test_xxx(): ...`，pytest 直接调用它。
3. 如果你写了 `def test_xxx(tmp_path): ...`，正常情况下会少参数报错；
   但 pytest 特殊处理：它看到参数名 `tmp_path`，就自己建一个临时文件夹，调用时自动传进去。
4. **fixture 就是“pytest 看到这个名字后会自动准备好的东西”**。
   `tmp_path` 是 pytest 自带的 fixture，所以不用我们准备。
5. 自己也能造：给普通函数加 `@pytest.fixture`，然后在测试括号里写这个函数名；
   pytest 会先调用它，把返回值传给测试。

---

#### 完整一点的解释

Fixture 可以理解成 pytest 的「**测试前置准备/测试资源的声明式工厂**」：

- 一个用 `@pytest.fixture` 装饰的普通函数，或者 pytest 内置的 fixture（如 `tmp_path`）；
- 测试函数在参数列表里写 fixture 名字，pytest 就负责调用它并把结果注入进来；
- fixture 可以在测试前准备数据/目录/服务，也可以用 `yield` 在测试后做清理；
- fixture 可以依赖其他 fixture，按名字形成依赖链。

最小自定义示例：

```python
import pytest

@pytest.fixture
def sample_source() -> bytes:
    return b"def f():\n    pass\n"

def test_parse_sample(sample_source):
    assert b"def f" in sample_source
```

带清理的 `yield` fixture：

```python
@pytest.fixture
def temp_file(tmp_path):
    p = tmp_path / "sample.py"
    p.write_text("def f():\n    pass\n", encoding="utf-8")
    yield p
    # yield 之后的代码在测试结束后执行（清理）
    p.unlink()
```

fixture 也可以组合使用：

```python
@pytest.fixture
def repo_dir(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    return repo
```

常用内置 fixture：

| fixture | 作用 |
|---|---|
| `tmp_path` | 每个测试独立的临时目录 `Path` |
| `monkeypatch` | 临时修改环境变量/属性/字典后自动恢复 |
| `capsys` | 捕获 stdout/stderr 输出 |
| `caplog` | 捕获日志 |
| `request` | 访问当前测试/fixture 的上下文 |

作用域默认是 `function`（每个测试重新创建）；可设 `scope="module"` / `"session"` 等跨测试复用，但共享可变状态要小心。
多个测试共用的 fixture 通常放 `conftest.py`；本项目后面写 fake LLM / fake Embedding provider 时适合用 fixture 管理。

与普通辅助函数对比：

- `def _parse(source): ...` 是普通函数，测试内部自己调用、自己传参；
- `def test_x(tmp_path): ...` 中 `tmp_path` 是 fixture 名，pytest 解析参数后自动注入并管理生命周期。

## 4. 与本项目的关系

- `tests/test_parser.py`：D3 要求至少 4 个 case（普通函数、嵌套函数、类方法、语法错误容忍），
  用它锁定 `parse_file` 的接口契约，后续改 `ast_parser.py` 时回归保护。
- D18 会扩展到 ≥8 个 case（装饰器、类型注解、空文件、异步函数等）。

## 5. 跨领域关联

- 主知识点：本篇
- 相关：[AST / CST 概念](../01-basics/01-ast-cst-and-tree-sitter.md)
- 相关：[tree-sitter 的 node.text 与 Pylance 报错](../04-troubleshooting/01-tree-sitter-node-text-optional.md)

## 6. 自测题

1. pytest 如何发现测试文件和测试函数？为什么 `scripts/test_parser.py` 不会被默认收集？
2. `assert` 失败时，pytest 如何显示期望值与实际值？
3. 为什么测试里的多行源码要注意缩进和开头换行？对行号断言有什么影响？
4. 为什么测试应调用 `parse_file` 而不是直接调用内部 `walk`？
5. pytest 进度显示 `66%` 代表什么？怎样判断测试是否全部通过？
6. `def test_x(tmp_path)` 中的 `tmp_path` 是谁传进来的？直接调用该函数不传参会怎样？
7. fixture 是什么？普通辅助函数和 fixture 的本质区别是什么？`yield` fixture 的作用是什么？

## 7. 常见误区 / 面试追问

- 以为需要 `class TestX(unittest.TestCase)` 才能写测试；pytest 纯函数即可。
- 忘记 `.encode()`：`parse_file` 要 `bytes`，直接传 `str` 会在 tree-sitter 处失败。
- 多行字符串缩进没处理，源码变成带缩进的模块，导致 `start_line` 差 1 或解析出错。
- 断言写得太宽（只 `assert result`）或不检查实际字段，测试通过但契约没锁定。

