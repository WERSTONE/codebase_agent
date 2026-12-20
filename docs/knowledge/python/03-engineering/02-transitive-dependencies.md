# pyproject.toml 里没写 python-dotenv，为什么 import 却能用？——直接依赖 vs 传递依赖

> 领域/分类：`python / 03-engineering` ｜ 来源问题：2026-12-19 ｜ 难度：入门 ｜ 状态：已掌握
> 前置知识：`python/03-engineering/01-env-file-and-secrets.md`

## 1. 我当时的问题

- 原问题：`pyproject.toml` 里没有 `python-dotenv`，为什么之前的 `scripts/test_mysql.py` 用 `load_dotenv()` 没报错？我自己在 `config.py` 里 import 也能用？
- 为什么问它：`src/config.py` 用了 `from dotenv import load_dotenv`，不确定要不要把它加进依赖、怕依赖管理出问题。

## 2. 一句话结论

因为 `python-dotenv` 是**传递依赖**：项目的直接依赖 `pydantic-settings` 依赖它，`uv` 按 `uv.lock`
把整棵依赖树都装进了 `.venv`，所以能 import。但项目自己没有声明它，这是「借别人的依赖」，
不可靠；要么显式声明成直接依赖，要么改用已声明的 `pydantic-settings`。

## 3. 原理展开

- **直接依赖**：写在 `pyproject.toml` 的 `dependencies` 里，项目自己声明需要。
- **传递依赖**：不写在 `pyproject.toml`，而是被某个直接依赖要求的。以本项目为例：

  ```
  pydantic-settings 2.16.4  →  python-dotenv>=1.2.2
  uvicorn (standard extra)  →  python-dotenv>=0.13
  ```

  `uv` 解析整棵依赖树后把所有包写进 `uv.lock` 并安装；`grep 'name = "python-dotenv"' uv.lock` 能看到它。
- **怎么查谁带的**：用 `importlib.metadata` 遍历所有已安装包的 `requires`，或看 `uv.lock` 对应条目：
  ```python
  import importlib.metadata as m
  for d in m.distributions():
      for r in (d.requires or []):
          if "dotenv" in r.lower():
              print(d.metadata["Name"], d.version, r)
  ```
- **风险**：
  1. 间接依赖不是你的契约，哪天上游去掉/换实现，你的 import 就断；
  2. 不写进自己的 `pyproject.toml`，依赖清单看不出项目真正用了它；
  3. 只看 pyproject 的人（或工具）会以为项目不需要它。
- **正确做法**：用了就显式声明 —— `uv add python-dotenv`，它被写进 `pyproject.toml` 并同步更新 `uv.lock`，
  从「传递依赖」升级为「直接依赖」。这不会新增安装包（本来就已经装了），只是把契约写清楚。
- 另一个反直觉点：为「减少依赖」避开 `pydantic-settings`，其实它已经在 `pyproject.toml` 里了，
  而且正是它把 `python-dotenv` 带进来的；少用一个已声明依赖并不会减少安装体积。

## 4. 与本项目的关系

- `src/config.py` 选择 `os.getenv` + `python-dotenv` 的 `load_dotenv()` 读取 `.env`；
  已在 `pyproject.toml` 的 `dependencies` 显式加入 `python-dotenv>=1.2.4`（`uv.lock` 同步更新）。
- `load_dotenv()` 要放在 `Settings` 类定义**之前**，因为类属性表达式在 class 定义时求值；
  放在之后会导致 `.env` 尚未加载、字段全部落回默认值。
- D1 的 `scripts/test_mysql.py` 能跑正是靠传递依赖；现在它已是直接依赖，不再依赖巧合。

## 5. 跨领域关联

- 主知识点：本篇
- 相关：`python/03-engineering/01-env-file-and-secrets.md`（`.env` 与配置管理）

## 6. 自测题

1. 「直接依赖」和「传递依赖」的区别是什么？`uv.lock` 里记录的是哪一类？
2. 项目代码 import 了一个没写在 `pyproject.toml` 里的包，为什么可能能跑？风险是什么？
3. 为什么 `load_dotenv()` 放在 `class Settings` 定义之后会导致读不到 `.env` 的值？

## 7. 常见误区 / 面试追问

- 误区：以为「能 import」就表示「依赖声明没问题」——`.venv` 里有不代表你的项目契约里有。
- 误区：为减少依赖而不用已声明的库，反而依赖了未声明的传递依赖。
- 追问：`pip freeze` / `uv lock` / 锁文件在复现环境里各起什么作用？
- 追问：为什么生产环境一般要锁定精确版本（lockfile）而不是只写 `>=`？
