# codebase-agent 20 天执行计划

**周期**：2026-12-18（D1）～ 2027-01-06（D20）  
**架构文档**：[README.md](./README.md)（v1.2）  
**当前进度**：D4 已完成并提交（`5b71e08`）：调用点提取 + `name_index.py` + `call_graph_builder.py` 同文件解析；30 passed；flask `src` 24 个 `.py` 产出 845 条调用记录（same_file=125），抽 20 条人工标注 precision=1.00（20/20）；`data/d4_call_edges.jsonl` 已生成（gitignore）。八股与 LeetCode 押后集中做。下一步进入 D5（跨文件解析 + 覆盖率 + M1）。

---

## 执行约定

- **【手敲】**：核心逻辑自己写，我讲思路、审查、给提示，不直接代写。
- **【半手敲】**：自己写骨架，我补样板或 review。
- **【辅助】**：配置、样板、测试数据、文档可由我直接完成。
- **【验收】**：当天必须跑出命令结果或留下数字/文件。
- 每天顺序：**主任务 → 验收 → 八股 → LeetCode ×2 → commit + 日志 → 找我复盘拷打**。
- 日志统一写 `docs/daily-log/dayX.md`；commit 格式 `Dx: 主题`。
- 落后 1 天用缓冲日（D8 / D11 / D18 / D20）补；落后超过 2 天找我重排。**M1–M4 里程碑不能跳过**。

---

## 阶段 0 · 环境与风控（D1）

### D1 · 2026-12-18（周五）· 环境收口 + 模型接入

1. **【可选】配置 Docker 免 sudo**：`sudo usermod -aG docker $USER`，重开 WSL 终端后验证 `docker ps`。不想改也可以，后续所有 `docker` / `docker compose` 命令加 `sudo` 即可；加组的目的是避免每次输入密码，以及减少容器挂载文件变成 root 属主的问题。
2. **【半手敲】补全 `docker-compose.yml`**：加入 Neo4j / Qdrant / Redis；全部设置 `mem_limit`（建议 MySQL 320m、Neo4j 640m、Qdrant 192m、Redis 48m）；Neo4j 限 heap 256m、pagecache 128m；加 volume 与 healthcheck。
3. **【辅助】补依赖**：`pymysql`（MySQL 驱动）、`langchain-openai`（`ChatOpenAI`，调用 opencodego 并做结构化输出）、`sentence-transformers`（本地 Embedding）、`pytest`（测试）；`uv sync` 后跑 import 冒烟。
4. **【半手敲】配置 provider（写入 `.env.example` 与 `docs/decisions.md`）**：
   - LLM：opencodego OpenAI 兼容 API，环境变量 `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL`。
   - Embedding：本地 `paraphrase-multilingual-MiniLM-L12-v2`（384 维）；记录模型缓存路径；若内存吃紧，记录降级方案。
5. **【辅助】克隆基准仓库**：`flask` 到 `repos/flask`，加入 `.gitignore`。
6. **【手敲】验证最小闭环**：
   - 起 MySQL，Python `SELECT 1`。
   - 调一次 opencodego LLM（普通对话 + 结构化输出各一次）。
   - 加载本地 Embedding，编码一句中文和一段英文代码，记录耗时、维度。
7. **【八股】** MySQL 索引：B+ 树、聚簇/二级索引、回表、覆盖索引、最左前缀。
8. **【LeetCode】** 2 题（建议：两数之和、有效的括号）。
9. **【收尾】** 首次 `git commit`，写日志。

**验收**：Docker/MySQL 连通；LLM 返回正常；Embedding 返回 384 维；`decisions.md` 写明选型与验证结果。

---

## 阶段 1 · 指纹 + AST（D2–D5）

### D2 · 2026-12-19（周六）· scanner + 指纹表 + 增量 diff

1. **【手敲】`src/indexing/scanner.py`**：递归扫描 `.py`；跳过 `.git`、`.venv`、`venv`、`__pycache__`、`node_modules`；返回 `path / size_bytes / mtime / sha256`；SHA-256 分块读取。
2. **【手敲】`src/storage/mysql.py`**：连接封装 + `files` 表 DDL（含 `status`、`error_message`）。
3. **【手敲】`src/indexing/fingerprint_store.py`**：算 `added / changed / deleted`；状态流转：成功 `indexed`、失败 `failed`；删除先标 `deleted`，清理完成后再删记录；`failed` 下次重试。
4. **【手敲】`src/indexing/run.py` 骨架**：`--repo` 参数；先跑「扫描 → diff → 更新指纹 → 打印三类数量」。
5. **【验收】** 连续跑两次：第二次 diff=0；`touch` 文件后 diff 仍为 0；改 1 个文件后 diff=1；制造解析失败后状态为 `failed` 且下次仍会重试。

