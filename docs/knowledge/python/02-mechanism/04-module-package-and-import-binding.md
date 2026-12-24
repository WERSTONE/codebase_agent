# 模块、包与 import 绑定语义：`import` / `from ... import` / 别名 / 相对导入 / `import *`

> 领域/分类：`python / 02-mechanism` ｜ 来源问题：2026-12-21 ｜ 难度：入门/进阶 ｜ 状态：待复习
> 前置知识：[绝对导入与相对导入](03-absolute-vs-relative-imports.md)、[D4 从调用点到调用边](../03-engineering/05-d4-call-extraction-pipeline.md)

## 1. 我当时的问题

- 原问题：写 D4 `name_index.py` 时搞不清「多种绑定语义」到底是什么；
  包和模块反复出现容易混；`from x import *` 不是引用 `x` 下的全部内容吗，为什么先跳过？
- 为什么问它（项目场景）：`name_index` 要把每个文件的 import 变成
  `本地名 -> (目标模块, 目标符号)` 的别名表，供调用解析查表。

## 2. 一句话结论

- **模块**是一个命名空间单位（通常对应一个 `.py` 文件或内置模块）；**包**是能包含子模块的特殊模块（通常是带 `__init__.py` 的目录）；
  导入包时拿到的也是模块对象。
- import 语句做两件事：**加载目标模块** + **在当前文件的命名空间里绑定一个或几个本地名**；
  不同写法绑定的「本地名是谁」和「指向模块还是符号」不同。
- `from x import *` 不是「导入 x 目录下所有子模块」，而是「把 x 模块执行后公开的命名空间名字复制进来」，
  受 `__all__`、重导出、动态属性影响，静态索引先跳过并记录限制。

## 3. 原理展开

### 3.1 模块 vs 包

以 flask 为例（项目里把 `repos/flask/src` 当作包根 `root`）：

```text
repos/flask/src/
└─ flask/                     # 包 flask
   ├─ __init__.py             # 对应模块名 flask（包本身的模块）
   ├─ app.py                  # 对应模块名 flask.app
   ├─ cli.py                  # 对应模块名 flask.cli
   └─ json/                   # 子包 flask.json
      ├─ __init__.py          # 对应模块名 flask.json（也是包本身的模块）
      └─ provider.py          # 对应模块名 flask.json.provider
```

- **包（package）**：可以包含子模块/子包的目录，传统上要有 `__init__.py`；
- **模块（module）**：`.py` 文件加载后的命名空间对象；包本身加载后**也是一个模块对象**；
- `flask.app` 是普通模块；`flask`、`flask.json` 既是包也是模块；
- 项目里的模块名规则：相对 `root` 去 `.py`、`/` 换 `.`、`__init__` 段省略；
- `root` 选错会把 `src` 算进去（如 `src.flask.app`），导致 import 和模块名对不上。

### 3.2 多种绑定语义：两问就够

每个 import 写法只看两件事：

1. **当前文件里多出了哪个本地名？**
2. **这个本地名指向「整个模块」还是「模块里的某个符号」？**

| 写法 | 本地名 | 指向 | 说明 |
|---|---|---|---|
| `import a` | `a` | 模块 `a` | 最简单 |
| `import a.b` | **`a`** | 模块 `a` | **只绑定顶层 `a`**；访问子模块写 `a.b` |
| `import a.b as ab` | `ab` | 模块 `a.b` | 整个子模块起别名 |
| `import a as b` | `b` | 模块 `a` | |
| `from a import b` | `b` | 模块 `a` 中的符号 `b` | 用 `a.b` 取到后绑定 |
| `from a import b as c` | `c` | 模块 `a` 中的符号 `b` | |
| `from a import b, c as d` | `b`、`d` | `a.b`、`a.c` | 一条语句产生多个绑定 |
| `from . import b` | `b` | 当前包里的 `b`（可能是属性，也可能是子模块） | 相对导入 |
| `from .mod import f as g` | `g` | 当前包下 `mod` 模块里的 `f` | |
| `from a import *` | 多个未知名字 | 模块 `a` 公开的命名空间内容 | 见 3.4 |

对应 `ImportBinding(local_name, target_module, target_symbol)`：

- `import a.b` → `("a", "a", None)`；
- `import a.b as ab` → `("ab", "a.b", None)`；
- `from a import b as c` → `("c", "a", "b")`；
- `from .globals import g`（当前模块 `flask.app`）→ `("g", "flask.globals", "g")`；
- `from . import cli`（当前模块 `flask.app`）→ `("cli", "flask", "cli")`；
  `cli` 到底对应 `flask/__init__.py` 里的属性还是 `flask/cli.py` 子模块，留给后续解析时检查两者。

