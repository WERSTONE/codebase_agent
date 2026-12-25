# 知识库（Knowledge）

> 本目录只沉淀**我在学习和做项目过程中真实问过的问题**及其背后的原理，
> 不抄教材、不堆百科；每篇都尽量回答清楚「为什么」，并结合本项目说明「用在哪」。

## 组织结构：领域 → 分类 → 文档（三层）

**不要按提问时间顺序堆 `1, 2, 3, 4`**。同一领域的知识按性质归入固定分类，
新问题归入对应分类，编号在分类内递增，保证目录稳定、可复习、可检索。

```text
docs/knowledge/
├── README.md                 # 总索引 + 规则 + 领域地图
├── _TEMPLATE.md              # 知识文档模板
├── _DOMAIN_TEMPLATE.md       # 领域目录（README）模板
├── docker/
│   ├── README.md             # 该领域学习地图：分类、文档列表、推荐顺序
│   ├── 01-basics/            # 基础概念
│   │   └── 01-image-and-layers.md
│   ├── 02-mechanism/         # 底层原理
│   ├── 03-engineering/       # 工程实践
│   └── 04-troubleshooting/   # 排障与性能
├── linux/ …
├── databases/mysql/ …
└── …
```

### 四个固定分类（每个领域通用）

| 目录 | 放什么 | 典型问题 |
|---|---|---|
| `01-basics/` | 基础概念、术语、最小可用示例 | 「镜像和容器有什么区别？」 |
| `02-mechanism/` | 底层原理、内核/执行流程/数据流 | 「容器为什么比虚拟机轻？」 |
| `03-engineering/` | 工程实践、配置写法、最佳实践 | 「compose 的 healthcheck 怎么写？」 |
| `04-troubleshooting/` | 排障、性能、常见故障与指标 | 「MySQL 容器为什么被 OOM kill？」 |

> 面试题不单独建分类：每篇文档末尾的「自测题 / 面试追问」就是面试复习入口。

### 归类与命名规则

1. 先判断问题的**核心**：是什么 → `01-basics`；为什么/怎么实现 → `02-mechanism`；
   怎么用/怎么写 → `03-engineering`；出问题/调优 → `04-troubleshooting`。
2. 文件名：`<分类>/<两位编号>-<英文短横线主题>.md`，标题用中文。
   例：`docker/02-mechanism/01-namespaces-and-cgroups.md`。
3. 一个问题横跨多个分类或多个领域时：**只写一份主文档**，放在最核心的分类/领域；
   其他位置只放要点和相对路径链接，不复制正文。
4. **领域首次写入时**才创建该领域的 `README.md`（按 `_DOMAIN_TEMPLATE.md`），
   列出分类目录、已有文档、推荐阅读顺序；不预先创建空文档。
5. 每新增/修改一篇文档：同步更新领域 `README.md`、本文件「知识点索引」、
   当天 `docs/daily-log/dayX.md` 的「今日知识沉淀」。
6. 不写 secrets；未验证的内容标注「待验证」。

## 知识地图（领域规划）

| 领域目录 | 主要覆盖内容 | 现有文档 |
|---|---|---|
| `linux/` | 进程/权限/文件系统/内存/网络基础 | 1 篇 |
| `docker/` | 镜像分层、namespace/cgroup、compose、volume、网络、健康检查 | 2 篇 |
| `databases/mysql/` | B+ 树索引、事务/隔离级别、MVCC、锁、日志、执行计划 | 暂无 |
| `databases/redis/` | 数据结构、单线程模型、过期淘汰、持久化、缓存问题 | 暂无 |
| `databases/neo4j/` | 图模型、Cypher、约束与索引、MERGE 语义 | 暂无 |
| `databases/qdrant/` | 向量、HNSW、payload 过滤、collection/维度 | 暂无 |
| `python/` | 解释器、GIL、内存模型、asyncio、类型注解、打包与虚拟环境 | 14 篇 |
| `git/` | 对象模型、分支、rebase/merge、忽略规则 | 2 篇 |
| `llm/` | Transformer 基础、Embedding、结构化输出、RAG、引用与评测 | 1 篇 |
| `architecture/` | 检索、图编排、缓存、API 设计、可观测性 | 暂无 |
| `ai-coding-agent/` | AGENTS.md、上下文加载、工具调用与协作约定 | 1 篇 |

## 知识点索引