**八股**：ACID、事务特性、隔离性问题。  
**LeetCode**：2 题。  
**收尾**：commit + 日志。

---

### D3 · 2026-12-20（周日）· tree-sitter 解析函数元信息

1. **【手敲】写最简 tree-sitter 示例**：打印 CST 根节点与 `function_definition` 范围。
2. **【手敲】`src/indexing/ast_parser.py`**：遍历 CST，用栈维护当前函数；提取 `name`、`qualified_name`（含 `Class.method`）、`file_path`、`start_line`、`end_line`、参数、docstring。
3. **【手敲】`tests/test_parser.py`**：至少 4 个基础 case（普通函数、嵌套函数、类方法、语法错误容忍）。
4. **【验收】** 解析 `flask`，人工抽查 20 个函数的名称与起止行，记录准确率。

**八股**：索引失效场景。  
**LeetCode**：2 题。  
**收尾**：commit + 日志。

---

### D4 · 2026-12-21（周一）· 调用点提取 + 名称索引 + 同文件调用

1. **【手敲】提取 call 节点**：取被调表达式表面文本（`foo` / `self.bar` / `mod.fn`），产出 `(caller, callee_raw, file, line)`；过滤内置函数与自调用。
2. **【手敲】`src/indexing/name_index.py`**：`module → defs` 索引；登记函数/类；解析 `import x as y` 与 `from a import b as c` 别名。
3. **【手敲】`src/indexing/call_graph_builder.py`**：先解析同文件调用，输出统一三元组 JSONL 到 `data/`（gitignore）。
4. **【手敲】精度标注**：抽 20 条人工标注，算 precision，把误判原因写入 `docs/decisions.md`。
5. **【验收】** 同文件调用 precision 有数字；能说明过滤规则与漏检原因。

**八股**：事务隔离级别、脏读/不可重复读/幻读。  
**LeetCode**：2 题。  
**收尾**：commit + 日志。

---

### D5 · 2026-12-22（周二）· 跨文件解析 + M1

1. **【手敲】跨文件解析**：只处理 `from m import f; f()` 与 `import m; m.f()`；其余记入 unresolved。
2. **【手敲】统计**：`resolved / total` 覆盖率；输出 unresolved 原因分布；统计结果写 `data/index_stats.json`。
3. **【验收 · M1】** 对 `flask` 生成函数表 + 调用三元组 JSONL；脚本能按函数名查调用者与被调用者；记录 precision 与覆盖率。
4. **【半手敲】更新 `docs/decisions.md`**：解析范围、指标口径、limitations。
5. **【辅助】代码审查**：检查 `indexing/` 依赖方向。

**八股**：MVCC（隐藏字段、undo log、ReadView）。  
**LeetCode**：2 题。  
**收尾**：commit + 日志 + 阶段复盘。

---

## 阶段 2 · Neo4j + 图检索（D6–D8）

### D6 · 2026-12-23（周三）· Neo4j 入库与增量安全写入

1. **【半手敲】启动 Neo4j**：`docker compose up -d neo4j`，确认内存配置与 bolt 端口。
2. **【手敲】`src/storage/neo4j.py`**：driver 封装、参数化 Cypher 执行。
3. **【手敲】图模型与约束**：`File` / `Function` / `DEFINES` / `CALLS {line}`；建唯一约束。
4. **【手敲】写入逻辑（重点）**：
   - 节点用 `MERGE` + `SET` 更新，不能整文件删除重建，否则其他文件指向该函数的 `CALLS` 边会丢失。
   - 只删除变更文件作为 caller 的 `CALLS` 出边，再重建。
   - 对比旧/新函数集合，对已删除函数 `DETACH DELETE`。
   - `UNWIND` 分批 500。
5. **【验收】** 查节点/边数；用 Cypher 查 3 个函数调用关系；重复索引同一仓库 2 次节点/边数不增长；模拟修改被调用函数所在文件后，未变更文件指向它的 `CALLS` 边仍存在。

