# tree-sitter Python 里常见节点有哪些？D3/D4 到底在树里找什么

> 领域/分类：`python / 01-basics` ｜ 来源问题：2026-12-21 ｜ 难度：入门 ｜ 状态：待复习
> 前置知识：[AST / CST 是什么？tree-sitter 如何把 Python 源码变成可查询的树](01-ast-cst-and-tree-sitter.md)

## 1. 我当时的问题

- 原问题：写 D3 时对 tree-sitter 一知半解，看到 `identifier`、`attribute`、`call` 这些节点名很模糊；
  不知道 Python CST 里到底有哪些常用节点、它们之间怎么嵌套，也不知道 D4 的“提取 call 节点”该从哪里看。
- 为什么问它（项目场景）：D4 要从函数体里找出所有调用点，得到
  `(caller, callee_raw, file, line)`，再结合名称索引解析成调用边。

## 2. 一句话结论

tree-sitter 把源码变成一棵**带类型、带行列、带字段名**的树：
函数是 `function_definition`，一次调用是 `call` 节点，`call` 的 `function` 字段是被调表达式
（可能是 `identifier` 或 `attribute`），参数在 `arguments` 字段；
D4 就是递归找函数体里的 `call`，读取 `function` 字段的文本作为 `callee_raw`。

## 3. 原理展开

### 3.1 先看真实结构：把树打印出来

用下面这段源码（`parser.parse(src.encode())`）：

```python
import os
import collections.abc as cabc
from datetime import timedelta as td
from .globals import g as gg

@decorator(factory())
class Demo(Base):
    value = make()

    def method(self, x=make_default()):
        self.helper()
        foo()
        mod.fn()
        return x

def outer():
    def inner():
        foo()
    foo()
```

`str(tree.root_node)` 会打印类似 S 表达式：

```text
(module
  (import_statement name: (dotted_name (identifier)))
  (import_statement name: (aliased_import name: (dotted_name (identifier) (identifier)) alias: (identifier)))
  (import_from_statement module_name: (dotted_name (identifier))
    name: (aliased_import name: (dotted_name (identifier)) alias: (identifier)))
  (import_from_statement module_name: (relative_import (import_prefix) (dotted_name (identifier)))
    name: (aliased_import name: (dotted_name (identifier)) alias: (identifier)))
  (decorated_definition
    (decorator (call function: (identifier) arguments: (argument_list
      (call function: (identifier) arguments: (argument_list)))))
    definition: (class_definition name: (identifier)
      superclasses: (argument_list (identifier))
      body: (block
        (expression_statement (assignment left: (identifier)
          right: (call function: (identifier) arguments: (argument_list))))
        (function_definition name: (identifier)
          parameters: (parameters
            (identifier)
            (default_parameter name: (identifier)
              value: (call function: (identifier) arguments: (argument_list))))
          body: (block
            (expression_statement (call
              function: (attribute object: (identifier) attribute: (identifier))
              arguments: (argument_list)))
            (expression_statement (call function: (identifier) arguments: (argument_list)))
            (expression_statement (call
              function: (attribute object: (identifier) attribute: (identifier))
              arguments: (argument_list)))
            (return_statement (identifier)))))))
  (function_definition name: (identifier)
    parameters: (parameters)
    body: (block
      (function_definition name: (identifier)
        parameters: (parameters)
        body: (block
          (expression_statement (call function: (identifier) arguments: (argument_list)))))
      (expression_statement (call function: (identifier) arguments: (argument_list)))
      (return_statement (identifier)))))
```

读法：括号里第一项是**节点类型**，`字段名:` 是**字段名**，嵌套表示父子关系。
`named_children` 会跳过 `(`、`)`、`:` 等匿名符号，只保留上面这些有语义的节点。

### 3.2 D3/D4 会用到的节点类型