| 日期 | 领域 | 分类 | 问题 | 文档 | 状态 |
|---|---|---|---|---|---|
| 2026-12-18 | ai-coding-agent | 基础概念 | AGENTS.md 是什么，coding agent 如何加载上下文文件？ | [01-agents-md-and-context-files.md](ai-coding-agent/01-basics/01-agents-md-and-context-files.md) | 已掌握 |
| 2026-12-18 | docker | 基础概念 | docker run 与 docker compose 是什么关系？ | [01-docker-run-vs-compose.md](docker/01-basics/01-docker-run-vs-compose.md) | 已掌握 |
| 2026-12-18 | python | 工程实践 | .env 文件与密钥怎么管理？python-dotenv / pydantic-settings | [01-env-file-and-secrets.md](python/03-engineering/01-env-file-and-secrets.md) | 已掌握 |
| 2026-12-18 | git | 基础概念 | git 提交身份与 GitHub 认证有什么区别？ | [01-identity-vs-authentication.md](git/01-basics/01-identity-vs-authentication.md) | 已掌握 |
| 2026-12-18 | llm | 工程实践 | sentence-transformers 模型需要手动下载吗？ | [01-local-embedding-download.md](llm/03-engineering/01-local-embedding-download.md) | 已掌握 |
| 2026-12-18 | docker | 工程实践 | WSL 用不了代理时如何给 Docker 换镜像源？临时/永久方式 | [01-registry-mirror-and-proxy.md](docker/03-engineering/01-registry-mirror-and-proxy.md) | 已掌握 |
| 2026-12-18 | git | 工程实践 | GitHub 无法直连时如何克隆仓库？ | [01-github-clone-mirror.md](git/03-engineering/01-github-clone-mirror.md) | 已掌握 |
| 2026-12-18 | linux | 排障与性能 | `code .` 后 WSL 卡死、感觉磁盘拉满，怎么排查？ | [01-wsl-memory-pressure-and-swap.md](linux/04-troubleshooting/01-wsl-memory-pressure-and-swap.md) | 待复习 |
| 2026-12-19 | python | 底层原理 | 为什么 `python -m src.indexing.run` 能跑，直接运行文件却 `ModuleNotFoundError: No module named 'src'`？ | [01-python-m-flag-and-sys-path.md](python/02-mechanism/01-python-m-flag-and-sys-path.md) | 已掌握 |
| 2026-12-19 | python | 工程实践 | pyproject.toml 里没写 python-dotenv，为什么 import 却能用？（直接依赖 vs 传递依赖） | [02-transitive-dependencies.md](python/03-engineering/02-transitive-dependencies.md) | 已掌握 |
| 2026-12-19 | python | 底层原理 | `.env` 路径解析、`load_dotenv()` 调用时机、类属性何时求值、getenv 是否需要预缓存 | [02-env-loading-order-and-class-attribute-eval.md](python/02-mechanism/02-env-loading-order-and-class-attribute-eval.md) | 已掌握 |
| 2026-12-20 | python | 基础概念 | AST / CST 是什么？tree-sitter 如何把 Python 源码变成可查询的树（节点、位置、栈遍历） | [01-ast-cst-and-tree-sitter.md](python/01-basics/01-ast-cst-and-tree-sitter.md) | 待复习 |
| 2026-12-20 | python | 工程实践 | tree-sitter 怎么用？从 bytes 到 CST 再到读取节点的最小步骤 | [03-tree-sitter-basic-usage.md](python/03-engineering/03-tree-sitter-basic-usage.md) | 待复习 |
| 2026-12-20 | python | 排障与性能 | tree-sitter 的 node.text 运行时能解码，Pylance 为何提示 decode 不是 None 的属性 | [01-tree-sitter-node-text-optional.md](python/04-troubleshooting/01-tree-sitter-node-text-optional.md) | 待复习 |
| 2026-12-20 | python | 工程实践 | 没写过测试：pytest 怎么发现用例、怎么给 parse_file 写 4 个基础 case | [04-pytest-basics.md](python/03-engineering/04-pytest-basics.md) | 待复习 |
| 2026-12-21 | python | 工程实践 | pytest 输出里的 66% 是什么？执行进度百分比不是通过率 | [04-pytest-basics.md](python/03-engineering/04-pytest-basics.md) | 已掌握 |
| 2026-12-21 | python | 工程实践 | 测试函数参数 `tmp_path` 为什么不用手动传？pytest fixture 注入机制 | [04-pytest-basics.md](python/03-engineering/04-pytest-basics.md) | 已掌握 |
| 2026-12-21 | python | 工程实践 | fixture 是什么？pytest 的测试资源工厂、依赖注入、yield 清理与作用域 | [04-pytest-basics.md](python/03-engineering/04-pytest-basics.md) | 待复习 |
| 2026-12-20 | python | 底层原理 | 绝对导入与相对导入：from src... 和 from .scanner... 什么时候能用 | [03-absolute-vs-relative-imports.md](python/02-mechanism/03-absolute-vs-relative-imports.md) | 待复习 |
| 2026-12-21 | python | 底层原理 | 模块、包与 import 绑定语义：多种 import 写法、相对导入、import * 为什么先跳过 | [04-module-package-and-import-binding.md](python/02-mechanism/04-module-package-and-import-binding.md) | 待复习 |
| 2026-12-21 | python | 基础概念 | tree-sitter Python 里常见节点有哪些？D3/D4 到底在树里找什么 | [02-python-cst-node-types.md](python/01-basics/02-python-cst-node-types.md) | 待复习 |
| 2026-12-21 | python | 工程实践 | D4 从调用点到调用边：总体拆解、所需 Python 语法与易错点 | [05-d4-call-extraction-pipeline.md](python/03-engineering/05-d4-call-extraction-pipeline.md) | 待复习 |
| 2026-12-21 | python | 工程实践 | `obj.method()` 能静态解析吗？类型推导的分层实现与代价 | [05-d4-call-extraction-pipeline.md](python/03-engineering/05-d4-call-extraction-pipeline.md) | 待复习 |
| 2026-12-21 | python | 排障与性能 | IDE 报「函数必须在所有代码路径上返回值」是什么问题？ | [02-function-must-return-on-all-paths.md](python/04-troubleshooting/02-function-must-return-on-all-paths.md) | 已掌握 |
| 2026-12-22 | python | 工程实践 | `list.sort()` 为什么返回 None？`sorted` / `sort` / `key` 与元组排序 | [06-sort-in-place-vs-sorted-and-key.md](python/03-engineering/06-sort-in-place-vs-sorted-and-key.md) | 已掌握 |

## 复习方式建议

- 先看领域 `README.md` 的推荐顺序，再按分类阅读；**同一领域的工程实践要建立在该领域基础概念与原理之上**。
- 每周末按索引抽查「自测题」，答不出的标记为待复习。
- 面试前优先复习「与本项目的关系」非空的条目。
- 文档之间用相对路径链接，例如 `../docker/02-mechanism/01-namespaces-and-cgroups.md`。