**八股**：Redis 基础（数据结构、单线程模型、为什么快、过期策略）。  
**LeetCode**：2 题。  
**收尾**：commit + 日志。

---

### D7 · 2026-12-24（周四）· graph_search + 覆盖率

1. **【手敲】`src/services/graph_search.py`**：`find_callers`、`find_callees`、`find_call_chain(depth≤2)`；优先 `qualified_name`，否则返回多候选并带文件路径消歧；结果带 `file_path / symbol / start_line / end_line`。
2. **【手敲】上下文裁剪**：限制条数与代码行长度。
3. **【验收 · M2】** 命令行查 `flask` 函数「谁调用了 X」返回正确引用；输出覆盖率与规模数字。
4. **【手敲】`docs/limitations.md` 初稿**：动态调用、别名链、相对导入、同名冲突等。

**八股**：RR 与间隙锁、幻读解决、`SELECT ... FOR UPDATE`。  
**LeetCode**：2 题。  
**收尾**：commit + 日志。

---

### D8 · 2026-12-25（周五）· 图检索验证 + 缓冲

1. **【手敲】10 个关系型问题验证**：调用者、被调用者、2 跳调用链、修改影响面等；记录答对/答错。
2. **【半手敲】修前 3 个问题**：优先修解析/入库 bug，不硬编码样例。
3. **【手敲】图服务测试**：用 fake 数据或测试库验证查询逻辑。
4. **【辅助】更新 `docs/decisions.md`**。
5. **缓冲**：补 D1–D7 欠账；否则预读 Qdrant 文档。

**八股**：缓存三兄弟（穿透、击穿、雪崩）。  
**LeetCode**：2 题。  
**收尾**：commit + 日志。

---

## 阶段 3 · Qdrant + 向量检索（D9–D11）

### D9 · 2026-12-26（周六）· Qdrant 入库 + 分块

1. **【半手敲】启动 Qdrant**：`docker compose up -d qdrant`，验证 6333 / 6334。
2. **【手敲】`src/storage/qdrant.py`**：client 封装、collection 创建/维度检查、按 `file_path` 删除、批量 upsert。
3. **【手敲】`src/indexing/vector_indexer.py`**：
   - 以函数为块；>60 行滑窗（窗口 40、重叠 10），`chunk_index` 递增。
   - 索引文本 = `qualified_name + 参数签名 + docstring + 函数体`。
   - 确定性 point ID：`uuid5(repo + file_path + symbol + chunk_index)`。
   - payload：`file_path / symbol / qualified_name / start_line / end_line / chunk_index`。
   - 写入前按 `file_path` 清理旧 point。
4. **【验收】** 对 `flask` 建索引；抽查 3 个 payload；重复索引后 point 数不增长。

**八股**：Redis RDB vs AOF、混合持久化、fork 与写时复制。  
**LeetCode**：2 题。  
**收尾**：commit + 日志。

---

### D10 · 2026-12-27（周日）· vector_search + 检索指标

1. **【手敲】`src/services/vector_search.py`**：query 向量化 → Qdrant top-k → 统一结果结构（score + payload）。
2. **【手敲】12 条中文 query 测试集**：内容型问题，人工标注正确文件+函数。
3. **【手敲】指标脚本**：算 hit@1、hit@3、MRR；对比 2 组 `chunk_size / top_k`，结果写 `docs/benchmark.md`。
4. **【验收 · M3】** 给出 hit@1 / hit@3 / MRR 基线；记录中问英码的实际效果与问题。

**八股**：缓存一致性（删缓存/更新 DB 顺序、延迟双删、binlog 订阅）。  
**LeetCode**：2 题。  
**收尾**：commit + 日志。

---

### D11 · 2026-12-28（周一）· 三路对比 + 缓冲

1. **【半手敲】三路对比脚本**：关键词 / 图 / 向量对同一批 query 的命中与耗时，输出表格。
2. **【半手敲】确认混合策略**：第一版保持「路由选一路」，RRF / 双路召回归入 future work。
3. **【辅助】整理踩坑清单**：维度不匹配、collection 命名、分块边界、版本 key。
4. **【手敲】补 D8–D10 欠账**；检查阶段 1–3 验收项。

**八股**：复习 MySQL 索引/事务 + Redis 持久化/缓存，整理 10 个自问自答。  
**LeetCode**：2 题。  
**收尾**：commit + 日志。

