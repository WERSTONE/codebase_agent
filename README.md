# codebase-agent

> 代码库混合检索问答系统：索引 · 检索 · 编排 · 服务化

**版本**：v1.2（2026-12-17）  
**默认基准仓库**：flask（约 80 个 `.py` 文件） / scrapy（约 180 个 `.py` 文件）  
**配套计划**：[plan.md](./plan.md)

---

## 0. 一句话总览

给一个 Python 仓库路径，得到一套可以查询的索引；  
问一句自然语言，得到带文件、函数和行号引用的回答。

索引把代码翻译成三种表示（指纹 / 调用图 / 向量），查询把问题翻译成一次检索决策。  
**LangGraph 只负责查询决策与生成，不负责索引。**

---

## 1. 项目定位

### 1.1 要解决的问题

代码问答的难点不在于「让模型说话」，而在于问题天然分成两类，需要两种不同的检索方式：

| 问题类型 | 示例 | 需要的数据 | 检索路径 |
|---|---|---|---|
| 内容型 | `parse_url` 做了什么？它收到了哪些参数？ | 函数实现文本的语义相似 | 向量检索（Qdrant） |
| 关系型 | 谁调用了 `parse_url`？它的调用链有多深？ | 函数之间的调用边 | 图检索（Neo4j / Cypher） |
| 混合型 | 修改 `parse_url` 会影响哪些接口？ | 调用关系 + 函数语义 | 第一版路由选一路；两路融合列为后续工作 |

只用向量检索，语义能命中但讲不清调用链；只用图，结构清楚但没法按语义找实现。  
第一版不做「全都塞进去」，而是**路由选一路**：router 判断问题类型，条件边分流到 `vector_search` 或 `graph_search`，最后统一交给 generator。

### 1.2 目标

- **增量索引**：仓库只改 1 个文件时，只重新解析这个文件（SHA-256 指纹对比）。
- **混合检索**：向量检索负责内容型问题，调用图负责关系型问题，由路由节点分流。
- **可解释输出**：每条答案带 `citations`（文件、符号、起止行），引用必须来自本次检索结果。
- **端到端可演示**：Streamlit → FastAPI → LangGraph → 检索 → 生成，一条命令跑完整流程。
- **可量化**：给出调用提取 precision、CALLS 覆盖率、检索 hit@1/hit@3/MRR、路由准确率、端到端 P50/P95。

### 1.3 非目标

- 不做完整符号解析：不做类型推导、不做动态调用（`getattr` / `importlib` / 装饰器包装）。
- 不支持多语言：只解析 `.py`，其他文件忽略。
- 不做 IDE 插件、不做实时 LSP、不做增量子图可视化。
- 不训练、不微调模型：Embedding 与 LLM 都用现成能力，LoRA 只写进 future work。

---

## 2. 总体架构

系统由两条链路组成，二者只在「数据层」汇合：

- **离线索引链路**：扫描 → 指纹对比 → AST 解析 → 写调用图 / 写向量。
- **在线查询链路**：请求 → 缓存 → 路由 → 检索 → 生成 → 结构化输出。

索引离线跑，查询在线跑；两者互不阻塞，增量索引可以独立验证。

### 2.1 在线查询链路

![在线查询链路](docs/images/fig1.png)

### 2.2 离线索引链路

![离线索引链路](docs/images/fig2.png)

### 2.3 组件职责

| 组件 | 技术 | 职责 | 实现方式 |
|---|---|---|---|
| 前端 | Streamlit | 输入问题、展示答案与可展开引用、显示缓存与耗时；通过 HTTP 调 FastAPI | 辅助 |
| 接口层 | FastAPI | `/ask`、`/health`、`/index`、`/stats`；Pydantic 校验请求与响应 | 辅助 |
| 缓存 | Redis | 按 query 摘要缓存问答结果，TTL 1 小时；接口层负责读写，不进图 | 手敲 |
| 编排 | LangGraph | `StateGraph`：router → vector_search \| graph_search → generator；条件边分流 | 手敲 |
| 检索服务 | 纯 Python 函数 | 向量检索、图检索、上下文裁剪；CLI 与图节点共用 | 半手敲 |
| 生成 | LLM + Pydantic | 拼上下文、约束输出结构（answer + citations + confidence），失败重试 1 次 | 半手敲 |
| 索引 | Python 脚本 | scanner / 指纹表 / tree-sitter 解析 / 调用图 / 向量化，普通 Python 函数，不进图 | 核心手敲 |
| 存储 | MySQL / Neo4j / Qdrant / Redis | 分别存放文件指纹、调用图、代码向量、问答缓存 | 辅助封装 |

