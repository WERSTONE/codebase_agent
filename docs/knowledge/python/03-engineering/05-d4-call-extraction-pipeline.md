# D4 从调用点到调用边：总体拆解、所需 Python 语法与易错点

> 领域/分类：`python / 03-engineering` ｜ 来源问题：2026-12-21 ｜ 难度：入门 ｜ 状态：待复习
> 前置知识：[tree-sitter Python 常见节点](../01-basics/02-python-cst-node-types.md)

## 1. 我当时的问题

- 原问题：D4 看起来内容很多，不清楚“提取 call 节点”“name_index”“call_graph_builder”
  各自解决什么问题、为什么要拆成三步；Python 语法也有点生疏，需要知道写的时候会用到什么。
- 为什么问它（项目场景）：D4 要产出同文件调用边 JSONL，量出 precision，为 D5 跨文件解析和
  D6 Neo4j 入库打基础。

## 2. 一句话结论

D4 是三层清晰的小问题，不要混在一起看：

1. **调用点提取（语法层）**：找出“哪个函数里、哪一行、写了什么被调表达式”，
   得到 `(caller, callee_raw, file, line)`；此时还不知道 `callee_raw` 指向哪个函数。
2. **名称索引（符号层）**：整理“每个模块里有哪些函数/类定义、import 把哪个别名绑定到什么”。
3. **同文件调用解析（决策层）**：拿调用点去查名称索引，决定它是否能解析成某个同文件函数；
   能就输出 `caller -> callee` 的边，不能就记 unresolved 原因。最后写 JSONL 并抽样算 precision。

## 3. 原理展开

### 3.1 先看一个小目标

给定源码：

```python
def helper():
    pass

def run():
    helper()       # line 5
    print("hi")    # line 6
    run()          # line 7
```

D4 希望得到：

- 调用点：`run` 在 `sample.py:5` 调用了 `helper`；`run` 在 `sample.py:6` 调用了 `print`；
  `run` 在 `sample.py:7` 调用了 `run`。
- 过滤后：`print` 是内置函数 → 过滤；`run()` 是自调用 → 过滤。
- 同文件解析后：只有 `(caller=run, callee=helper, file=sample.py, line=5)` 成为一条同文件调用边。
- precision 抽样就是检查“这条边对应源码里真实存在、且 caller/callee 判断正确的调用”。

### 3.2 三个子任务分别负责什么

| 子任务 | 输入 | 输出 | 不负责什么 |
|---|---|---|---|
| 1. 提取 call 节点 | 源码 bytes + 当前函数栈 | `(caller, callee_raw, file, line)` 列表 | 不判断 `helper` 定义在哪、是不是别名 |
| 2. `name_index.py` | 各文件的函数/类/import 解析结果 | `module → defs`、`module → import 别名表` | 不做调用判断，不写数据库 |
| 3. `call_graph_builder.py` | 调用点 + 名称索引 | 解析后的边记录 JSONL、统计计数 | D4 不写 Neo4j，只输出文件 |

所以顺序建议是：
先做任务 1 并用小样例单测；再做任务 2 的索引结构与 import 解析；最后在任务 3 把两者拼起来。

### 3.3 调用点提取的关键判断

对每个 `call` 节点：

1. 它是否位于某个函数的 `body` 里？如果在模块顶层、类体、装饰器、默认参数里 → 不属于任何函数，
   不算调用边（可记统计，但不要乱认 caller）。
2. 当前最内层函数是谁？嵌套函数里的调用归属最内层，不要靠行号范围反推。
3. `callee_raw` 取 `call.child_by_field_name("function")` 的文本并 decode；
   复杂形态（`foo().bar()`、`items[0]()`）先安全跳过/记 unresolved。
4. 行号取 `call.start_point.row + 1`，与 D3 的 1-based 行号一致。
5. 过滤规则：
   - **内置函数**：裸调用名在 `builtins` 里，例如 `print`、`len`、`isinstance`；
     但用户可能自己定义同名函数，建议结合同文件定义表判断，避免误删。
   - **自调用**：在 `foo` 内调用 `foo`（递归），或在方法 `C.m` 内调用 `self.m` / `cls.m`。
     规则要固定并写进 `docs/decisions.md`，因为它影响总调用点数和 precision 样本。

