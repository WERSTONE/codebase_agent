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

## 7. 常见误区 / 面试追问

- 误区：以为 `uv run` 会自动配好包导入路径——它只是使用项目虚拟环境执行命令。
- 误区：把参数名写成 `--repos/flask`，argparse 会报 unrecognized arguments，与 ModuleNotFoundError 是两回事。
- 追问：为什么在项目里写 `from .scanner import ...`（相对导入）在 `-m` 下可以、直接跑文件时不一定行？
- 追问：`PYTHONPATH` 和 `sys.path` 是什么关系？