| 节点类型 | 含义 / 例子 | 常用字段 |
|---|---|---|
| `module` | 整个文件的根节点 | — |
| `class_definition` | `class A(Base): ...` | `name`、`superclasses`、`body` |
| `function_definition` | `def f(...): ...`（`async def` 也是它） | `name`、`parameters`、`body`、`return_type` |
| `decorated_definition` | 带 `@decorator` 的定义外层包裹 | `definition`（真正的类/函数定义） |
| `block` | 缩进代码块 | 多个语句子节点 |
| `expression_statement` | 单独一行表达式语句 `foo()` | 内部包着 `call` 等 |
| `call` | 一次函数/方法调用 `foo(a, b)` | `function`、`arguments` |
| `identifier` | 标识符名字 `foo`、`self`、`x` | — |
| `attribute` | 属性访问 `self.helper`、`mod.fn`、`a.b.c` | `object`、`attribute` |
| `argument_list` | 调用实参列表 `(a, b)` | 多个参数节点 |
| `default_parameter` | 默认参数 `x=make_default()` | `name`、`value` |
| `import_statement` | `import os` / `import a.b as c` | `name` |
| `import_from_statement` | `from a import b as c` | `module_name`、`name` |
| `future_import_statement` | `from __future__ import annotations`（Python 文法单独节点类型） | `name` |
| `aliased_import` | `import x as y` / `from a import b as c` 中的 `x as y` | `name`、`alias` |
| `dotted_name` | 点分名字 `collections.abc` | 子 `identifier` |
| `relative_import` | 相对导入 `.globals` / `..ctx` | `import_prefix`、`dotted_name` |

注意：节点类型不是 Python 概念，而是 tree-sitter Python 文法定义的“语法种类”；
不同语言节点名不同，所以只能针对 Python 文法使用这些名字。

### 3.3 `call` 节点的几种形态

`call` 节点的 `function` 字段就是“被调用的东西”：

| 源码 | `function` 字段节点 | `node.text`（bytes） |
|---|---|---|
| `foo()` | `identifier` | `b"foo"` |
| `self.helper()` | `attribute`，object=`self`，attribute=`helper` | `b"self.helper"` |
| `mod.fn()` | `attribute`，object=`mod`，attribute=`fn` | `b"mod.fn"` |
| `a.b.c()` | 嵌套 `attribute` | `b"a.b.c"` |
| `foo().bar()` | `call` 里面再套 `call` | `b"foo().bar"` |
| `items[0]()` | `subscript` | `b"items[0]"` |
| `(lambda: 1)()` | `parenthesized_expression` | `b"(lambda: 1)"` |

D4 先只处理 `identifier` 和简单 `attribute`，其余复杂形态安全跳过或记为 unresolved。
读取方式：

- `func_node = call_node.child_by_field_name("function")`，可能为 `None`，要判空；
- `func_node.text` 是 `bytes | None`，要 `.decode()`；
- 行号用 `call_node.start_point.row + 1`（tree-sitter 从 0 开始，项目行号从 1 开始）。

### 3.4 哪些 `call` 不应该算到当前函数头上

同一个 `call` 节点出现在树的不同位置，语义不同：

1. **装饰器**：`@decorator(factory())` 在 `decorated_definition → decorator → call`，
   定义函数/类时就执行，不是函数体内部调用。
2. **默认参数**：`def f(x=make_default())` 的 `call` 在 `function_definition → parameters → default_parameter`，
   也发生在定义时，不是 `f` 的函数体。
3. **类体**：`class Demo: value = make()` 的 `call` 在 `class_definition → body`，
   不属于任何函数。
4. **模块顶层**：文件顶层的 `main()` 不在函数内，caller 不是函数。
5. **函数体**：只有 `function_definition → body` 内部的 `call` 才属于该函数；
   嵌套函数里的调用属于最内层函数。

因此遍历时要维护“当前函数/类作用域栈”，并且**进入 `function_definition` 时先不要急着把函数设为当前 caller**：
参数列表、默认参数、返回类型先在旧上下文里遍历，只有进入 `body` 时才把当前函数设为 caller。
`decorated_definition` 本身只是包裹层，不要把它当成函数。

### 3.5 import 节点在树里长什么样

| 源码 | 树结构要点 |
|---|---|
| `import os` | `import_statement name: dotted_name(identifier)` |
| `import x as y` | `import_statement name: aliased_import(name=..., alias=identifier)` |
| `import a.b` | `import_statement name: dotted_name(identifier, identifier)` |
| `import a.b as ab` | `aliased_import(name=dotted_name(a,b), alias=ab)` |
| `from a import b` | `import_from_statement module_name=dotted_name(a), name=dotted_name(b)` |
| `from a import b as c` | `import_from_statement module_name=dotted_name(a), name=aliased_import(name=b, alias=c)` |
| `from .globals import g as gg` | `module_name=relative_import(import_prefix='.', dotted_name(globals))`，`name=aliased_import(...)` |