### 3.4 名称索引（name_index）要建什么

至少两张表：

1. **定义表**：`module_name -> {qualified_name: SymbolInfo}`（或分开存函数/类）。
   同时能按短名查到候选，例如同文件里 `helper` -> `helper`，类方法 `Demo.helper`。
   flask 里文件如 `src/flask/app.py`，模块名应为 `flask.app`（注意 `src/` 布局），
   建议 module 名推导方式支持传入包根，别写死。
2. **import 别名表**：`module_name -> {local_name: ImportBinding}`：
   - `import x as y` → 本地 `y` 指向模块 `x`
   - `from a import b as c` → 本地 `c` 指向 `(module=a, symbol=b)`
   - `from .globals import g` → 相对导入，需要记录相对层级和当前包上下文，D5 再完整解析

D4 同文件解析主要用定义表；import 表先建好并单测，供 D5 跨文件解析使用。
函数内局部 import、`if TYPE_CHECKING:` 内 import 可以先记录为限制，不要今天陷进去。

### 3.5 同文件解析的判定表

先分清两个名字，很多混淆来自这里：

- `callee_raw`：任务 1 从 `call` 节点的 `function` 字段拿到的**源码表面文本**，例如 `helper`、`self.helper`、`A.m`、`mod.fn`；它只是“调用写成了什么”，不是真正的函数。
- `callee`：任务 3 查完名称索引后得到的**目标函数 qualified_name**，例如 `helper`、`A.helper`；解析不到时是 `None`。

所以不是 `callee` 有很多种，而是 `callee_raw` 的写法有很多种，查表方式不同：

| `callee_raw` 形态 | D4 同文件处理 | 说明 |
|---|---|---|
| `helper` | 查同文件定义；唯一匹配才解析 | 同名冲突、嵌套作用域不确定时记 unresolved |
| `Demo.helper` | 按 `qualified_name` 精确匹配 | 同文件类方法 |
| `self.helper` | 查当前类下 `helper` 方法 | 需要知道当前 `class` |
| `cls.helper` | 同上（classmethod 场景） | 需要知道当前 `class` |
| `obj.helper` | unresolved | 没有类型推导，不知道 `obj` 是什么 |
| `mod.fn` | unresolved（跨文件） | 留给 D5 用 import 表解析 |
| `foo().bar()` / `items[0]()` | unresolved | 复杂表达式 |

为什么 `obj.method()` 说“不知道 `obj` 是什么类型”：

```python
class A:
    def method(self):
        pass

class B:
    def method(self):
        pass

def run(obj):
    obj.method()
```

`run(obj)` 的 `obj` 是运行时才传进来的参数：可能传 `A()`，也可能传 `B()`，甚至任何有 `method` 方法的对象。
tree-sitter 只看到源码文本 `obj.method`，不执行代码，也不做类型推导，所以无法知道这里的 `obj` 指向 `A.method` 还是 `B.method`，
只能记为 unresolved。`self.helper()` 能解析，是因为方法第一个参数约定叫 `self`，我们按约定把 `self` 视为当前类实例；
这不是完整的类型推导。

常见漏检原因（验收时要能说清）：无类型推导、继承来的方法、`super().m()`、装饰器包装、
`getattr`/动态调用、别名链、动态 import、相对导入、语法错误、同名冲突。

### 3.5.1 `obj.method()` 能实现静态解析吗？需要怎么做

能，但 tree-sitter 只给语法树，不够；需要额外做**类型/变量环境分析**。分层次：

| 层次 | 能处理的情况 | 需要的数据 |
|---|---|---|
| 当前 D4 | 只靠语法约定：`self.m`、`cls.m`、`A.m`、裸名查表 | 函数/类/import 表 |
| 简单局部推理 | `obj = A()` 后立刻 `obj.method()`；参数有注解 `obj: A` | 函数内变量名 → 类型集合 |
| 类属性/返回值推理 | `self.x = A()` 后 `self.x.method()`；`def make() -> A` 后 `obj = make(); obj.method()` | 类属性表、函数返回类型、跨函数/跨模块类型 |
| 分支/泛型/复杂类型 | `obj = A() if c else B()`、`list[A]`、`Optional[A]`、继承链/method 重写 | 控制流合并、MRO、泛型实例化 |
| 动态不可静态解析 | `getattr(obj, name)()`、`importlib`、参数完全无注解且调用方类型不定 | 静态分析无法保证 |