### 2.4 关键设计约定

- **缓存放在接口层，不放进 LangGraph**：缓存是请求级关注点，放接口层能覆盖重试与异常。
- **检索节点不写检索逻辑**：向量检索和图检索在 `services` 层各有一份实现，CLI、测试、节点三处复用。
- **增量判断不进图**：变更检测是索引前置步骤，用普通函数完成。
- **中间件分阶段启动**：MySQL（D2）→ Neo4j（D6）→ Qdrant（D9）→ Redis（D16）。
- **索引幂等**：同一文件重复索引不产生重复边或残留向量；变更文件先清理旧数据再写入；删除文件同步清理三处存储。
- **可测试**：LLM / Embedding 通过 provider 封装，单测使用 fake provider，不依赖真实 API。

### 2.5 模型与外部服务

| 能力 | 选型 | 配置项 |
|---|---|---|
| LLM | opencodego 的 OpenAI 兼容 API | `LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL` |
| Embedding | 本地 `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`（384 维） | `EMBEDDING_MODEL`、`EMBEDDING_DIM=384` |

- LangGraph 只负责编排，不提供 LLM 客户端；这里用 `langchain-openai` 的 `ChatOpenAI` 指向 opencodego 的 OpenAI 兼容接口，同时获得 `with_structured_output` 能力。
- Embedding 选多语言小模型，是为了支持「中文提问检索英文代码」；模型只在本地加载，不联网推理。
- 若 D1 实测内存吃紧，可降级为 `fastembed` + `BAAI/bge-small-zh-v1.5`（512 维，ONNX），但要在 `decisions.md` 记录跨语言召回的局限。
- opencodego 接口需在 D1 验证：普通对话和结构化输出（JSON / function calling）。若结构化输出不可用，则退化为 JSON 模式 + Pydantic 校验，并在 `decisions.md` 记录。

---

## 3. 离线索引链路

### 3.1 步骤与输入输出

| 步骤 | 模块 | 输入 → 输出 | 关键点 |
|---|---|---|---|
| 1 | `scanner.py` | 仓库路径 → 文件清单（path / size / mtime / sha256） | 递归 `.py`；跳过 `.git`、`.venv`、`venv`、`__pycache__`、`node_modules`；SHA-256 分块读取 |
| 2 | `fingerprint_store.py` | 清单 + MySQL 旧指纹 → 新增 / 变更 / 删除 | 只让变更文件往下走；删除文件同步清理图与向量 |
| 3 | `ast_parser.py` | 变更文件 → 函数元信息 + 调用点 | tree-sitter CST；函数上下文用栈维护 |
| 4 | `name_index.py` | 解析结果 → module→defs 索引、import 别名表 | 跨文件解析的地基；含 `Class.method` 全名 |
| 5 | `call_graph_builder.py` | 调用点 + 名称索引 → 解析后的调用边 | 同文件 + 直接 import；跳过动态调用 |
| 6 | `vector_indexer.py` | 函数文本 → 向量 → Qdrant point | 按函数切块（>60 行滑窗）；payload 带来源信息 |
| 7 | `run.py` | 以上全部 → 一条可复跑的入口 | 全量 / 增量两种模式，输出耗时与规模数字 |

### 3.2 增量判断：SHA-256 指纹

`mtime` 只能说明「文件被动过」，不能说明「内容变了」：`git checkout`、`cp`、`touch`、解压都会改 `mtime`；反过来，同样的 `mtime` 也可能已经是新内容。SHA-256 按内容比较，对几百个文件的仓库完全可接受。

