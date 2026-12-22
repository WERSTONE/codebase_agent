# 标题：绝对导入与相对导入：`from src...` 和 `from .scanner...` 什么时候能用

> 领域/分类：`python / 02-mechanism` ｜ 来源问题：2026-12-20 ｜ 难度：入门 ｜ 状态：待复习
> 前置知识：[python -m 与 sys.path](01-python-m-flag-and-sys-path.md)

## 1. 我当时的问题

- 原问题：`import` 什么时候用相对引用（`.` / `..`），什么时候用绝对引用（`from src...`）？
  为什么在哪个目录下运行会影响 `from src...` 能不能成功？
- 为什么问它（项目场景）：`scripts/ts_parser_in_flask.py` 里 `from src.indexing...` 直接用
  `uv run scripts/ts_parser_in_flask.py` 跑报 `ModuleNotFoundError: No module named 'src'`。

## 2. 一句话结论

- **绝对导入** `from src.indexing.scanner import scan_repo`：从 `sys.path` 里的搜索根（本项目是仓库根目录）
  开始找顶层包 `src`；只要**仓库根在 `sys.path` 里**就能用。
- **相对导入** `from .scanner import ...`：相对当前模块所在的包（`__package__`）解析，只有
  **模块以“包的一部分”身份被导入**时才可用；直接运行脚本（`__package__` 为空）会报
  `ImportError: attempted relative import with no known parent package`。
- 本项目统一用**绝对导入**；`scripts/`、`tests/` 不属于 `src` 包，更不能用相对导入。

## 3. 原理展开

### 3.1 绝对导入

```python
from src.indexing.scanner import scan_repo
```

- 第一个名字 `src` 是**顶层锚点**，Python 在 `sys.path` 的各个目录里找 `src/` 包；
- 所以它只关心「仓库根在不在 `sys.path`」，不关心当前文件在哪个目录；
- IDE、测试和 `python -m` 下都清晰可读，是本项目约定（见 README 依赖方向与 D2 日志）。

### 3.2 相对导入

```python
# 文件：src/indexing/name_index.py
from .scanner import ScannedFile        # 同级模块（src.indexing.scanner）
from ..storage import mysql             # 上一级包（src.storage）
```

- 前导 `.` 的数量表示相对当前包的层级：`.` 当前包、`..` 父包；
- 解析依赖模块的 `__package__`，而不是 `sys.path`；
- 需要目录是包（有 `__init__.py`，本项目 `src/`、`src/indexing/` 都有）；
- 只有在包上下文里有效：`python -m src.indexing.run`、`from src.indexing import run`、
  pytest 导入时成立；`python src/indexing/run.py` 直接执行时 `__package__` 为空，报错。

### 3.3 三种执行方式的差别

| 启动方式（在仓库根） | `sys.path[0]` | `__name__` | 相对导入可用？ | `from src...` 可用？ |
|---|---|---|---|---|
| `python scripts/foo.py` | `scripts/`（文件所在目录） | `"__main__"` | ❌ 无包上下文 | ❌ 根不在 sys.path |
| `python src/indexing/run.py` | `src/indexing/` | `"__main__"` | ❌ | ❌ |
| `python -m scripts.foo` | 当前目录（仓库根） | `"__main__"` | `.` 相对 namespace 包可用但无意义 | ✅ |
| `python -m src.indexing.run` | 当前目录（仓库根） | `"__name__ == '__main__'"`，`__package__ = "src.indexing"` | ✅ | ✅ |
| 被测试/别的模块 import | 由导入方决定，仓库根在 sys.path | 模块真名 | ✅ | ✅ |

注意：`sys.path[0]` 取的是**脚本所在目录**而不是「你当前在哪个 shell 目录」，所以即使你在仓库根执行
`python scripts/foo.py`，根目录也不会自动进 `sys.path`。`python -m` 才会把**当前工作目录**放进搜索路径。

### 3.4 那到底该选哪个

| 位置 | 推荐写法 | 原因 |
|---|---|---|
| `src/` 包内部模块 | `from src.xxx import ...`（项目约定） | 从仓库根开始清晰；不依赖当前文件位置 |
| `scripts/` 验收脚本 | 绝对导入 + `python -m scripts.xxx` 运行 | 脚本本身不在 `src` 包内，不能用相对导入 |
| `tests/` 测试 | 绝对导入 `from src...` | 测试作为独立文件被 pytest 导入，不是 `src` 包成员 |
| 入口 `run.py` | 绝对导入 | 无论是 `-m` 还是未来直接执行都不受 `__package__` 影响 |

不建议在业务文件里写 `sys.path.insert(0, ...)` 来绕过导入问题：隐藏了运行前提，
应该用 `python -m`、`PYTHONPATH=.`（临时）或 `[tool.pytest.ini_options] pythonpath = ["."]`（测试）解决。

## 4. 与本项目的关系

- 所有 `src/indexing/*.py`、`src/storage/*.py` 之间统一 `from src...` 绝对导入；
- `scripts/ts_parser_in_flask.py` 等验收脚本必须从仓库根运行：`uv run python -m scripts.ts_parser_in_flask`
  （或 uv 0.13+ 的 `uv run -m scripts.ts_parser_in_flask`）；
- `pyproject.toml` 已配置 pytest `pythonpath = ["."]`，`tests/` 里 `from src...` 不需要手动改 `sys.path`。

## 5. 跨领域关联

- 主知识点：本篇
- 相关：[python -m 与 sys.path](01-python-m-flag-and-sys-path.md)

## 6. 自测题

1. `from src.indexing.scanner import scan_repo` 的查找起点是什么？为什么它要求仓库根在 `sys.path`？
2. `from .scanner import ...` 依赖的是 `sys.path` 还是 `__package__`？直接运行文件时为什么失败？
3. 在仓库根执行 `python scripts/foo.py`，`sys.path[0]` 是哪个目录？换成 `python -m scripts.foo` 呢？
4. 为什么 `tests/` 和 `scripts/` 里不应该写相对导入？

## 7. 常见误区 / 面试追问

- 误区：「在仓库根目录运行脚本，`from src...` 就一定能用」——直接运行文件时 sys.path[0] 是脚本目录，根目录不在其中。
- 误区：把 `uv run` 当成会配置 `PYTHONPATH` 的工具——它只切换虚拟环境执行命令。
- 误区：以为相对导入就是「相对于当前文件路径」——它是相对于模块所在的包（`__package__`）。
- 追问：namespace package（没有 `__init__.py` 的 `scripts/`）为什么能被 `python -m scripts.foo` 导入？（PEP 420）