---

## 阶段 4 · LangGraph 编排（D12–D14）

### D12 · 2026-12-29（周二）· State + 两节点图

1. **【手敲】`src/graph/state.py`**：按 README 定义 `AgentState`；理解普通字段 vs reducer。
2. **【手敲】`src/graph/builder.py`**：最小两节点图跑通 `invoke`。
3. **【手敲】踩坑验证**：不放 reducer 观察结果被覆盖，再修正。
4. **【辅助】画 State 流转图**（mermaid），标出每个节点读写字段。
5. **【手敲】单测**：fake LLM 验证图编译与流转。

**八股**：`EXPLAIN` 关键列（type、key、rows、Extra）。  
**LeetCode**：2 题。  
**收尾**：commit + 日志。

---

### D13 · 2026-12-30（周三）· router + 条件边 + 结构化模型

1. **【手敲】`src/graph/nodes/router.py`**：LLM 结构化输出 `content | relation`；关键词规则兜底。
2. **【手敲】条件边分流**：`content → vector_search`、`relation → graph_search`；节点只调 `services/`。
3. **【手敲】`src/models/schemas.py`**：`Citation`、`Answer`、`AskRequest`、`AskResponse`；校验行号范围。
4. **【验收】** 20 条 query 路由准确率 ≥ 80%，错误 case 记入 `decisions.md`。
5. **【辅助】LLM provider 抽象**：真实 provider + fake provider。

**八股 · 项目 ①**：为什么用 LangGraph；State reducer；条件边如何表达。  
**LeetCode**：2 题。  
**收尾**：commit + 日志。

---

### D14 · 2026-12-31（周四）· generator + 引用护栏 + CLI 端到端

1. **【手敲】`src/graph/nodes/generator.py`**：拼上下文、调 LLM、结构化输出 `Answer`；失败重试 1 次。
2. **【手敲】引用护栏**：citations 必须在本次候选集合内；置信度规则落地。
3. **【手敲】`src/cli.py`**：`python -m src.cli "问题" --top-k 5`，输出答案、引用、route、耗时。
4. **【验收 · M4】** 9 条端到端样例测试，修 top3 问题；记录通过率与典型失败原因。
5. **【辅助】整理项目 ② 问答卡**：引用幻觉、低置信度策略、结构化输出失败处理。

**八股 · 项目 ②**：引用护栏、confidence 规则、结构化输出失败处理。  
**LeetCode**：2 题。  
**收尾**：commit + 日志。

---

## 阶段 5 · 服务化（D15–D18）

### D15 · 2027-01-01（周五，元旦，轻量）· FastAPI 骨架

1. **【手敲】`src/config.py`**：Pydantic Settings 读取 `.env`。
2. **【手敲】`src/main.py`**：FastAPI app；实现 `/health`（MySQL/Neo4j/Qdrant，Redis 下一阶段补）与 `/stats` 骨架。
3. **【验收】** `uvicorn src.main:app` 启动，`/docs`、`/health`、`/stats` 返回 200。
4. **【辅助】6 张面试卡**：依赖注入、Pydantic 校验、后台任务、异常处理、健康检查、配置管理。
5. **休息**：元旦减量，晚上只做轻复习。

**八股**：轻量复习 Cache-Aside 与缓存一致性。  
**LeetCode**：1 题。  
**收尾**：commit + 日志。

---

### D16 · 2027-01-02（周六）· /ask + /index + Redis 缓存

1. **【手敲】`POST /ask`**：接 LangGraph；响应 `answer / citations / route / cached / latency_ms`。
2. **【手敲】`POST /index` + `GET /index/{task_id}`**：`BackgroundTasks` 触发索引；进程内任务字典 + 锁；返回 `task_id`。
3. **【手敲】Redis 缓存**：key = `sha256(query + top_k + embedding_model + llm_model + prompt_version + index_version)`；TTL 1h；`nocache` 开关；只存最终答案与引用。
4. **【手敲】`index_version`**：索引成功后递增（Redis 或 MySQL，写明选择）。
5. **【验收】** 同问题第二次 `cached=true` 且延迟下降；重索引后旧缓存不命中；异常请求返回清晰错误码。

**八股**：Cache-Aside、缓存一致性与版本化 key。  
**LeetCode**：2 题。  
**收尾**：commit + 日志。