```sql
CREATE TABLE files (
  id              BIGINT PRIMARY KEY AUTO_INCREMENT,
  path            VARCHAR(512) NOT NULL UNIQUE,
  sha256          CHAR(64)     NOT NULL,
  size_bytes      INT,
  mtime           DATETIME,
  last_indexed_at DATETIME     NULL,
  status          ENUM('indexed','failed','deleted') DEFAULT 'indexed',
  error_message   TEXT         NULL
);
```

状态流转：

- 新增文件：写入记录 → 解析/索引 → 成功标 `indexed`，失败标 `failed` 并写 `error_message`。
- 变更文件：`sha256` 不同则进入解析；先清理旧图/旧向量，再写入新数据，最后更新指纹与状态。
- 删除文件：扫描时发现库中活跃记录不在文件清单中 → 标记 `deleted` → 清理 Neo4j 与 Qdrant → 删除 MySQL 记录。若清理失败，下次扫描仍能看到 `deleted` 记录并重试。
- `failed` 文件下次扫描视为待重试，不因 `sha256` 相同而跳过。

### 3.3 调用图模型

```cypher
(:File     {path})
(:Function {qualified_name, name, file_path, start_line, end_line})
(:File)-[:DEFINES]->(:Function)
(:Function)-[:CALLS {line}]->(:Function)
```

约束：

```cypher
CREATE CONSTRAINT file_path IF NOT EXISTS
FOR (f:File) REQUIRE f.path IS UNIQUE;

CREATE CONSTRAINT function_qname IF NOT EXISTS
FOR (f:Function) REQUIRE f.qualified_name IS UNIQUE;
```

**解析分两步走：**

- **同文件**：遍历 CST 时用栈记录「当前函数」，遇到 call 节点取表面文本（`foo` / `self.bar` / `mod.fn`），产出 `(caller, callee, file, line)`，过滤内置函数与自调用。
- **跨文件**：先建 `module→defs` 名称索引并解析 import 别名，只解析两类形态：`from m import f; f()` 与 `import m; m.f()`。复杂场景（别名链、`getattr`、动态 import、装饰器包装、`*args` 转发）跳过并计入 unresolved。

**图写入必须支持增量且不能误删别人的边：**

- `File` / `Function` 节点用 `MERGE`，属性用 `SET` 更新；不要整文件 `DETACH DELETE` 后再重建，否则其他未变更文件指向该函数的 `CALLS` 边会被一起删掉且不会恢复。
- 只重写**变更文件作为 caller** 的出边：先删除该文件下所有 `Function` 的 `CALLS` 出边，再按新解析结果 `MERGE` 目标节点并创建边。
- 清理该文件已删除的函数：对比旧/新 `qualified_name` 集合，对不再存在的函数执行 `DETACH DELETE`（同时移除指向它的陈旧入边）。
- 删除整个文件：删除其 `File` 节点和该文件定义的所有 `Function` 节点。
- 批量写入用 `UNWIND` 分批 500。

查询示例：

```cypher
MATCH (caller:Function)-[:CALLS]->(callee:Function {name: $name})
RETURN caller.qualified_name, caller.file_path, caller.start_line;
```

### 3.4 向量化：分块、模型、payload

- **分块**：以函数为单位；函数体超过 60 行用滑动窗口（窗口 40 行、重叠 10 行），每块带 `file_path / symbol / qualified_name / start_line / end_line / chunk_index`。
- **索引文本增强**：拼接 `qualified_name + 参数签名 + docstring + 函数体`，不要只嵌入函数体。
- **模型**：本地 `paraphrase-multilingual-MiniLM-L12-v2`（384 维）。collection 维度必须等于模型维度；collection 名带模型版本和维度，例如 `code_chunks_multilingual_minilm_l12_384`。
- **确定性 point ID**：`uuid5(NAMESPACE_URL, f"{repo}:{file_path}:{symbol}:{chunk_index}")`。
- **清理**：文件重新索引前先按 payload 的 `file_path` 删除旧 point，避免函数变短或删除后残留脏向量。

### 3.5 失败处理

