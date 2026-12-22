# 标题：AST / CST 是什么？tree-sitter 如何把 Python 源码变成可查询的树

> 领域/分类：`python / 01-basics` ｜ 来源问题：2026-12-20 ｜ 难度：入门 ｜ 状态：待复习
> 前置知识：无

## 1. 我当时的问题

- 原问题：D3 要"解析 Python 函数元信息"，不太理解 AST / CST / tree-sitter 分别是什么，
  为什么不用正则或 Python 自带的 `ast`，以及"用栈遍历树"是什么意思。
- 为什么问它（项目场景）：索引链路要把仓库源码变成函数清单（名称、起止行、参数、docstring），
  供后续调用图与向量化使用。

## 2. 一句话结论

解析器先把源码切成 token，再按语法规则把 token 组织成一棵树（CST）；
tree-sitter 是一个跨语言、**容忍语法错误**的增量解析库，输出的 CST 每个节点都带精确的起止行列；
本项目遍历 CST，借助一个"上下文栈"记录当前所在的类/函数，就能把 `def` 节点变成结构化的函数元信息。

## 3. 原理展开

### 3.1 为什么不能只用正则或字符串查找

源码里的 `def` 可能出现在：注释、字符串、多行字符串、装饰器参数、f-string 里；函数体还可能缩进嵌套。
正则无法可靠区分"真正的语法结构"和"恰好长得像代码的文本"，也拿不到准确的结束行。

### 3.2 词法分析 → 语法分析

1. **词法分析（lexer）**：把字符流切成 token。例：`def add(x): return x + 1`
   → `def`、`add`、`(`、`x`、`)`、`:`、`return`、`x`、`+`、`1`。
2. **语法分析（parser）**：按语言文法把 token 组合成树。
   每个节点有"类型"（`function_definition`、`identifier`、`parameters`…），父子关系表示语法结构。

### 3.3 AST vs CST

| | AST（抽象语法树） | CST（具体语法树 / 语法树） |
|---|---|---|
| 保留什么 | 语义结构，丢掉括号、逗号、换行、注释等"表面"信息 | 保留完整语法细节（标点、关键字、注释等） |
| 位置信息 | 有，但粒度/字段因实现而异 | 每个节点都有 `start_point` / `end_point`（字节行列） |
| 语法错误时 | Python 自带 `ast` 直接抛 `SyntaxError` | tree-sitter **总能返回一棵树**，错误处标 `ERROR` 节点，其余照常解析 |
| 本项目选谁 | 备选 | ✅ tree-sitter（README 技术选型表） |

选 tree-sitter 的理由：容忍语法错误、CST 带位置、适合增量；代价是要学节点类型和字段名。

### 3.4 tree-sitter 的核心对象（Python 绑定 0.27）

```python
from tree_sitter import Language, Parser
import tree_sitter_python

language = Language(tree_sitter_python.language())  # 语言文法
parser = Parser(language)                            # 解析器
tree = parser.parse(source_bytes)                    # 必须是 bytes，返回 Tree
root = tree.root_node                                # 通常是 module 节点
```

`Node` 常用属性/方法：

- `node.type`：节点类型字符串，如 `function_definition`
- `node.text`：该节点覆盖的源码，**是 bytes**
- `node.start_point` / `node.end_point`：`Point(row, column)`，**row/column 都从 0 开始**，column 是字节列
- `node.children`：所有子节点（含 `def` `(` 等 token）；`node.named_children`：只要具名节点
- `node.child_by_field_name("name")`：按字段名取子节点，取不到返回 `None`
- `node.parent`：父节点；`root.has_error`：整棵树是否含语法错误

行号换算：项目里行号 **1 起始、闭区间** → `start_line = start_point.row + 1`，`end_line = end_point.row + 1`。

### 3.5 tree-sitter-python 里和函数相关的结构

- `module`：根节点
- `class_definition`：类（`name`、`body` 字段）
- `function_definition`：函数（`async def` 也是这个类型，另有 `async` token），字段 `name`、`parameters`、`return_type`、`body`
- `decorated_definition`：装饰器包裹层，包含 `decorator` 和 `definition` 字段（值才是 `function_definition`/`class_definition`）。
  装饰器场景下 `function_definition` 的起点是 `def` 行，`decorated_definition` 的起点才是 `@` 行。
- 参数：`function_definition` 的 `parameters` 字段，`node.text` 形如 `b'(x, y=1)'`
- docstring：`body`（`block`）第一条 `expression_statement`，且其命名子节点是 `string`；
  字符串节点由 `string_start / string_content / string_end` 组成，可尝试 `ast.literal_eval` 去掉引号和前缀
- `lambda` 不是 `function_definition`，不纳入函数表

### 3.6 为什么遍历要用"栈"

树是嵌套的。要得到 `qualified_name`（`Class.method`、`outer.inner`），进入节点时把当前名字压栈，
离开时弹栈，栈里保存"祖先路径"：

