# 标题：tree-sitter 的 `node.text` 运行时能解码，Pylance 却提示「decode 不是 None 的已知属性」

> 领域/分类：`python / 04-troubleshooting` ｜ 来源问题：2026-12-20 ｜ 难度：入门 ｜ 状态：待复习
> 前置知识：[tree-sitter 怎么用](../03-engineering/03-tree-sitter-basic-usage.md)

## 1. 我当时的问题

- 原问题：`ast_parser.py` 里运行完全正常，但 VS Code / Pylance 在 `node.text.decode()` 处报
  「“decode”不是“None”的已知属性」。
- 为什么问它（项目场景）：解析函数元信息时多次从节点取文本。

## 2. 一句话结论

tree-sitter 的类型存根里 `Node.text` 声明为 **`bytes | None`**（某些节点可能没有文本），
`None` 上没有 `.decode()`，所以静态类型检查器要求先判空；
运行时的普通源码节点通常返回 `bytes`，这只是类型声明层面的 `Optional`。

## 3. 原理展开

- 类型信息来自 `.venv/lib/python3.11/site-packages/tree_sitter/__init__.pyi`：
  `def text(self) -> bytes | None: ...`。
- Pylance / pyright 按存根做类型检查。写 `params_node.text.decode()` 时，
  `params_node.text` 的类型是 `bytes | None`，于是报「decode 不是 None 的属性」。
- **窄化（narrowing）只对稳定的局部变量可靠**：
  ```python
  if name_node is not None and name_node.text is not None:
      name = name_node.text.decode()   # 属性可能被重新求值，窄化可能不生效
  ```
  把 `.text` 先存进局部变量再判空，类型检查器才能确定它是 `bytes`：
  ```python
  text = name_node.text
  if text is not None:
      name = text.decode("utf-8")
  ```
- 没有字段兜底时也一样：`params_node` 可能为 `None`，要先处理节点本身，
  再处理 `.text` 的 `bytes | None`，最后才是 `.decode()`。

## 4. 与本项目的关系

- `src/indexing/ast_parser.py` 中所有 `.text.decode()` 都应按「节点判空 → text 存局部变量判空 → decode」
  三步写；`extract_docstring` 取 `string_node.text` 同理。

## 5. 跨领域关联

- 主知识点：[tree-sitter 怎么用](../03-engineering/03-tree-sitter-basic-usage.md)
- 相关：[AST / CST 概念](../01-basics/01-ast-cst-and-tree-sitter.md)

## 6. 自测题

1. 为什么运行时正常的 `node.text.decode()` 会被 Pylance 报错？
2. 为什么把 `node.text` 存到局部变量再 `if text is not None` 比反复访问 `node.text` 更容易通过类型检查？
3. `bytes | None` 和 `str | None` 上直接调用 `.decode()` / `.strip()` 分别会怎样？

## 7. 常见误区 / 面试追问

- 以为报错说明程序一定会在运行时崩溃；实际是类型声明保守（`Node.text` 可能为 None），
  但代码仍应真正判空，否则遇到无文本节点仍会 `AttributeError`。
- 只在 IDE 里忽略黄线而不加判空；后续遇到残缺语法节点可能真的返回 `None`。