> `target_symbol=None` 表示「整个模块」；非 `None` 表示「某模块下的符号」。

### 3.3 相对导入与 `is_package`

相对导入的 `.` 是相对**当前模块所在的包**：

- 当前模块是普通文件（`is_package=False`）：当前包 = 模块名去掉最后一段；
- 当前模块是 `__init__.py`（`is_package=True`）：**当前包就是模块名自己**。

| 当前文件 | 模块名 | is_package | 当前包 | `.x` 指向 |
|---|---|---|---|---|
| `flask/app.py` | `flask.app` | False | `flask` | `flask.x` |
| `flask/cli.py` | `flask.cli` | False | `flask` | `flask.x` |
| `flask/json/__init__.py` | `flask.json` | True | `flask.json` | `flask.json.x` |
| `flask/json/provider.py` | `flask.json.provider` | False | `flask.json` | `flask.json.x` |

层级：

- `.`：当前包（0 次再上跳）；
- `..`：当前包的上一级包（再上跳 1 次）；
- 例：`module_name="pkg.sub.mod"`（非包），当前包 `pkg.sub`，`from ..common import helper`
  → 上一级 `pkg` + `common` = `pkg.common`，绑定 `helper -> pkg.common / helper`。

### 3.4 `from x import *` 到底导入什么，为什么先跳过

常见误解：`from x import *` 会把 `x` 下所有子模块都解析出来？**不是。**

它复制的是 **`x` 模块命名空间里公开的名字**：

- 若 `x` 定义了 `__all__ = ["f", "C"]`，只导入 `__all__` 里的名字；
- 若没有 `__all__`，导入 `x` 模块中不以 `_` 开头的名字：
  - `x` 自己 `def`/`class` 的名字；
  - `x` 通过 import 重导出进来的名字；
  - 模块级变量；
  - 已经被 `x` 加载并挂到包属性上的子模块等；
- 包的 `__init__.py` 里如果没导入某个子模块，`from package import *` 默认也不会自动把该子目录所有文件都带进来；
- `__all__` 可以是运行时计算的，模块还可通过 `__getattr__` 提供动态属性；多个 `*` 导入还会按出现顺序覆盖同名变量；
- 在函数里写 `import *` 在 Python 3 本身就非法（SyntaxError）。

所以在静态索引里，「直接把 `x` 下所有定义都展开」并不可靠：会误导入非公开名字、重导出、动态属性，
或者漏掉/错算 `__all__` 覆盖。flask 中实际没有 `import *`（全仓扫描结果为空），
因此 D4 第一版明确跳过它和 `from __future__ import ...`，在 `decisions.md` / `limitations.md` 记录；
如果后续统计发现某个仓库大量使用，可以只支持「字面量 `__all__` + 模块定义表」的简单静态展开。

## 4. 与本项目的关系

- `src/indexing/name_index.py`：
  - `module_name_from_path`：路径按 `root` 转模块名，`__init__.py` 去掉 `__init__`；
  - `parse_imports`：把 import 语句变成 `ImportBinding`；
  - `build_name_index`：汇总 `module -> functions/classes/imports`。
- D4 任务 3 `call_graph_builder` 用这张表解析同文件调用；
- D5 跨文件解析会用 `ImportBinding` 找目标模块的定义。

## 5. 跨领域关联

- 主知识点：本篇
- 相关：[绝对导入与相对导入](03-absolute-vs-relative-imports.md)
- 相关：[tree-sitter Python 常见节点](../01-basics/02-python-cst-node-types.md)

## 6. 自测题

1. `flask`、`flask.app`、`flask.json` 哪个是包、哪个是模块？为什么说包本身也是模块？
2. `import collections.abc` 后当前文件里能直接用 `abc` 吗？`import collections.abc as cabc` 呢？
3. `from a import b as c` 的 `local_name`、`target_module`、`target_symbol` 分别是什么？
4. `flask/json/__init__.py` 和 `flask/json/provider.py` 里的 `from .x import y` 分别解析成什么绝对模块？
5. 为什么 `from x import *` 不能简单等价于「把 x 目录下所有函数/类都导入」？

## 7. 常见误区 / 面试追问

- 误以为 `import a.b` 绑定了 `a.b` 这个本地名——实际只绑定 `a`。
- 误以为包和模块互斥——包是能包含子模块的特殊模块。
- 误以为 `from . import cli` 一定指向子模块——也可能指向包 `__init__.py` 里的属性；需查两者。
- 误以为 `__init__.py` 的模块名是 `flask.__init__`——实际是 `flask`。
- 误以为 `from x import *` 会递归导入所有子模块——不会，它只复制模块命名空间里公开的名字。
