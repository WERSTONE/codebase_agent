# 为什么 `python -m src.indexing.run` 能跑，直接运行文件却 `ModuleNotFoundError: No module named 'src'`

> 领域/分类：`python / 02-mechanism` ｜ 来源问题：2026-12-19 ｜ 难度：入门 ｜ 状态：已掌握
> 前置知识：无

## 1. 我当时的问题

- 原问题：我可以直接 `uv run src/indexing/run.py --repo repos/flask` 吗？
- 为什么问它：D2 的 `run.py` 里写的是绝对导入 `from src.storage.mysql import ...`，实际运行时直接运行文件报
  `ModuleNotFoundError: No module named 'src'`，而用 `-m` 能跑。

## 2. 一句话结论

`uv run` 只负责「用项目环境执行命令」，不改变 Python 的模块导入规则。
直接运行文件时 Python 把**文件所在目录**（`src/indexing/`）放进 `sys.path`，所以找不到项目根下的 `src` 包；
`python -m src.indexing.run` 把**当前工作目录**（项目根）放进 `sys.path` 并按模块导入，所以能行。

## 3. 原理展开

### 3.1 `sys.path[0]` 取决于启动方式

Python 导入 `src.storage.mysql` 时会去 `sys.path` 里的每个目录找 `src/` 包。`sys.path[0]` 的取值取决于启动方式：

| 启动方式 | `sys.path[0]` 是什么 | 能否 from src... |
|---|---|---|
| `python src/indexing/run.py` | `src/indexing/`（脚本所在目录） | 不能，项目根不在搜索路径里 |
| `python -m src.indexing.run` | 当前工作目录（`''`/cwd，即项目根） | 能，根目录下的 `src/` 可见 |
| `python -c "..."` / 交互式 | 当前工作目录 | 能（在项目根运行时） |

所以必须满足两点才能跑通：

1. **在项目根目录执行**（`-m` 把 cwd 作为搜索起点）；
2. **用 `-m` 把模块当包导入**：`-m src.indexing.run` 会先导入 `src`、`src.indexing` 包（`__init__.py`），
   再执行 `run.py`，此时 `__name__ == "__main__"` 成立，触发 `main()`。

正确命令：

```bash
.venv/bin/python -m src.indexing.run --repo repos/flask
# 或
uv run python -m src.indexing.run --repo repos/flask
```

另外两个容易混淆的点：

- `uv run` 是「在项目虚拟环境里跑命令」的包装，比如 `uv run python -m ...`、`uv run pytest`；
  它不会把项目根加进 `sys.path`，直接 `uv run src/indexing/run.py` 同样会 `ModuleNotFoundError`。
- `--repos/flask` 是参数写错了：参数名是 `--repo`，值要分开写 `--repo repos/flask`（或 `--repo=repos/flask`），
  这是 argparse 的规则，与导入无关。

边界/补充：

- 如果想直接 `python src/indexing/run.py` 也能跑，可以把项目安装成包（`pip install -e .` / `uv sync` 带包构建）
  或改用相对导入 / 调整 `PYTHONPATH`，但本项目保留了 `package = false`，统一用 `-m` 更简单。
- 包内的 `__init__.py` 让目录成为包；绝对导入可读性最好，也是 README 的约定。

### 3.2 补充（2026-12-20）：`scripts/` 下的脚本怎么跑

`uv run scripts/ts_parser_in_flask.py` 报 `ModuleNotFoundError: No module named 'src'`，原因相同：
直接运行文件时 `sys.path[0]` 是 `scripts/`，仓库根不在其中；`uv run` 不改变这一点。

正确命令（在仓库根执行）：

```bash
uv run python -m scripts.ts_parser_in_flask
# uv 0.13+ 也支持自己的 -m/--module 选项，等价于上面的写法
uv run -m scripts.ts_parser_in_flask
# 或临时指定 PYTHONPATH
PYTHONPATH=. uv run scripts/ts_parser_in_flask.py
```

- `scripts/` 没有 `__init__.py` 也能 `-m`，因为 Python 3 的 namespace package（PEP 420）允许多种方式导入；
- `-m` 把当前工作目录放进 `sys.path`，所以 `from src...` 能找到；
- 另一种常见坑与导入无关：脚本里 `Path("repo/flask")` 路径拼错也会报 `FileNotFoundError`，本项目目录是 `repos/flask`。
- 绝对导入与相对导入的区别见：[绝对导入与相对导入](03-absolute-vs-relative-imports.md)。

### 3.3 补充（2026-12-20）：`-m` 到底是什么、为什么可以这么写