实现思路（如果真要做）：

1. 先做 **变量环境表**：每个函数/作用域记录 `变量名 -> 可能类型集合`；
2. 扫描赋值与注解：
   - `obj: A` 参数/变量注解 → 类型 `A`；
   - `obj = A()` → 类型 `A`；
   - `self.x = A()` → 类属性表里 `A.x -> A`；
   - `def make() -> A` → 返回值类型 `A`；
3. 解析类型名时用 D5 的模块/import 索引，把 `A` 定位到具体模块的 `A`；
4. 对 `obj.method()`：
   - 从变量环境里拿 `obj` 的类型集合；
   - 对每个类型查类方法表（含基类/MRO 与继承来的方法）；
   - 唯一命中 → `same_file`/解析到目标；
   - 多个类型都可能 → 输出多条候选边，标 `inferred_ambiguous`；
   - 没有类型信息 → 仍然 `unresolved_attribute`；
5. 评估代价：类型推断会引入**错误的边**，而错误边比漏边更危险（precision 下降）；
   变量可能被重新赋值、类型来自运行时、装饰器改变函数返回值，都会让推断失准。

工程上还有两条路：

- **借用现有静态分析器**：Pyright / mypy 的类型推断结果、`jedi`/`pycg` 的调用图分析；
- **运行时动态追踪**：在测试运行时用 `sys.setprofile` 或 `coverage.py` 记录真实调用；
  精度高但依赖可运行环境和测试覆盖，未执行分支仍然漏掉。

本项目 v1.2 明确把「不做类型推导」列为非目标：D4 只做同文件高 precision 基线，
后续根据实际 unresolved_attribute 占比再决定是否值得做「注解 + 直接构造赋值」的第一层简单推理。

### 3.6 JSONL 输出与统计

- JSONL = **每行一个 JSON 对象**（不是 JSON 数组），便于流式追加和逐行读取。
- 建议每条记录同时保留原始调用点与解析结果，例如包含：
  `caller`、`callee_raw`、`file`、`line`、`callee`（未解析为 `null`）、`resolution`。
  这样 D4 可以筛出 `resolution == "same_file"` 算 precision，D5 也能直接统计所有
  unresolved 调用点的原因分布，不会丢掉分母。
- 输出写到 `data/`（已在 `.gitignore`），并打印分阶段计数：
  原始 call 数、函数体外跳过数、内置过滤数、自调用过滤数、同文件解析数、unresolved 分类数。
- 去重规则要明确（例如按 `(caller, callee_raw, file, line)` 去重，或保留每次出现）。

### 3.7 精度标注怎么做

- 用固定随机种子从 `resolution == "same_file"` 的边中均匀抽 20 条，记录 seed 和抽样命令；
- 人工核对每条：源码行是否真有该调用、caller 是否是当前函数、callee 是否解析正确；
- `precision = 正确条数 / 20`；有歧义的样本单独记录原因，不要悄悄算对；
- 把 20 条样本、命中数、误判原因和过滤规则写入 `docs/decisions.md` 与当天日志。

### 3.8 D4 会用到的 Python 语法小抄