- MySQL 的指纹状态与图/向量写入不是跨库事务，采用「清理旧数据 → 写入新数据 → 更新指纹状态」的顺序；失败时保持 `failed` 或 `deleted`，下次重跑可自愈。
- 单个文件解析失败不阻塞其他文件。

---

## 4. 在线查询链路

### 4.1 一次请求的流程

1. 前端把问题 `POST` 到 `/ask`，Pydantic 校验 `query` 与 `top_k`。
2. 接口层按 key 查 Redis，命中直接返回（`cached=true`，响应带耗时）。
3. 未命中则进入 LangGraph：router 判断 `content` / `relation`（LLM 结构化输出，关键词规则兜底）。
4. 条件边把状态送到 `vector_search`（Qdrant top-k）或 `graph_search`（Cypher 1~2 跳）。
5. 检索结果写入 State 后进入 generator：拼上下文、调 LLM、按 Pydantic 结构输出 `answer + citations + confidence`。
6. 接口层校验 `citations` 必须来自本次候选集合，写入 Redis（TTL 1h），返回答案与分段耗时。

### 4.2 缓存 key

```text
sha256(query + top_k + embedding_model + llm_model + prompt_version + index_version)
```

- `index_version` 在每次索引成功后递增，避免重建索引后读到旧答案。
- 缓存只存最终答案与引用，不存中间 State，图结构变化不影响缓存格式。
- 不主动失效，靠 key 中的版本字段隔离。

### 4.3 AgentState

```python
class AgentState(TypedDict):
    query: str                                            # 原始问题
    query_type: Literal["content", "relation"]            # router 的判定
    vector_results: Annotated[list[dict], operator.add]   # 多路合并时用 reducer
    graph_results: list[dict]                             # 普通字段：后写覆盖
    answer: Answer | None
    citations: list[Citation]
    trace: dict                                           # 各节点耗时，接口层汇总
```

普通字段没有 reducer 时会被后写覆盖；只有需要「多路结果累加」的字段才加 `Annotated[list, operator.add]`。

### 4.4 router

router 只看问题文本，输出 `content` 或 `relation`：

- LLM 用结构化输出直接给枚举值；关键词规则兜底（出现「谁调用」「被谁调用」「调用链」「依赖」判为 `relation`）。
- 验收线：20 条 query 路由准确率 ≥ 80%，错误 case 记入 `decisions.md`。
- 错判后果：关系型问题走了向量，答案会缺少调用链证据，此时 `confidence` 必须标 `low`。
- 第一版单路选择；两路并行召回 + RRF 融合列入 future work。

### 4.5 generator 与引用约束

```python
class Citation(BaseModel):
    file_path: str
    symbol: str
    start_line: int
    end_line: int

class Answer(BaseModel):
    answer: str
    citations: list[Citation]
    confidence: Literal["high", "medium", "low"]
```

- 用结构化输出约束格式，校验失败重试 1 次；仍失败则返回低置信度 + 原始候选，不返回未校验文本。
- **引用护栏**：生成后逐个比对 citations 与本次检索候选集合，不在集合里的引用直接丢弃。
- **置信度规则**：检索命中且引用齐全 = `high`；引用不全或无结构证据 = `low`。
- **无 Key 兜底**：保留 extractive / mock 生成器用于本地测试，演示与指标以真实 LLM 为准。

---

## 5. 数据与存储设计

| 存储 | 存什么 | 关键设计 | 拿掉会怎样 |
|---|---|---|---|
| MySQL | 文件 → SHA-256 指纹、索引状态 | `files` 表 + `UNIQUE(path)`；事务保证状态一致 | 无法做增量判断，只能全量重建 |
| Neo4j | `File` / `Function` 节点与 `DEFINES` / `CALLS` 边 | UNIQUE 约束；`MERGE` 节点、按 caller 重写出边；只查 1~2 跳 | 关系型问题无法回答 |
| Qdrant | 代码块向量 + payload | collection 维度对齐模型；payload 带来源；按文件清理旧 point | 内容型问题只能靠关键词 |
| Redis | 问答结果缓存 | TTL 1h；key 带模型与索引版本；不存中间状态 | 系统仍能跑，只是每次重新检索与生成 |