`-m` 是 **Python 解释器自己的命令行选项**（`python --help`：`-m mod : run library module as a script`）。
但要注意：`uv` 自己也提供了同名选项（本地 uv 0.13.15：`uv run --help` 里有
`-m, --module  Run a Python module`），它会替你执行 `python -m <module>`。
因此下面两种写法在当前环境都能跑：

```bash
uv run python -m scripts.ts_parser_in_flask   # 显式用 python，-m 是 python 的选项
uv run -m scripts.ts_parser_in_flask          # -m 是 uv 的选项，uv 内部调 python -m
```

两种最终都走同一套「按模块名导入」的机制，不是 `uv run -m` 绕过了导入规则；
但不要把 `-m` 后面的模块名写成文件路径（`scripts/x.py` 错）或加 `.py`。

`python -m pkg.mod arg1` 的执行过程：

1. 解释器先处理自己的选项：`-m` 后面跟一个**模块名**（点分路径，如 `scripts.ts_parser_in_flask`、
   `src.indexing.run`），**不写 `.py`、不用 `/`**；模块名之后的 `arg1` 全部原样交给该模块（进入它的 `sys.argv`）；
2. 把当前工作目录加入 `sys.path`（对 `-m` 而言 `sys.path[0]` 是 cwd，而不是某个脚本目录）；
3. 用导入机制（importlib）按模块名逐级找到包和模块：
   - `src/indexing/run.py` ↔ `src.indexing.run`
   - `scripts/ts_parser_in_flask.py` ↔ `scripts.ts_parser_in_flask`（`scripts/` 无 `__init__.py`，
     按 PEP 420 作为 namespace package 被发现）
4. 先导入父包（会执行它们的 `__init__.py`），再由 `runpy._run_module_as_main` 以 `__name__ = "__main__"`
   执行目标模块；此时 `__package__` 仍为 `"src.indexing"` / `"scripts"`（所以相对导入也能用），
   因此 `if __name__ == "__main__":` 同样成立。

对比三种启动写法：

| 写法 | 含义 | 模块/路径解析 | `sys.path[0]` | `__package__` |
|---|---|---|---|---|
| `python -m src.indexing.run` | 按模块名导入并运行 | 通过 `sys.path` 找模块 | 当前目录（cwd） | `src.indexing` |
| `python src/indexing/run.py` | 按文件路径执行 | 相对于当前目录找文件 | `src/indexing/` | `None` |
| `python -c "import ...; ..."` | 执行内联代码 | - | 当前目录（cwd） | `None` |

常见細節：

- 参数位置：`python -m src.indexing.run --repo repos/flask` 中 `--repo` 传给 `run.py` 的 argparse，
  不是传给 Python；如果写成 `python --repo ... -m ...` 会报错。
- 必须从能找到模块的目录运行（本项目是仓库根），否则 `-m scripts...` 会报 `No module named scripts`；
  或者设 `PYTHONPATH=/path/to/repo`。
- `python -m pytest` 也是同一机制：把 pytest 当模块运行，同时把 cwd 放进 `sys.path`，
  所以测试里 `from src...` 能导入。

## 4. 与本项目的关系

- `src/indexing/run.py` 用绝对导入 `from src.storage.mysql import ...`、`from src.indexing.scanner import ...`。
- 项目入口命令统一为：`python -m src.indexing.run --repo ./repos/flask`；后续 CLI、测试均沿用项目根 + `-m`（或 `uv run python -m ...`）。
- D2 验收时直接在项目根目录执行该命令；`run.py` 中保留了 `if __name__ == "__main__": main()`。

## 5. 跨领域关联

- 主知识点：本篇
- 相关：无

## 6. 自测题

1. 为什么 `python src/indexing/run.py` 找不到 `src` 包？`sys.path[0]` 是什么？
2. `python -m src.indexing.run` 执行时，`__name__` 是什么？`if __name__ == "__main__"` 为什么成立？
3. `uv run` 和 `python -m` 各自负责什么？二者能互相替代吗？
4. `uv run scripts/ts_parser_in_flask.py` 为什么失败？`uv run python -m scripts.ts_parser_in_flask` 为什么行？
5. `python -m src.indexing.run --repo repos/flask` 中，`-m` 后面为什么不能写 `.py` / `/`？`--repo` 会传给谁？

## 7. 常见误区 / 面试追问

- 误区：以为 `uv run` 会自动配好包导入路径——它只是使用项目虚拟环境执行命令。
- 误区：把参数名写成 `--repos/flask`，argparse 会报 unrecognized arguments，与 ModuleNotFoundError 是两回事。
- 追问：为什么在项目里写 `from .scanner import ...`（相对导入）在 `-m` 下可以、直接跑文件时不一定行？
- 追问：`PYTHONPATH` 和 `sys.path` 是什么关系？