```text
遇到 class_definition  → 名字入栈，递归子树，出栈
遇到 function_definition → 名字入栈，记录 qualified_name = ".".join(栈)，递归子树，出栈
```

例：`class Blueprint: def register(): def helper(): ...` 访问 `helper` 时栈为 `[Blueprint, register]`，
限定名为 `Blueprint.register.helper`；离开函数即弹栈，兄弟函数不会互相污染。

注意：`decorated_definition` 只是包裹层，**不要入栈**，只继续向下遍历即可。

一次遍历的栈轨迹示例（`class TestClass: def change(): ...` + `def outer(): def inner(): ...`）：

| 访问节点 | 动作 | 栈 | 得到的 qualified_name |
|---|---|---|---|
| `root(module)` | 递归 | `[]` | — |
| `class_definition TestClass` | 名字入栈 | `[TestClass]` | — |
| `function_definition change` | 记录后入栈 | `[TestClass, change]` | `TestClass.change` |
| `change` 结束 | 出栈 | `[TestClass]` | — |
| `TestClass` 结束 | 出栈 | `[]` | — |
| `function_definition outer` | 记录后入栈 | `[outer]` | `outer` |
| `function_definition inner` | 记录后入栈 | `[outer, inner]` | `outer.inner` |
| `inner` 结束 | 出栈 | `[outer]` | — |
| `outer` 结束 | 出栈 | `[]` | — |

关键点：**出栈必须发生在递归完子节点之后**；否则兄弟函数会带上别人的名字，
`r_add` 可能被错记成 `TestClass.r_add`。

### 3.6.1 `parse_file` 返回的列表里是什么

返回 `list[FunctionInfo]`，**每个 `function_definition` 一项**，顺序为源码中出现顺序（递归先序）。
每一项包含：`name`、`qualified_name`、`file_path`（调用方传入的相对路径原样回填）、
`start_line`、`end_line`、`parameters`（含括号原文）、`docstring`（已去掉引号，无则 `None`）。

例：

```python
class Greeter:
    def hello(self, name):
        """say hi"""
        return name

def outer():
    def inner():
        pass
    return inner
```

结果（按源码顺序）：

```text
FunctionInfo(name="hello", qualified_name="Greeter.hello", start_line=2, end_line=4,
             parameters="(self, name)", docstring="say hi", file_path=<入参>)
FunctionInfo(name="outer", qualified_name="outer", start_line=6, end_line=9,
             parameters="()", docstring=None, file_path=<入参>)
FunctionInfo(name="inner", qualified_name="outer.inner", start_line=7, end_line=8,
             parameters="()", docstring=None, file_path=<入参>)
```

注意：类本身不产生条目（只贡献 `qualified_name` 前缀）；装饰器、import、变量、module 不算函数；
同名的 `TestParent.__init__` 和 `Test.__init__` 会作为两项分别出现。

### 3.7 错误容忍

tree-sitter 解析语法错误文件时不抛异常：`root.has_error == True`，错误区域被包进 `ERROR` 节点，
其余合法结构仍然存在。因此 `ast_parser` 不应因语法错误整体失败，
遍历时对 `child_by_field_name(...)` 返回 `None` 的情况做判空跳过即可。

## 4. 与本项目的关系

- D3 `src/indexing/ast_parser.py`：`parse_file(file_path, source_bytes) -> list[FunctionInfo]`，
  产出的字段供 `run.py` 的 `process_file` 使用。
- D4 `name_index.py` / `call_graph_builder.py`：需要当前函数上下文与 `qualified_name` 解析调用边。
- D6 Neo4j `Function` 节点属性、D9 `vector_indexer` 的 payload/索引文本都复用这套字段。
- 已知边界：`lambda`、动态调用、别名链不解析；同名函数的跨文件唯一性留给 D4–D5 处理并写入 limitations。

## 5. 跨领域关联

- 主知识点：本篇
- 相关：`../../README.md`（架构文档第 3、8 节）

## 6. 自测题

1. AST 和 CST 的核心区别是什么？为什么本项目选 tree-sitter？
2. `node.start_point` 与项目行号怎么换算？为什么 `end_line` 直接 `+1` 就能作为闭区间？
3. 装饰器函数里，`decorated_definition` 和 `function_definition` 的起点行分别是什么？
4. 为什么遍历 CST 算 `qualified_name` 需要栈，而不是一个全局变量？
5. 遇到语法错误时 tree-sitter 和 `ast.parse` 分别会怎样？

## 7. 常见误区 / 面试追问

- 误把 `node.text` 当 `str`（实际是 `bytes`），或 `parse()` 传 `str`。
- 忘记 tree-sitter 行列 0 起始，直接把 `row` 当行号。
- 用 `node.children` 遍历把 `def`、`(` 等 token 也当语义节点，应优先用 `named_children` / 字段名。
- 认为 tree-sitter 会像编译器一样做语义分析（类型推导、解析 import）：它只做语法层，语义靠我们自己的 `name_index`。
