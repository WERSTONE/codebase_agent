# `load_dotenv()` 的路径与调用时机、类属性何时求值——为什么配置类会悄悄读到默认值

> 领域/分类：`python / 02-mechanism` ｜ 来源问题：2026-12-19 ｜ 难度：入门 ｜ 状态：已掌握
> 前置知识：`python/03-engineering/01-env-file-and-secrets.md`、`python/03-engineering/02-transitive-dependencies.md`

## 1. 我当时的问题

- 原问题（写在 `src/config.py` 注释里）：
  1. `.env` 不应该指的是相对目录吗？是不是必须在项目根目录下运行才正确？
  2. 把 `load_dotenv()` 放在 `class Settings` 后面会怎样？
  3. 先把所有环境变量 `os.getenv()` 存到一个数组里再读，是不是减少调用、会快一些？
- 为什么问它：D2 写 `src/config.py` 时用 `os.getenv` + `load_dotenv()` 读 MySQL 配置，担心路径写法和加载顺序不对。

## 2. 一句话结论

`load_dotenv()` 不带参数时是**从调用它的源文件所在目录向上**找 `.env`，不是按当前工作目录（cwd）找，
所以从别的目录运行也能找到项目根的 `.env`；想彻底明确就传绝对路径。
类体里的属性表达式在**类定义时执行一次**，所以 `load_dotenv()` 必须放在 `class Settings` 之前，否则读到的全是默认值。
`settings.mysql_host` 之后只是普通属性访问，`os.getenv` 也只是一次字典查找，不需要提前缓存优化。

## 3. 原理展开

### 3.1 `load_dotenv()` 怎么找 `.env`

- `load_dotenv()` 无参时内部走 `find_dotenv()`：从**调用 `load_dotenv()` 的代码文件所在目录**开始，逐级向上找 `.env`，
  找到就加载到 `os.environ`（默认不覆盖已存在的环境变量）。
- 所以 `src/config.py` 里调用它时，起点是 `项目根/src`，上一级就是项目根，能找到 `.env`；
  即使你在 `/tmp` 运行 Python，只要 import 的是项目里的 `src.config`，起点还是 `src/config.py` 所在目录。
- 对比：`pydantic-settings` 的 `SettingsConfigDict(env_file=".env")` 是 **cwd 相对路径**，从别的目录跑就会找不到；
  用这类库时建议显式写绝对路径：
  ```python
  from pathlib import Path
  PROJECT_ROOT = Path(__file__).resolve().parents[1]
  # pydantic-settings: env_file=PROJECT_ROOT / ".env"
  # python-dotenv:    load_dotenv(PROJECT_ROOT / ".env")
  ```
- 边界：交互式 shell / `python -c` 等场景没有源码文件，`find_dotenv()` 会按 cwd 找；所以显式路径最稳。
  `load_dotenv(override=False)` 默认不覆盖已有的进程环境变量。

### 3.2 类属性何时求值

Python 的 `class` 体是**顶层代码**，在 import / 定义该类时从上到下执行一次：

```python
load_dotenv()              # ← 先执行，环境变量已写入 os.environ

class Settings:
    host = os.getenv("MYSQL_HOST", "127.0.0.1")   # ← class 定义时求值一次

settings = Settings()      # 实例化不会重新计算类属性
```

如果反过来把 `load_dotenv()` 写在 `class Settings:` 之后：

```python
class Settings:
    host = os.getenv("MYSQL_HOST", "127.0.0.1")   # 此时 .env 还没加载 → 拿默认值

load_dotenv()              # 已经晚了，类属性早就定好了
```

结果所有字段都落回默认值；如果 `.env` 的值恰好与默认值相同（像本项目当时 `MYSQL_HOST=127.0.0.1`），
表面看不出问题，改 `.env` 才会暴露。想让「每次实例化都重新读环境变量」，可以改成在 `__init__` 里读或用 pydantic-settings。

### 3.3 为什么不需要「先全部存数组再读」

- `os.getenv("X")` 本质是 `os.environ.get("X")`，`os.environ` 就是一个映射（底层是字典），查找是 O(1)；
- 而且类属性只在 **import 时求值一次**，不是每次访问 `settings.host` 都重新 `getenv`；
  之后 `settings.host` 是普通属性访问；
- 5 次 getenv 的开销可以忽略，提前全部拷贝到数组/字典反而多一层数据、代码更绕。
  这是典型的「不用提前优化」——性能问题要先测再有针对性地改。

## 4. 与本项目的关系

- `src/config.py` 的 bug 就来自这个时机问题：最初 `load_dotenv()` 写在 class 定义后面，review 后移到 `class Settings` 之前。
- 验证：在 `/tmp` 目录下 `import src.config`，`os.environ` 中成功注入项目 `.env` 的 `MYSQL_HOST=127.0.0.1`，证明不依赖 cwd。
- 我们的决策：保留 `os.getenv` + `python-dotenv`；`load_dotenv()` 用无参调用（已验证跨目录可用），若以后换 pydantic-settings 则需写绝对路径。
- 配置统一存 naive 本地时间（`mtime`/`last_indexed_at`）也与配置读取文档一并在 `docs/decisions.md` D2 记录。

## 5. 跨领域关联

- 主知识点：本篇
- 相关：`python/03-engineering/01-env-file-and-secrets.md`（`.env` 与密钥管理）
- 相关：`python/03-engineering/02-transitive-dependencies.md`（为什么直接声明 python-dotenv）

## 6. 自测题

1. `load_dotenv()` 无参时从哪个目录开始找 `.env`？`pydantic-settings` 的 `env_file=".env"` 呢？
2. 为什么把 `load_dotenv()` 放在 `class Settings` 后面会让配置全部变成默认值？类属性是什么时候求值的？
3. 为什么「把环境变量提前全部存到数组再读」不是有意义的优化？

## 7. 常见误区 / 面试追问

- 误区：以为 `load_dotenv()` 一定按当前工作目录找文件——它是按调用文件所在目录向上找（交互式场景才是 cwd）。
- 误区：类属性写 `os.getenv(...)` 以为每次访问都会重新读——只求值一次，后续只是属性读取。
- 追问：什么情况下需要在实例化时重新读环境变量（如测试 monkeypatch 环境变量）？怎么设计？
- 追问：`os.environ` 与 `.env` 文件里的同名键谁优先？（默认 `.env` 不覆盖已存在的进程环境变量）