---

### D17 · 2027-01-03（周日）· Streamlit + 全量/增量 + benchmark

1. **【辅助+手敲】`src/app.py`**：Streamlit 页面；调 FastAPI；展示答案、可展开 citations、cached、耗时。
2. **【手敲】全量 + 增量端到端**：改 1 个文件只报 1 条变更；删除 1 个文件后三处存储清理正确。
3. **【手敲】benchmark 脚本**：P50/P95（同问题重复 + 不同问题，区分缓存命中/未命中）；填入 `docs/benchmark.md` 与 README。
4. **【半手敲】README 收口**：快速启动、架构图、指标数字、limitations、demo 步骤。

**八股**：全链路串讲（MySQL→Redis→Neo4j→Qdrant→LangGraph→FastAPI）。  
**LeetCode**：2 题。  
**收尾**：commit + `git tag v0.1` + 日志。

---

### D18 · 2027-01-04（周一）· 测试补全 + limitations + 缓冲

1. **【手敲】`tests/test_parser.py` ≥8 个 case**：普通、嵌套、类方法、装饰器、类型注解、语法错误、空文件、异步函数。
2. **【手敲】补 `test_fingerprint.py` / `test_services.py` / `test_api.py`**；`pytest` 全绿。
3. **【辅助】`docs/limitations.md` 定稿**：限制、影响、规避方式、未来工作。
4. **【验收】** 测试全绿；确认 `.env`、API Key、大文件、`.venv` 未进 git。
5. **缓冲**：补欠账、修 bug。

**八股**：复习高频 20 问，抽 5 问自测。  
**LeetCode**：2 题。  
**收尾**：commit + 日志。

---

## 阶段 6 · 收尾发布（D19–D20）

### D19 · 2027-01-05（周二）· 简历 + 面试卡 + 模拟面试

1. **【手敲+辅助】简历 3 条项目描述**：每条含「做了什么 + 技术栈 + 量化结果」，数字全部来自 benchmark。
2. **【辅助】20 张 Q&A 面试卡**：架构取舍、增量索引、tree-sitter、Neo4j 图模型、Qdrant/Embedding、LangGraph、Redis 缓存、引用护栏、指标口径、limitations。
3. **【手敲】模拟面试录音**：3 分钟项目介绍 + 5 分钟深挖；回听找卡壳点。
4. **【半手敲】补缺口**：卡壳点补进面试卡；README 更新最终版。
5. **【验收】** 不看稿讲满 10 分钟；每个数字能说清来源与口径。

**八股**：面试卡串讲。  
**LeetCode**：2 题。  
**收尾**：commit + 日志。

---

### D20 · 2027-01-06（周三）· Demo 录制 + 发布 + 复盘

1. **【辅助】录 demo 视频**：30–90 秒；展示 `/docs`、Streamlit 提问、引用展开、缓存命中耗时、增量索引。
2. **【半手敲】GitHub 公开**：清理 README 占位符、确认无 secrets、打 `v1.0` tag；验证新机器按 README 三步可跑。
3. **【辅助】补欠账**：未完成验收项优先补齐。
4. **【手敲】`docs/retrospective.md`**：做得好、踩坑、重做会改什么、下一项目方向。
5. **【面谈】规划第二个项目**：技术栈互补方向；本项目完全收口后启动。

**八股**：总复习（MySQL + Redis + 项目八股）。  
**LeetCode**：2 题。  
**收尾**：commit + `git tag v1.0` + 日志。

---

## 里程碑

| 里程碑 | 日期 | 标志 |
|---|---|---|
| M0 环境就绪 | D1 | MySQL 可连、LLM/Embedding 调通、compose 四件套可启停 |
| M1 索引核心 | D5 | 指纹增量 diff 正确、同文件 precision、调用关系可查 |
| M2 图检索 | D8 | Neo4j 增量安全写入、覆盖率数字、能回答「谁调用了 X」 |
| M3 向量检索 | D11 | Qdrant 入库、hit@1/3/MRR 基线、三路对比表 |
| M4 端到端 CLI | D14 | LangGraph 三节点跑通、路由准确率 ≥80%、9 条样例通过 |
| M5 服务化 | D17 | FastAPI + Streamlit + Redis、benchmark、README 收口 |
| M6 发布 | D20 | 测试全绿、demo 视频、GitHub 公开、简历与面试卡 |