不把调用边放 MySQL：多跳与路径查询用 Cypher 更直观；小规模下 SQL 递归 CTE 也能做，这是取舍不是绝对。

---

## 6. 工程结构

```text
codebase-agent/
├── docker-compose.yml            # mysql / neo4j / qdrant / redis，按阶段启用，限制内存
├── .env.example                  # 连接串、模型名、API Key 占位
├── pyproject.toml
├── plan.md                       # 20 天执行计划
├── README.md                     # 架构文档
├── src/
│   ├── config.py                 # Pydantic Settings 读取环境变量
│   ├── main.py                   # FastAPI 入口
│   ├── app.py                    # Streamlit 页面
│   ├── cli.py                    # 端到端命令行入口
│   ├── indexing/
│   │   ├── scanner.py                # 遍历 + SHA-256
│   │   ├── fingerprint_store.py      # MySQL 读写指纹
│   │   ├── ast_parser.py             # tree-sitter 解析
│   │   ├── name_index.py             # module→defs + import 别名
│   │   ├── call_graph_builder.py     # 调用边解析 → Neo4j
│   │   ├── vector_indexer.py         # 分块 → Embedding → Qdrant
│   │   └── run.py                    # 全量 / 增量入口
│   ├── graph/
│   │   ├── state.py                  # AgentState
│   │   ├── builder.py                # StateGraph 编译
│   │   └── nodes/{router,vector_search,graph_search,generator}.py
│   ├── services/                     # 可复用检索与模型封装
│   │   ├── vector_search.py
│   │   ├── graph_search.py
│   │   └── llm.py                    # LLM / Embedding provider
│   ├── storage/                      # mysql / neo4j / qdrant / redis 连接封装
│   └── models/schemas.py             # 请求、响应、Answer、Citation
├── tests/
│   ├── test_parser.py
│   ├── test_fingerprint.py
│   ├── test_services.py
│   └── test_api.py
└── docs/                             # 架构图、decisions、benchmark、limitations、daily-log
```

### 6.1 依赖方向

- `indexing → storage`；`graph → services → storage`；接口层 → `graph + services`；Streamlit → HTTP → FastAPI。
- `storage` 只做连接与读写，不 import 业务模块。
- `graph` 节点里不出现 SQL / Cypher / Qdrant 查询语句，也不自己实现检索逻辑。
- 同一能力在多处使用时（如「谁调用了 X」），收敛到 `services` 层的一个函数。

---

## 7. 接口与运行

### 7.1 接口

| 接口 | 作用 | 说明 |
|---|---|---|
| `POST /ask` | 问答 | 请求 `{query, top_k, nocache?}`；响应含 `answer`、`citations`、`route`、`cached`、`latency_ms` |
| `POST /index` | 触发索引 | 参数 `{repo_path}`；`BackgroundTasks` 异步执行，立即返回 `task_id` |
| `GET /index/{task_id}` | 查询索引任务状态 | 返回 `running / success / failed` 与统计信息 |
| `GET /stats` | 索引统计 | 文件数、函数数、边数、向量数、覆盖率、`index_version` |
| `GET /health` | 健康检查 | 检查四个中间件连通性与当前索引版本 |

> `/index` 的任务状态先放进程内字典（加锁），服务重启会丢失，只影响任务状态查询，不影响已落盘索引；写入 limitations。

### 7.2 请求与响应示例

```http
POST /ask
Content-Type: application/json

{"query": "谁调用了 parse_url？", "top_k": 5}
```

```json
{
  "answer": "parse_url 在 src/api.py:88 附近被 prepare_request 调用，另有 2 处调用点……",
  "citations": [
    {"file_path": "src/api.py", "symbol": "prepare_request",
     "start_line": 80, "end_line": 95}
  ],
  "route": "relation",
  "cached": false,
  "latency_ms": {"route": 310, "retrieval": 42, "generate": 2050}
}
```

### 7.3 启动方式