| 语法/用法 | 用途 | 小例子 |
|---|---|---|
| `bytes` 与 `str` | tree-sitter 的 `node.text` 是 bytes | `node.text.decode()`；样例源码 `src.encode("utf-8")` |
| `@dataclass` | 定义 `CallSite` / `FunctionInfo` 这类结构 | `@dataclass` 标在类上，类里写 `name: str` 等字段 |
| 类型注解 | 提高可读性、防拼错字段 | `list[FunctionInfo]`、`dict[str, list[str]]`、`str \| None` |
| `list` 栈操作 | 维护类/函数作用域 | `stack.append(name)`、`stack.pop()`、`stack[-1]` |
| `dict` 分组 | 建 `module -> defs` 索引 | `table.setdefault(module, []).append(symbol)` |
| `pathlib.Path` | 读文件、取相对路径/模块名 | `Path(p).read_bytes()`、`Path(p).relative_to(root)`、`.with_suffix("")` |
| `json.dumps` | 写 JSONL 每行 | `json.dumps(record, ensure_ascii=False)` |
| `random.Random(seed).sample` | 固定种子抽 20 条 | 保证 precision 抽样可复现 |
| `for ... in node.named_children` | 递归遍历 CST 子节点 | 递归时把 `stack` 作为参数传下去，不要每次新建 `[]` |
| 默认参数求值时机 | 解释为何 `def f(x=g())` 的 call 不算函数体 | 默认参数表达式在 `def` 执行时求值 |
| `self` / `cls` | 方法和类方法的第一个参数约定 | `def m(self)` / `@classmethod def m(cls)` |

常见 Python 易错点：

- 可变默认参数 / 递归中传 `stack=[]`：每次递归都新建空栈，导致作用域丢失；
- 把 `node.text` 当 `str` 直接用；
- 忘记 `child_by_field_name` 可能返回 `None`；
- 用 `if node.type == "function_definition" or "async..."` 这种恒真写法；
- 列表推导/生成器变量作用域、`None` 判空、`dict.get` 返回 `None` 等基础细节写的时候顺手查即可。

### 3.9 今天建议的推进节奏

1. 先用一个 10 行小样例打印 CST，确认 `call` / `function` / `attribute` 字段（已由知识文档记录）。
2. 实现 `CallSite` 与 `extract_calls`，写 4–6 个小 case：普通调用、`self.m()`、嵌套函数、
   装饰器/默认参数、内置/自调用过滤。
3. 实现 `name_index.py` 的定义表与 import 表，单测各种 import 形态和 flask `src/` 模块名。
4. 实现同文件解析与 JSONL 写出，跑 `repos/flask`，记录各阶段计数。
5. 固定种子抽 20 条人工标注，算 precision；把误判原因与过滤规则写入 `docs/decisions.md`。
6. 每完成一步立即更新 `docs/daily-log/day4.md`。

## 4. 与本项目的关系

- D4 当前任务：调用点提取、`name_index.py`、`call_graph_builder.py`、precision 标注。
- D5：复用 `name_index` 的 import 表做跨文件 `from m import f` / `import m; m.f()` 解析与覆盖率统计。
- D6：把本阶段输出的调用边写入 Neo4j `CALLS {line}`。
- D7：`graph_search` 查询调用者/被调用者依赖这些边。

## 5. 跨领域关联

- 节点类型详解：[tree-sitter Python 常见节点](../01-basics/02-python-cst-node-types.md)
- 前置工具用法：[tree-sitter 基本使用](03-tree-sitter-basic-usage.md)
- 导入语法背景：[绝对导入与相对导入](../02-mechanism/03-absolute-vs-relative-imports.md)

## 6. 自测题

1. 为什么“提取 call 节点”和“解析 callee 指向哪个函数”必须拆成两步？
2. `name_index` 里为什么需要同时存 `module -> defs` 和 import 别名表？
3. `self.helper()`、`obj.helper()`、`mod.helper()` 在 D4 分别应该怎么处理？
4. JSONL 为什么通常一行一个 JSON 对象？每条记录至少保留哪些字段才够 D5 统计覆盖率？
5. precision 抽样如果只挑看起来简单的边，会有什么问题？

## 7. 常见误区 / 面试追问

- 把 `call` 节点文本 `mod.fn` 直接当成函数定义名：它只是一个表面文本，需要 import/名称索引解析。
- 把模块顶层、装饰器、默认参数里的调用误算进某个函数。
- 过滤内置函数时连用户自定义的同名函数一起过滤掉。
- 只输出解析成功的边，丢掉 unresolved 调用点，导致后续覆盖率分母缺失。
- 用行号范围反推 caller，遇到嵌套函数、装饰器、类方法就会错。
