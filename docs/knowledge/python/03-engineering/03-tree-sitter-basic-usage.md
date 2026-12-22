# 标题：tree-sitter 怎么用：从字节到 CST、再到读取节点的五步

> 领域/分类：`python / 03-engineering` ｜ 来源问题：2026-12-20 ｜ 难度：入门 ｜ 状态：待复习
> 前置知识：[AST / CST 是什么？tree-sitter 如何把 Python 源码变成可查询的树](../01-basics/01-ast-cst-and-tree-sitter.md)

## 1. 我当时的问题

- 原问题：知道 AST/CST 的概念了，但不知道 tree-sitter 的代码到底怎么写；
  写了一个 `scripts/test_cst.py`，最后 `parser.parse(source_bytes)` 里的 `source_bytes` 不知道怎么来。
- 为什么问它（项目场景）：D3 要把 Python 源码解析成函数元信息。

## 2. 一句话结论

tree-sitter 只读取**文本字节**（`bytes`），不执行 Python，也不认识你已经在文件里定义好的类；
使用流程固定为：**准备 bytes → `Parser.parse()` 得到 Tree → 取 `root_node` → 递归遍历 `named_children` → 读取节点的 `type` / `text` / `child_by_field_name` / 行列**。

## 3. 原理展开（最小可运行步骤）

### 步骤 1：准备源码 bytes

两种来源，任选其一：

- 解析磁盘文件：`source_bytes = Path(__file__).read_bytes()`（或 `Path("xxx.py").read_bytes()`）
- 解析内存样例：把样例源码写进三引号字符串再 `.encode("utf-8")`

注意：直接写在 `.py` 文件里的 `class Foo:` 是**被 Python 解释器执行的代码**，不是解析器的输入；
要给解析器看源码文本，必须把文本放进字符串或从文件读取。

### 步骤 2：创建 Language 与 Parser（全局一次即可）

```python
import tree_sitter_python
from tree_sitter import Language, Parser

language = Language(tree_sitter_python.language())
parser = Parser(language)
```

Python 绑定 0.27 版本：`Language` 接收的是 `tree_sitter_python.language()` 返回的胶囊对象，
不要抄旧教程的 `Language(ptr, "python")`。

### 步骤 3：解析得到树与根节点

```python
tree = parser.parse(source_bytes)
root = tree.root_node          # 根节点 type 通常是 "module"
print(root.type, root.has_error)
print(str(root))               # 整棵树的 S 表达式，最直观的结构查看方式
```

### 步骤 4：递归遍历节点

只要想深入子树，就必须递归 `named_children`（方法在 `class_definition → block` 更深层里，
只遍历 `root.named_children` 会漏掉类方法）：

```python
def walk(node, depth=0):
    print("  " * depth + node.type)
    for child in node.named_children:
        walk(child, depth + 1)

walk(root)
```

### 步骤 5：读取需要的字段

| 目的 | 写法 |
|---|---|
| 节点类型 | `node.type` |
| 节点覆盖的源码 | `node.text.decode()`（`text` 是 bytes） |
| 按字段取子节点 | `node.child_by_field_name("name")`，取不到返回 `None`，要先判空 |
| 起止行（我们项目 1 起始闭区间） | `node.start_point.row + 1`、`node.end_point.row + 1` |
| 父链 | `node.parent` 循环向上 |

函数相关的字段在 `function_definition` 上：`name`、`parameters`、`body`；
装饰器函数外面还有一层 `decorated_definition`（含 `definition` 字段指向真正的 `function_definition`）。

### 语法错误时的样子

```python
src = b"def good():\n    pass\n\ndef broken(:\n    pass\n"
```

`root.has_error == True`，坏掉的位置会出现 `MISSING ")"` / `ERROR` 节点，但 `parse()` 不抛异常，
`good` 甚至 `broken` 的 `function_definition` 节点仍然可以拿到；因此遍历时要对字段为 `None` 判空。

## 4. 与本项目的关系

- `scripts/test_cst.py`：D3 任务 1 的最简练习，用自写样例验证 CST 形状。
- `src/indexing/ast_parser.py`：把上述五步封装成 `parse_file(file_path, source: bytes) -> list[FunctionInfo]`，
  递归时维护类/函数名栈得到 `qualified_name`。

## 5. 跨领域关联

- 主知识点：[AST / CST 概念](../01-basics/01-ast-cst-and-tree-sitter.md)
- 相关：`../../README.md`（架构文档第 3 节）

## 6. 自测题

1. `parser.parse()` 需要什么类型？为什么不能直接传 str？
2. 为什么只遍历 `root.named_children` 会漏掉类方法？该怎么遍历？
3. 怎样拿到一个函数节点的函数名、参数文本、起止行？
4. 遇到语法错误文件时，`parse()` 会抛异常吗？遍历时要注意什么？

## 7. 常见误区 / 面试追问

- 把「要解析的示例 Python 代码」直接写在脚本顶层，以为 tree-sitter 会去解析它（实际被 Python 执行了）。
- 忘记 `node.text` 是 bytes。
- 忘记 tree-sitter 行号从 0 开始。
- 只打印 `str(root)` 不遍历，或只遍历一层；方法藏在 `block` 里。