```bash
# 1) 起中间件（按阶段只起需要的；全量演示时四个都起）
docker compose up -d mysql neo4j qdrant redis

# 2) 建索引（首次全量；再次执行自动走增量）
python -m src.indexing.run --repo ./repos/flask

# 3) 起服务
uvicorn src.main:app --host 0.0.0.0 --port 8000
streamlit run src/app.py
```

---

## 8. 技术选型与取舍

| 问题 | 选型 | 备选 | 理由与代价 |
|---|---|---|---|
| 变更检测 | SHA-256 指纹 | mtime / 文件大小 | 内容变了才算变；代价是每次扫描读文件 |
| Python 解析 | tree-sitter | Python 自带 ast | 容忍语法错误、CST 带位置、适合增量；代价是要学节点类型 |
| 图存储 | Neo4j | MySQL + 递归 CTE | 多跳与路径查询表达直观；多一个容器 |
| 向量存储 | Qdrant | pgvector / FAISS | payload 过滤 + HNSW + 独立服务；多一个容器 |
| Embedding | paraphrase-multilingual-MiniLM-L12-v2（本地） | bge-small-zh-v1.5（ONNX） | 支持中问英码；本地模型吃内存，需控制并发服务 |
| LLM | opencodego OpenAI 兼容 API | 其他兼容 API | 不占本地推理内存；依赖外部 API 可用性 |
| 编排 | LangGraph | 手写 if/else | State 与条件边显式化，路由分支可画可讲；需学新抽象 |
| 缓存 | Redis | 进程内 dict | 跨进程、TTL / 淘汰策略齐全；多一个容器 |
| 前端 | Streamlit | 手写 HTML | 快速可演示；样式上限低 |

**三个已知风险与缓解**：

1. 路由错判 → 关键词兜底 + `confidence` 标低。
2. 静态解析漏掉动态调用 → 覆盖率指标 + limitations 清单。
3. 换 Embedding 模型导致维度不匹配 → collection 名带模型版本和维度，换模型即重建。

---

## 9. 验收指标与里程碑

| 指标 | 怎么算 | 目标 / 基线 |
|---|---|---|
| 同文件调用 precision | 抽 20 条样本人工标注，命中数 / 产出总数 | ≥ 0.85 |
| CALLS 覆盖率 | resolved 边数 / 总调用点（过滤内置函数与自调用后的用户代码调用点） | 先记录基线，直接 import 场景目标 ≥ 0.6 |
| 检索 hit@1 / hit@3 / MRR | 12 条中文 query，人工标注正确文件+函数；至少 2 组 chunk / k 对比 | 记录基线 |
| 路由准确率 | 20 条 query 分类结果 vs 人工标签 | ≥ 0.80 |
| 增量索引 | 仓库改 1 个文件后重跑 | 只报 1 条变更 |
| 端到端延迟 P50 / P95 | 10 个不同问题 + 同问题重复请求，区分缓存命中/未命中 | 记录基线 |
| 测试 | `tests/` 用例 | parser ≥ 8 个 case 全绿 + 指纹/服务/API 基础测试 |

| 阶段 | 天 | 交付物 |
|---|---|---|
| 阶段 0 · 环境与风控 | D1 | 中间件可启停；依赖冒烟；LLM/Embedding 调通 |
| 阶段 1 · 指纹 + AST | D2–D5 | 增量 diff 只报 1 条；同文件 precision；M1 可查调用关系 |
| 阶段 2 · Neo4j + 图检索 | D6–D8 | 调用图入库且增量安全；CALLS 覆盖率；M2 能回答「谁调用了 X」 |
| 阶段 3 · Qdrant + 向量 | D9–D11 | 向量入库；hit@1/3 基线；三路对比表 |
| 阶段 4 · LangGraph | D12–D14 | 三节点图、路由准确率 ≥ 80%；M4 端到端 CLI |
| 阶段 5 · 服务化 | D15–D18 | FastAPI + Streamlit + Redis；benchmark 表与 README |
| 阶段 6 · 收尾 | D19–D20 | 测试、limitations、简历、demo 录屏与发布 |

---

## 10. 边界与未来工作

### 10.1 当前版本做不到的事

