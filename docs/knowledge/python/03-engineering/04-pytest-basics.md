# 标题：没写过测试，pytest 入门：怎么给 `parse_file` 写 4 个基础 case

> 领域/分类：`python / 03-engineering` ｜ 来源问题：2026-12-20 ｜ 难度：入门 ｜ 状态：待复习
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

## 7. 常见误区 / 面试追问

- 以为需要 `class TestX(unittest.TestCase)` 才能写测试；pytest 纯函数即可。
- 忘记 `.encode()`：`parse_file` 要 `bytes`，直接传 `str` 会在 tree-sitter 处失败。
- 多行字符串缩进没处理，源码变成带缩进的模块，导致 `start_line` 差 1 或解析出错。
- 断言写得太宽（只 `assert result`）或不检查实际字段，测试通过但契约没锁定。