Python 语义上容易记混的点：

- `import a.b` 只把顶层名 `a` 绑定到当前模块；访问子模块要写 `a.b.f()`；
- `import a.b as ab` 把 `ab` 绑定到模块 `a.b`；
- `from a import b as c` 把本地名 `c` 绑定到 `a.b`（`a` 这个模块名本身不绑定）；
- `from .x import y` 是相对导入，`x` 是相对当前包的子模块，需要包上下文才能算出绝对模块名。

### 3.5.1 判断节点类型用 `node.type`，不要用 `child_by_field_name`

常见错误是：

```python
if node.child_by_field_name("name") == "import_statement":   # 错
```

`child_by_field_name("name")` 返回的是 **Node 或 None**，不是节点类型字符串；
判断种类必须用 `node.type == "import_statement"`、`child.type == "dotted_name"`。

另外两个容易混淆的结构细节：

- `import_statement` 可有多个并列子节点（`import os, sys as system`），
  `child_by_field_name("name")` 只会取到第一个，要遍历 `named_children`；
- `from ... import ...` 的 `named_children` 第一个是 `module_name` 节点，后面的才是导入项；
- `import_from_statement` 是模块顶层节点，和 `import_statement` 是兄弟关系，不是它的子节点；
- `from __future__ import annotations` 的节点类型是 `future_import_statement`。

### 3.6 字段名 vs 子节点顺序

不要用“第 0 个孩子就是名字”这种写法。CST 中可能存在匿名 token（`def`、`(` 等）
或语法细节变化，应该优先用：

- `node.child_by_field_name("name")`
- `node.child_by_field_name("function")`
- `node.child_by_field_name("arguments")`
- `node.child_by_field_name("object")` / `child_by_field_name("attribute")`
- `node.child_by_field_name("module_name")`

字段取不到时返回 `None`，所以每个字段使用前都要判空。
`named_children` 用于递归遍历子结构；字段名用于取某个具体子节点，两者配合使用。

## 4. 与本项目的关系

- D3 `src/indexing/ast_parser.py`：`function_definition` / `class_definition` + 栈得到
  `FunctionInfo`（名称、限定名、起止行、参数、docstring）。
- D4 调用点提取：遍历函数 `body` 中的 `call`，读取 `function` 字段得到 `callee_raw`；
  `decorated_definition`、`parameters` 中的 call 不能误算。
- D4 `name_index.py`：`import_statement` / `import_from_statement` / `aliased_import` /
  `relative_import` 是解析 import 别名的树结构来源。

## 5. 跨领域关联

- 前置：[AST / CST 是什么](01-ast-cst-and-tree-sitter.md)
- 工程实践：[D4 从调用点到调用边：总体拆解与易错点](../03-engineering/05-d4-call-extraction-pipeline.md)
- 排障：[node.text 的 Optional 类型提示](../04-troubleshooting/01-tree-sitter-node-text-optional.md)

## 6. 自测题

1. `foo(self.bar())` 里在 CST 中有几个 `call` 节点？各自的 `function` 字段是什么？
2. 为什么 `@decorator(factory())` 不能记为 `decorator` 函数内部的调用？
3. `def f(x=make())` 中的 `make()` 在树里的路径是什么？D4 应该把 caller 设成谁？
4. `from .globals import g as gg` 中 `module_name` 节点是什么类型？
5. `import a.b` 和 `import a.b as ab` 之后，本地可用的名字分别是什么？

## 7. 常见误区 / 面试追问

- 把 `call` 节点和“函数定义”混为一谈：`call` 只表示调用点，**不包含被调函数定义在哪**。
- 只处理 `identifier` 形态，导致 `self.helper()` 被漏掉；或直接对 `attribute` 文本做字符串处理，
  没区分 object 是 `self`、`mod` 还是普通变量。
- 把 `callee_raw` 当成已经解析好的函数名：`mod.fn` 要结合 import 才能知道是哪个模块。
- 用 `children` 递归会把标点 token 也扫进来，优先用 `named_children` 和字段名。