- 只支持 Python；非 `.py` 文件不解析。
- 跨文件调用只覆盖直接 import 的两类写法；别名链、复杂相对导入、动态调用均会漏检。
- 混合型问题不并行召回：router 只能选一路，同时需要语义与关系时会丢一半信息。
- 不做类型推导与重载区分；同名符号靠 `qualified_name` 区分，模块级符号可能冲突。
- 图检索遇到同名函数需返回多候选并提示消歧，或 query 中带模块名。
- Embedding 质量是上限；本地小模型在中文问英文代码上需要实测基线，效果差时换模型重建 collection。
- LLM 依赖外部 API，接口不可用或限流时无法生成；测试用 fake provider 兜底。
- `/index` 任务状态仅进程内保存，重启丢失。
- 删除文件需显式清理图节点与向量点。
- 不做仓库隔离与权限控制（单仓库本地使用）。

### 10.2 下一步可以做什么

- 两路并行召回 + RRF 融合 + rerank。
- 多语言支持（tree-sitter 换语言包，难点在跨语言调用与符号解析）。
- 增量索引子图可视化。
- LoRA 微调输出风格（当前明确不做）。
- 多仓库、权限与索引隔离。

> 更完整的后 v1 产品化设想（多仓库、GitHub 订阅自动解析、多语言、仓库智析类产品化功能及决策清单）见 [docs/future-work.md](./docs/future-work.md)。主线 D1–D20 完成后再评估，不影响当前计划。
>
> 主线完成后的简历包装、岗位向（AI 应用 / 后端平台）打磨清单与计划覆盖情况见 [docs/resume-polish.md](./docs/resume-polish.md)。

---

## 11. 学习与文档维护约定（每日 AI 协作）

> 详细入口见根目录 `AGENTS.md`。每天新开会话时，让 AI 先读 `AGENTS.md`、`README.md`、`plan.md`、当天日志。

### 11.1 三类文档分工

| 目录 / 文件 | 记录什么 | 不该放什么 |
|---|---|---|
| `docs/daily-log/dayX.md` | 当天做了什么、验收命令与数字、问题、commit | 大段原理讲解 |
| `docs/decisions.md` | 项目选型与决策（选了什么、为什么、代价） | 通用教材知识 |
| `docs/knowledge/` | 我问过的**原理类问题**系统整理（底层机制、自测题） | 未问过的百科式内容、secrets |

### 11.2 AI 在会话中的义务

1. **会话开始**：核对 `plan.md` 当天任务与当前仓库状态，报告已完成 / 剩余任务。
2. **推进即记录**：每完成一项任务，立刻更新 `docs/daily-log/dayX.md` 的勾选状态、命令与数字，不攒到最后。
3. **问答即沉淀**：当我提出「为什么 / 原理 / 区别 / 底层实现」类问题时，回答后按
   `docs/knowledge/_TEMPLATE.md` 整理进 `docs/knowledge/<领域>/<分类>/` 文档
   （固定四类：`01-basics` 概念、`02-mechanism` 原理、`03-engineering` 实践、
   `04-troubleshooting` 排障），不按提问时间堆编号；并同步领域目录与知识索引；
   跨领域问题只写一份主文档，其余位置放要点和链接。
4. **收尾**：检查当天日志的「今日知识沉淀」「遇到的问题」「八股」「LeetCode」「commit」是否完整，
   并提示 commit（格式 `Dx: 主题`）。
5. **诚实**：未验证的内容标注「待验证」；不把推断写成事实；不泄漏 `.env` 与 API Key。

### 11.3 每日新会话提示词（可直接复用）

```text
先读 AGENTS.md、README.md、plan.md、docs/daily-log/ 最新一天和 docs/knowledge/README.md。
总结当前进度和今天剩余任务，然后按计划辅助我推进；
每完成一项及时更新当天日志；我问原理问题时整理进 docs/knowledge/ 并更新索引。
```

---

**完成标准**：能对着两张架构图讲清每个组件的输入、输出、失败模式；每个设计选择能说出理由和代价；每个数字能说清来源与口径。
