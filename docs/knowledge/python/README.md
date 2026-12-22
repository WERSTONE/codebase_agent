# Python · 学习地图

> 对应目录：`docs/knowledge/python/` ｜ 最后更新：2026-12-20

## 这个领域在本项目中用在哪

本项目的索引、检索、服务和测试全部用 Python 3.11 实现。

## 分类与文档

### 01-basics · 基础概念

| 编号 | 文档 | 状态 |
|---|---|---|
| 01 | [AST / CST 是什么？tree-sitter 如何把 Python 源码变成可查询的树](01-basics/01-ast-cst-and-tree-sitter.md) | 待复习 |

### 02-mechanism · 底层原理

| 编号 | 文档 | 状态 |
|---|---|---|
| 01 | [python -m 与 sys.path：为什么直接运行文件找不到 src 包](02-mechanism/01-python-m-flag-and-sys-path.md) | 已掌握 |
| 02 | [配置加载时机与类属性求值：load_dotenv 放后面为何读到默认值](02-mechanism/02-env-loading-order-and-class-attribute-eval.md) | 已掌握 |
| 03 | [绝对导入与相对导入：from src... 和 from .scanner... 什么时候能用](02-mechanism/03-absolute-vs-relative-imports.md) | 待复习 |

### 03-engineering · 工程实践

| 编号 | 文档 | 状态 |
|---|---|---|
| 01 | [.env、环境变量与密钥管理](03-engineering/01-env-file-and-secrets.md) | 已掌握 |
| 02 | [直接依赖与传递依赖：没声明的 python-dotenv 为什么能 import](03-engineering/02-transitive-dependencies.md) | 已掌握 |
| 03 | [tree-sitter 怎么用：从字节到 CST、再到读取节点的五步](03-engineering/03-tree-sitter-basic-usage.md) | 待复习 |
| 04 | [没写过测试，pytest 入门：怎么给 parse_file 写 4 个基础 case](03-engineering/04-pytest-basics.md) | 待复习 |

### 04-troubleshooting · 排障与性能

| 编号 | 文档 | 状态 |
|---|---|---|
| 01 | [tree-sitter 的 node.text 运行时能解码，Pylance 却提示「decode 不是 None 的已知属性」](04-troubleshooting/01-tree-sitter-node-text-optional.md) | 待复习 |

## 推荐阅读顺序

1. `01-basics/01-ast-cst-and-tree-sitter.md`
2. `02-mechanism/01-python-m-flag-and-sys-path.md`
3. `02-mechanism/02-env-loading-order-and-class-attribute-eval.md`
4. `02-mechanism/03-absolute-vs-relative-imports.md`
5. `03-engineering/01-env-file-and-secrets.md`
6. `03-engineering/02-transitive-dependencies.md`
7. `03-engineering/03-tree-sitter-basic-usage.md`
8. `03-engineering/04-pytest-basics.md`
9. `04-troubleshooting/01-tree-sitter-node-text-optional.md`

## 跨领域关联

- `../llm/README.md`：LLM 与 Embedding 配置项
