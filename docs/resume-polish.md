# 简历包装与岗位向打磨清单（主线完成后使用）

> 状态：**不改变 D1–D20 主线任务**，用于主线收口后决定如何包装简历、做深度优化与准备面试。
> 对应主线：[plan.md](../plan.md) ｜ 指标：[benchmark.md](benchmark.md) ｜ 取舍：[decisions.md](decisions.md) ｜ 未来扩展：[future-work.md](future-work.md)

## 0. 使用原则

1. 先按 `plan.md` 完成 D1–D20，拿到真实功能、测试和数字，再回来做本清单；
2. 所有简历数字必须来自 `docs/benchmark.md`、`docs/decisions.md` 或可复跑的脚本，不编造 QPS；
3. 不要为了堆关键词引入 Kafka / K8s / 微服务；优先补“能讲清瓶颈和演进”的深度；
4. 区分两套叙述：AI 应用 / RAG / Agent 岗 与 后端 / 平台岗，代码同一套，简历与面试侧重点不同。

## 1. 主线计划覆盖情况总览

| 方向 | 关注点 | 计划是否覆盖 | 对应计划/文档 | 备注 |
|---|---|---|---|---|
| AI 应用 | 图 + 向量检索与 router 准确率 | ✅ 覆盖（单路路由） | D11 三路对比、D12–D14 router + 条件边、D10 检索指标 | README 明确第一版“路由选一路”，并行融合/RRF 在 future-work |
| AI 应用 | 引用护栏、confidence、结构化输出失败处理 | ✅ 覆盖 | D13 schemas/路由结构化输出、D14 generator + 引用护栏 + 失败重试 | 需在 D14 验收中确认低置信度与重试路径 |
| AI 应用 | hit@1 / hit@3 / MRR、端到端延迟 | ✅ 覆盖 | D10 检索指标（12 条 query、2 组参数）、D17 benchmark（P50/P95，区分缓存） | 数字写 `docs/benchmark.md`，D17 填 README |
| AI 应用 | prompt / 模型版本化与缓存 key | ✅ 覆盖 | D16 缓存 key 含 embedding_model / llm_model / prompt_version / index_version | 需明确 prompt_version 常量位置与变更规则 |
| AI 应用 | LLM 超时、限流、降级 | ⚠️ 部分覆盖 | D1 timeout 验证、D13 关键词规则兜底、D14 失败重试 1 次 + 低置信度 | 计划未含在线限流/熔断/并发信号量/超时降级链路，属后续打磨项 |
| AI 应用 | 评估集构建方法（自建 query、人工标注、口径） | ✅ 覆盖但规模较小 | D8 10 条关系问题、D10 12 条中文 query、D13 20 条路由 query、D10 人工标注 | 后续可扩充样本、固化评估脚本与标注表 |
| 后端/平台 | 增量索引状态机、幂等、失败重试 | ✅ 覆盖 | D2 added/changed/deleted/failed；D6 图增量安全写入；D9 向量清理/幂等；D17 全量/增量端到端 | 已有 D2/D3/D4 数字基础 |
| 后端/平台 | MySQL/Neo4j/Qdrant 一致性取舍 | ✅ 覆盖（设计层） | README 3.5 非跨库事务顺序；D6 增量不误删边；D9 按文件清理旧 point；decisions.md | 未做故障注入/恢复演练，可后续加 |
| 后端/平台 | Redis 缓存与版本 key | ✅ 覆盖 | D16 缓存 key + TTL 1h + nocache + index_version；D17 缓存命中 benchmark | 缓存穿透/击穿/雪崩按需讨论，不硬套 |
| 后端/平台 | 任务队列/后台任务 | ⚠️ 部分覆盖 | D16 `/index` BackgroundTasks + 进程内任务字典（重启丢失） | README 已写入 limitations；队列化/持久化状态属主线后打磨 |
| 后端/平台 | 限流、超时、连接池、健康检查 | ⚠️ 部分覆盖 | D15 `/health` 检查 MySQL/Neo4j/Qdrant，D16 补 Redis；D1 timeout | 限流/熔断/显式连接池配置不在主线；健康检查可完善 |
| 后端/平台 | 压测与瓶颈分析 | ⚠️ 部分覆盖 | D17 benchmark 为 10 个不同问题 + 重复请求的延迟统计（非高并发压测） | 真正并发压测、QPS/错误率/资源瓶颈属主线后补齐 |
| AI/后端 | 测试、limitations、demo、简历/面试卡 | ✅ 覆盖 | D18 测试/limitations、D19 简历/面试卡、D20 demo/发布 | 主线收口核心 |

结论：

- **主线计划足够支撑一份完整的简历项目**，但“高并发/生产级平台”部分只覆盖到设计取舍与基础健康检查，**不等同于真实高并发系统**；
- 缺口集中在：LLM 超时/限流/降级链路、持久化任务队列、显式并发压测与瓶颈分析、更大评估集；
- 建议先在 D17–D20 把这些边界如实体现在 benchmark / limitations，再决定是否做主线后优化。

## 2. AI 应用 / RAG / Agent 岗重点包装

### 2.1 简历/面试要讲清的点

- **混合检索与路由**：
  - 为什么第一版“路由选一路”而不是并行融合；
  - 关系型走 Neo4j 调用图、内容型走 Qdrant 向量检索，各自适合的问题；
  - 路由准确率（D13 目标 ≥80%）、错判后果（关系题走向量 → confidence=low）。
- **生成可靠性与引用**：
  - Pydantic 结构化输出 `Answer + citations + confidence`；
  - 引用护栏：citations 必须来自本次候选集合，否则丢弃；
  - 失败重试 1 次，仍失败返回低置信度 + 原始候选；
  - 关键词兜底（router 失败/无 Key 场景）。
- **检索评估**：
  - 12 条中文 query、人工标注正确文件/函数；
  - hit@1 / hit@3 / MRR，2 组 chunk_size / top_k 对比；
  - 中问英码的实际效果与局限；
  - D17 端到端 P50/P95，区分缓存命中/未命中。
- **缓存与版本**：
  - 缓存 key：`query + top_k + embedding_model + llm_model + prompt_version + index_version`；
  - 为什么缓存放接口层不进 LangGraph；
  - 索引版本变化后旧缓存自然失效。
- **失败与降级**：
  - 无外部 Key 时 fake provider / mock 兜底测试；
  - 实际 LLM 超时/限流/失败：重试、超时、返回低置信候选（`docs/limitations.md` 写清）。

### 2.2 主线后可选加强

- 用 `httpx`/OpenAI 客户端设置明确超时、重试次数、并发信号量；
- 生产配置里加 LLM 调用超时降级路径（失败返回低置信候选而非 500）；
- 扩充评估集（更多内容型/关系型/混合型 query），固化评估脚本；
- 如果时间允许：并行召回 + RRF 融合 + rerank（当前明确 future work）。

## 3. 后端 / 平台岗重点包装

### 3.1 简历/面试要讲清的点

- **增量索引状态机**：
  - SHA-256 内容比较（为什么不用 mtime）；
  - added / changed / unchanged / deleted；
  - failed 重试、deleted 两阶段清理；
  - 幂等：重复索引节点/边/point 数不增长。
- **跨存储一致性**：
  - MySQL 指纹、Neo4j 图、Qdrant 向量无跨库事务；
  - 顺序：“清理旧数据 → 写入新数据 → 更新指纹状态”；失败保持 failed/deleted 可自愈；
  - Neo4j 增量不能用整文件 `DETACH DELETE` 重建（会删掉别人指向它的 CALLS 边），只重写 caller 出边 + 清理已删除函数；
  - 删除文件清理三处 + Redis 版本隔离。
- **缓存**：
  - Redis TTL 1h、`nocache`、版本化 key；
  - 缓存不存中间 State，只存最终答案+引用；
  - 索引版本变化如何避免脏答案。
- **服务化与运行**：
  - `/health` 检查四个中间件；`/stats` 输出索引规模/覆盖率/index_version；
  - `/index` BackgroundTasks + 任务状态字典（进程内、重启丢失，已知限制）；
  - Docker Compose 资源限制与健康检查；
  - 配置从 `.env` 读取，secrets 不入库。
- **测试与基准**：
  - pytest 覆盖 parser/services/API/fingerprint；
  - benchmark：索引耗时、增量耗时、P50/P95、缓存命中差异、调用边 precision/coverage、hit@k/MRR。

### 3.2 主线后可选加强

- 索引任务队列化（Redis + worker：RQ/Celery/Arq），任务状态持久化、重试、幂等、进度查询；
- 在线服务超时/限流/并发保护（FastAPI 中间件或依赖项，LLM 并发信号量）；
- 压测脚本（如 httpx/async 并发 N=1/5/10，记录吞吐、错误率、P95、缓存命中率），把结果如实写入 benchmark；
- 连接池显式配置与健康检查完善；
- 可选：故障注入/恢复演练（模拟 Neo4j/Qdrant 写入失败后重跑自愈），写进 decisions/limitations。

## 4. 主线 D20 完成后的打磨优先级

### P0 · 必须做（简历/面试基本盘）

- [ ] D1–D20 全部验收、测试全绿、README 收口；
- [ ] `docs/benchmark.md` 填满真实数字与口径（precision、coverage、hit@1/3/MRR、路由准确率、P50/P95、增量耗时）；
- [ ] `docs/limitations.md` 定稿（动态调用、类型推导缺失、跨文件别名、单仓库、进程内任务状态、并发未压测等）；
- [ ] 30–90 秒 demo + README 截图/架构图；
- [ ] 清理仓库（`.env`/`data/`/`repos/` 不入库）、CI 跑 pytest。

### P1 · 高性价比深度优化（挑 2–3 个）

- [ ] 在线 LLM 调用超时/重试/降级 + 简单限流或并发信号量；
- [ ] 索引任务队列化 + 持久化状态（替换 D16 进程内字典）；
- [ ] 并发压测脚本与瓶颈分析（LLM 延迟、Embedding CPU、Qdrant/Neo4j 查询、FastAPI 并发）；
- [ ] 评估集扩充与评估脚本固化；
- [ ] 结构化日志/请求 trace/关键指标输出。

### P2 · 锦上添花

- [ ] 并行召回 + RRF/rerank（替代单路路由的后续演进）；
- [ ] 简单类型注解推理（`obj = A()` / `obj: A`）提升调用图覆盖率；
- [ ] 多仓库/`repo_id` 隔离（见 `future-work.md` P1）。

### 不建议做

- 无真实需求的 Kafka / K8s / 微服务拆分；
- 没有压测数字就写“高并发/分布式”；
- 为了关键词堆中间件，面试被追问底层就露馅。

## 5. 简历描述模板（数字待 D10/D17/D19 后填）

### AI 应用 / RAG 方向

> 构建 Python 代码库混合检索问答系统：tree-sitter 提取函数与调用点（flask 样本同文件调用 precision 1.00、覆盖率 xx%），
> Qdrant 向量检索（12 条中文 query，hit@3 xx%、MRR xx），Neo4j 调用图支持 1–2 跳关系查询；
> LangGraph 路由 + 结构化输出 + 引用护栏，Redis 版本化缓存；FastAPI + Streamlit 交付，
> 端到端 P50 xx ms / 缓存命中 P50 xx ms。

### 后端 / 平台方向

> 设计并实现增量索引流水线：SHA-256 指纹 diff + failed/deleted 状态机，Neo4j 增量安全写入（按 caller 重写出边、避免误删入边），
> Qdrant 按文件清理与确定性 point ID，MySQL/Neo4j/Qdrant 跨存储最终一致；
> FastAPI 提供 `/ask`、`/index`、`/stats`、`/health`，Redis 缓存按模型与索引版本隔离；
> 编写 pytest 回归与 benchmark（增量只处理 1 个文件、缓存命中延迟下降 xx%）。

## 6. 面试前自检

- [ ] 我能不看稿讲清楚两张架构图（离线索引链路 / 在线查询链路）吗？
- [ ] 每个数字能说清来源、口径、样本量吗？
- [ ] 能说出 3 个技术选型的备选方案与代价吗（tree-sitter vs ast、Neo4j vs SQL CTE、路由单路 vs RRF）？
- [ ] 能说清当前系统边界和如果上生产的演进路径吗（队列/缓存/限流/多实例/监控）？
- [ ] `docs/limitations.md` 里的每条限制，我都能解释影响和规避方式吗？

## 7. 车企 Agent / 大模型应用岗位调研笔记（联网检索，2026-12-22）

> 说明：以下来自公开 JD 与公开面经页面检索摘要，不代表企业最新在招状态；投递前以官方 JD 为准。
> 小红书帖子的直接检索结果有限，部分通过牛客/面经聚合页间接看到，样本有偏差。

### 7.1 公开 JD 覆盖的公司/岗位类型

- 蔚来：Agent 开发工程师（Agent Harness、平台核心能力、监控评估、高可用高并发）；AI FDE；AI 应用研发；座舱 Agentic 算法。
- 理想汽车：Agent 平台研发工程师（Golang、编排引擎、会话状态、工具接入/并发调度/熔断降级、Prompt 模板与模型流量路由）；
  制造工程 Agent（多智能体、工艺文档/设备故障诊断、RAG、PFMEA/控制计划/设备 BOM）；
  自动驾驶软件 Agent Runtime；智能座舱 Agent 算法。
- 小鹏汽车：AI Agent 开发（端侧 Agent，工具调用/MCP、Prompt/上下文、多模态微调）；
  公司级 Agent 平台（多租户、可观测、可治理、模型网关、Function Calling/MCP）；AI Infra 后端。
- 小米汽车：智能座舱多模态大模型/端云协同 Agent；大模型算法（偏后训练/GRPO/DPO）。
- 吉利 / 吉利科技：大模型 Agent（意图理解、规划、工具调用、RAG 混合检索/重排/评估、知识图谱、座舱）；AI 应用平台后端。
- 上汽集团：Agent 框架及性能开发（多 Agent 调度、通信、状态管理、低算力性能、SDK、压测）；
  IoT 端云 Agent 架构（多 Agent 协作、任务规划、统一工具聚合、端云路由/弱网）；智能体应用开发。
- 北京汽车 / 北汽研究总院：大模型应用开发（企业研发平台、微服务、工作流、消息处理、K8s 部署）；
  平台工具工程师（Agent Harness/Runtime、Multi-Agent 通信协作、SuperAgent 路由、生命周期、工具/记忆/知识库管理、Trace/Log/Metric/Event、回放诊断）。
- 懂车帝：汽车领域 Agent（智能导购/搜索问答/购车咨询/AI 网销；意图拆解、任务规划、能力路由、MCP 工具、Skills、权限与异常处理）。
- 滴滴（自动驾驶工具链）：后端工程师-AI Agent 方向（任务规划、工具编排、记忆、RAG、状态管理、执行调度、评测闭环、K8s、监控灰度）。
- 特斯拉：智能座舱语音服务后端（云端会话管理、模型调用、工具定义/调用、多轮编排、高可用低时延）。
- 其他：Momenta（自动驾驶集成 Agent 工具/工作流平台，CAN/LIN/FlexRay 报文与接口数据库分析）、
  奇瑞（研发/制造/测试 AI 工具与智能体，Python、RAG、Function Calling、MCP、LangChain/LangGraph/Dify）、
  德赛西威（座舱交互/研发效能 Agent，RAG、Prompt、Function Calling、多智能体协同、评测与权限）、
  道通科技（维修诊断 RAG/Agent/多 Agent 协同）、现代汽车前瞻、一汽-大众、武汉菱电（Python/FastAPI + LangGraph RAG Agent）。

### 7.2 JD 与面经反复出现的关键词

1. **Agent 应用能力**：意图识别/任务拆解、Planning、Function Calling、MCP、Skills、Tool/Workflow/Agent 区别、
   多轮会话、上下文管理、记忆、RAG（切分/召回/重排/评测）、多智能体协作、评测体系。
2. **后端平台能力**：高并发、低延迟、限流、降级、熔断、幂等、超时、任务队列/调度、状态机/状态持久化、
   消息通信、工具注册/参数校验/权限/安全边界、可观测性（Trace/Log/Metric/Event）、灰度、回放/故障诊断。
3. **语言/框架**：Python 为主（FastAPI、LangGraph、RAG、MCP），平台/后端岗常要求 Go 或 Java（理想 Agent 平台明确 Golang）。
4. **车企领域**：智能座舱、车控/导航/媒体工具调用、车云协同、弱网/端侧、维修诊断、制造工艺（PFMEA/控制计划/BOM）、售后工单。

### 7.3 对第二个项目的直接反推

- 做成 **Agent Harness / 多智能体任务编排平台**，比“多个 prompt 聊天”更贴 JD：
  - Agent Registry + 状态机/编排引擎 + 会话/记忆/上下文；
  - 工具网关（注册、schema 校验、风险分级、审批、沙箱、超时/重试/熔断、权限白名单）；
  - MQ + PostgreSQL 持久化任务/步骤/审批/审计；幂等与故障恢复；
  - 评测/观测：任务成功率、工具调用成功率、重试率、P95、trace 回放；
  - 场景 demo：制造/售后故障诊断工单（mock 遥测/DTC/维修知识/库存/开单工具）。
- 面试高频追问：为什么不用固定 workflow？多 Agent 如何分工通信？任务如何终止/失败恢复？重复执行如何幂等？高风险工具如何确认？怎么评测？

### 7.4 公开来源线索（投递前请核对官方 JD）

- 蔚来 Agent 开发：https://nio.jobs.feishu.cn/index/position/7714978766833699115/detail
- 蔚来 AI 应用研发：https://jobconnect.us.com/cn/job/9l8qbr783zkw/ai
- 理想 Agent 开发（制造）：https://li.jobs.feishu.cn/index/position/7624461900483512614/detail
- 理想 Agent 平台研发：https://li.jobs.feishu.cn/index/position/7675314441743223076/detail
- 理想自动驾驶软件 Agent：https://www.lixiang.com/employ/detail/19787.html
- 小鹏公司级 Agent 平台：https://gangweibao.com/techjob/17983.html
- 吉利大模型 Agent：https://jobs.opennash.com/companies/geely-automobile-holdings/jobs/fbb6395635eced55668c/
- 上汽 Agent 框架及性能：https://haojianli.me/jobs/saic_smpv_social-621132472-ff362d
- 北京汽车平台工具（Agent Runtime/Multi-Agent）：https://www.iguopin.com/job/detail?id=222234275733309074
- 懂车帝 AI 应用/Agent：https://dcar.jobs.feishu.cn/index/position/7699384671930747199/detail
- 滴滴 AI Agent 后端（自动驾驶工具链）：https://talent.didiglobal.com/social/p/66944
- 特斯拉智能座舱语音服务后端：https://role.com/jobs/-69693575
- Momenta AI Agent（自动驾驶集成）：https://momenta.jobs.feishu.cn/talent/position/7702335692160747817/detail
- 德赛西威 AI 应用开发：https://www.ciiczhaopin.com/position/detail?uuid=bdf89ad093694e0baebccc7fee495faf
- 道通科技 AI/Agent：https://www.auteltech.cn/jrdt.jhtml
- 牛客面经示例（小鹏端侧 Agent）：https://www.nowcoder.com/feed/main/detail/ac25d49b0692473c8f65654adda82b9b
- 牛客面经示例（懂车帝 AI Agent 一面/二面）：https://www.nowcoder.com/feed/main/detail/69e209d77a4647b7896ef3fd835239b6
- 牛客面经示例（小鹏 AI Agent 二面评测体系）：https://www.nowcoder.com/discuss/863345699235115008
- 牛客面经示例（吉利科技大模型应用开发）：https://www.nowcoder.com/discuss/868613381094133760
- 面经聚合：https://github.com/limouren2000/agent-interview

## 8. 搜广推与 AI Infra JD 速览（联网检索，2026-12-22）

> 说明：来自公开招聘页面/牛客校招 JD 摘要，非实时在招承诺；投递前以官方最新 JD 为准。
> 结论先行：搜广推与 AI Infra 都是**两条独立深水赛道**，不是“顺便学一点”的技能包；
> 和你当前项目最相邻的是 **AI Infra 中的推理服务/网关/平台调度/可观测性**，以及 **搜广推的工程/引擎侧**（不是算法岗）。

### 8.1 搜广推岗位常见 JD 要求

**方向 A：搜广推算法工程师（校招/实习）**

- 业务全链路：召回、粗排、精排、重排/混排；搜索 query 理解/改写/纠错/相关性；广告 CTR/CVR、出价、预算、ROI、反作弊；
- 模型与特征：双塔/表征学习、向量召回、ANN、语义/多模态召回、序列建模、DIN/SIM/Transformer、多目标 MMOE/PLE、Scaling；
- 机器学习基础：PyTorch/TensorFlow、离线训练/在线推理、特征工程、样本筛选、A/B 实验；
- LLM 新趋势：LLM 用于 query 改写、生成式召回/排序、RAG、生成式推荐、Semantic ID、LLM+推荐结合；
- 学历/实习：算法岗普遍本科/硕士，偏好相关实习、竞赛/论文/大规模业务经验。
- 来源示例：
  - 小红书 REDstar 机器学习（搜索/推荐/广告）https://job.xiaohongshu.com/campus/position/13155
  - 小红书 2027 商业广告算法 https://job.xiaohongshu.com/campus/position/20904
  - 小红书信息流广告推荐算法实习 https://job.xiaohongshu.com/campus/theme/position/23279
  - 字节跳动 推荐算法工程师 https://jobs.bytedance.com/campus/position/7672981062763727157/detail
  - 百度 搜广推算法工程师 https://talent.baidu.com/jobs/detail/INTERN/f2c18048-1a2b-45f3-b2d8-0e3a4e24f1c6
  - Shopee 27 届搜广推算法 https://www.nowcoder.com/jobs/detail/461347

**方向 B：搜广推 工程 / 架构 / 引擎**

- 语言：C++/Go/Java 为主，部分 Python；
- 系统：召回引擎、倒排/向量索引、ANN/Faiss/Annoy、特征平台、特征存储、在线/离线特征一致性、KV/内存数据库；
- 大数据/中间件：Kafka、Redis、HBase、Spark、Flink、Hive、Elasticsearch、MongoDB 等；
- 能力：高并发/高可用、限流降级熔断、容灾、监控、压测、性能剖析、分布式系统、存储/索引性能优化；
- 指标：在线 QPS/延迟、召回覆盖率/多样性/相关性、CTR/CVR/GMV/ROI、资源利用率；
- 来源示例：
  - 快手 电商推荐架构高级 C++（召回引擎 & 特征工程）https://jobs.opennash.com/companies/kuaishou-technology/jobs/197a483ed7b5c5057ab5/
  - 滴滴 搜推数据平台工程师 https://talent.didiglobal.com/social/p/62804
  - 拼多多 Java 推荐引擎方向 https://www.nowcoder.com/jobs/detail/210896
  - 字节 推荐系统 Data/ML Infra https://jobs.bytedance.com/experience/position/7329415109808867621/detail
  - 快手 特征平台后端研发 https://haojianli.me/jobs/kuaishou_social-27338-0186d5
  - 高德 搜广推引擎开发 https://www.nowcoder.com/jobs/detail/407053
  - 得物 C++ 推荐/搜索/广告引擎 https://careers.dewu.com/index/position/7316889401156847898/detail

### 8.2 AI Infra 岗位常见 JD 要求

AI Infra 也分三层：

**方向 A：训练 Infra / 算力平台**

- 分布式训练：FSDP、Megatron、DeepSpeed、TorchTitan；DP/TP/PP 并行策略、MoE、通信优化；
- 性能指标：MFU、显存效率、吞吐、扩展效率、集群利用率；
- 工程：GPU 集群调度、Kubernetes、节点故障诊断、Checkpoint 容错/恢复、数据加载 I/O、数据/样本引擎；
- 底层：CUDA/算子/编译优化、NCCL/高速网络/RDMA、GPU/NPU 适配；
- 来源示例：
  - 京东 AI Infra 算法工程师（训练/推理/集群）https://jobs.opennash.com/companies/jd/jobs/373bd4b15019449852a4/
  - 逆矩阵 AI Infra 工程师 27 届校招 https://gcndfehc1xtb.jobs.feishu.cn/919879/position/7672249545427126538/detail
  - 京东科技 强化学习大模型算法/训练框架 https://www.nowcoder.com/jobs/detail/414237

**方向 B：推理引擎 / 模型服务化**

- 推理框架：vLLM、SGLang、TensorRT-LLM、Triton、KServe、Dynamo 等；
- 优化：KV cache、动态批处理/连续批处理、量化（AWQ/GPTQ）、算子融合、显存管理、并发调度、模型预热、超时重试、降级；
- 平台：网关/接入层、多机房/多云、灰度发布、弹性扩缩容、K8s、GPU/NPU 异构；
- 指标：首 token 延迟、吞吐、P95/P99、显存、GPU 利用率、成本、可用性；
- 来源示例：
  - MiniMax AI Infra 模型服务化 https://vrfi1sk8a0.jobs.feishu.cn/index/position/7543165712157280566/detail
  - 上海 AI Lab 推理服务研发（后端/开源引擎）https://www.shlab.org.cn/joinus/detail/7688285389001689387
  - 商汤 推理 Infra（引擎+调度）https://sensetime.jobs.feishu.cn/exp/position/7715341816526293289/detail
  - 商汤 推理平台开发（网关+接入）https://sensetime.jobs.feishu.cn/exp/position/7715344290621245738/detail
  - 字节 公有云 ML 系统工程师-推理 https://jobs.bytedance.com/experience/position/7385594920923187466/detail

**方向 C：AI 平台 / MaaS 后端 / 调度治理**

- MaaS 模型仓库/版本管理、REST/gRPC API、模型路由/网关、租户与配额、任务调度、资源隔离、可观测性、容灾、灰度；
- 云原生：Docker/K8s/Volcano/Kubeflow、服务发现、弹性伸缩、监控告警；
- 分布式后端：Go/Python/Java/C++ 之一，Linux/网络/OS/分布式基础，MySQL/Redis/Kafka/RabbitMQ/MongoDB/ES；
- 来源示例：
  - 紫东太初 智算云平台后端 https://taichuai.jobs.feishu.cn/index/position/7633757497212111110/detail
  - 字节 AI Infra 平台研发（开发机）https://jobs.bytedance.com/experience/position/7649382275693545733/detail
  - 字节 Data AML 机器学习生产管理（编排调度/推理）https://jobs.bytedance.com/experience/position/6939351184936782087/detail

### 8.3 与你当前路线的重叠/差异

| 能力 | 你已/将具备（codebase-agent + 多智能体项目） | 搜广推算法 | 搜广推工程 | AI Infra 推理/平台 |
|---|---|---|---|---|
| Python/FastAPI 后端 | ✅ | 部分 | 部分 | ✅（Go 更常见） |
| Redis/MySQL/MQ/任务队列 | ✅/规划中 | 部分 | ✅ | ✅ |
| 检索/RAG/向量 | ✅ | 部分（向量召回） | 部分（ANN/索引） | 部分（推理服务不核心） |
| Agent/多智能体 | ✅/规划中 | 新趋势 | 少 | Agent 平台相邻 |
| 高并发/稳定性/限流/幂等/可观测性 | 规划中 | 部分 | ✅ 核心 | ✅ 核心 |
| ML/DL 模型、CTR/CVR、召回排序 | ❌ | ✅ 核心 | 部分 | 部分 |
| C++/Go、GPU/CUDA、K8s、分布式训练/推理 | ❌ | 工程侧需要 | ✅ | ✅ 核心 |
| Linux/OS/网络/分布式存储 | 部分 | 部分 | ✅ | ✅ |

结论：
- **搜广推算法**：与当前项目交集最小，需要补 ML/DL、召回/排序/广告模型、特征、A/B、实习/竞赛；短期不建议作为主赛道。
- **搜广推工程/引擎**：与后端交集大，但通常需要 C++/Go、特征平台、索引/存储、Flink/Spark、高并发；若走纯后端可以延伸。
- **AI Infra**：训练 Infra 门槛高（GPU/CUDA/并行训练），推理/平台/网关/调度与你 Agent 平台后端最相邻，可共享 MQ、K8s、可观测性、模型路由、限流降级。

### 8.4 时间投入建议（原则）

- **70/20/10 原则**：70% 主赛道（项目一+项目二、对应岗位技能），20% 相邻领域（AI Infra 的平台/推理服务子集），10% 广度了解（搜广推算法概念、行业动态）。
- 想在简历上同时写“Agent + AI Infra”，要让第二个项目具备 AI Infra 的接口（模型网关/推理路由、任务队列、限流熔断、K8s/可观测性/压测），而不是只口头学；
- 不要把“搜广推算法 + AI Infra 训练 + Agent 应用”三线并行学到能过面试的程度：时间不够，且每个都只能答表面；
- 粗略估计（按每周可投入时间评估）：
  - 仅做到“会讲、能投 Agent 应用/平台后端”：项目一收口 + 项目二 MVP + 面试八股/项目复盘 = 约 3–5 周；
  - 加 AI Infra 相邻子集（网络/OS/Linux/Go 基础、K8s、推理网关/vLLM 概念、MQ/可观测/压测）：再加 3–6 周；
  - 搜广推算法达到校招可竞争：通常需要数月（ML 系统学习 + 模型手写/竞赛/实习），不建议兼修；
  - AI Infra 训练方向达到校招可竞争：需要 CUDA/分布式训练/集群实操，最好是实习或实验室经历，短期难“速成”。

### 8.5 推荐路线（按目标岗位选择）

1. **主投 Agent / 大模型应用 / 平台后端**（最贴你当前积累）：
   - 项目一 + 项目二（多智能体任务编排/Agent Harness）；
   - AI Infra 只学相邻子集：Redis/RabbitMQ、Postgres、K8s 基础、模型网关/路由、Prometheus/OpenTelemetry、限流熔断、压测；
   - 搜广推只了解概念（召回/粗排/精排/重排、CTR/CVR、特征），不投入模型训练。
2. **主投 AI Infra / 推理平台**（需要换主项目重点）：
   - 补 Go/C++、Linux/OS/网络、K8s、并发/分布式；
   - 项目二换成“模型推理网关/任务调度 + vLLM/KServe 概念 + 压测/监控/降级”，最好有 GPU 环境或实习；
   - 项目一降为 RAG 应用背景，不占主线。
3. **主投搜广推工程/后端**：
   - 补 C++/Go、高并发、存储/索引、特征平台、Spark/Flink；
   - 项目一+二可作为“LLM 应用 + 平台后端”故事，但要补一个特征/索引/高并发缓存类子模块来贴 JD；
   - 不建议同时冲搜广推算法。

### 8.6 需要补的八股/基础（按岗位）

- **AI Infra 推理/平台**：Linux 进程/内存/IO/网络、TCP/HTTP/gRPC、K8s 调度/探针/资源限制、Docker、Redis/MySQL/MQ、限流/熔断/降级/幂等、可观测性、GPU/显存/批处理/KV cache 基本概念、vLLM/SGLang 原理概览。
- **搜广推工程**：C++/Go、内存管理、并发、缓存/存储、倒排/向量索引、特征一致性、Kafka/Flink/Spark 概念、A/B 实验。
- **搜广推算法**：ML/DL 基础、CTR/CVR、召回-粗排-精排-重排、Embedding/双塔/DIN/Transformer、多任务、样本/特征、离线/在线指标、手撕 LeetCode/ML 代码。

### 8.7 建议的执行顺序

1. 先按 `plan.md` 收 D1–D20，拿项目一真实数字；
2. 按 `future-work`/本文档第 7 节做项目二（多智能体任务编排 + 平台工程），把队列/K8s/可观测/推理网关这些 AI Infra 相邻能力嵌进去；
3. 在项目二收尾时，再决定是否专门冲 AI Infra：如果决定冲，补 Go/K8s/推理引擎与一个压测/监控/模型服务项目；如果不冲，就把这些作为“相邻知识”能聊清楚即可；
4. 搜广推算法先只做概念了解，不要现在并行投入。

## 9. AI Infra 从零学习 / 项目 / 无设备经历调研（联网检索，2026-12-22）

> 来源：牛客经验帖、小红书校招/实习 JD 与转引文章、GitHub 学习仓库。以下为公开摘要，非实时承诺；
> 经验帖带幸存者偏差，投递前以目标岗位最新 JD/面经为准。

### 9.1 牛客/小红书经验帖的共同模式

1. **不是纯“零基础”**：常见背景是后端/C++/Java、CV/嵌入式/AI 项目、或实验室 GPU/集群。
   - 例：牛客「双非本硕 26 秋招 AI Infra 总结」：从 NVIDIA Orin 嵌入式项目 → 高通智驾 Infra 实习 → 推理方向；
     原文说最初没学过 CUDA，靠 B 站/GitHub 补。https://www.nowcoder.com/feed/main/detail/832b43387a104a4faa8f621b81e51dab
   - 例：牛客「极限转 AI Infra 野路子分享」：Java 背景，不到两个月准备，但有 DL/OS/CPU/GPU 基础；
     强调只看理论不够，必须有项目和实习支撑。https://www.nowcoder.com/feed/main/detail/90067960b910453a83f786628e08f1d8
2. **学习主线**
   - 公用基础：Linux/OS/网络、C++（现代 C++/内存/STL）或 Go、Python、PyTorch、DL 基础；
   - LLM 原理：Transformer/MHA/MQA/GQA/MLA、RoPE、KV Cache、FlashAttention、量化（INT8/FP8/权重 only）；
   - 推理方向：显存管理、动态批处理/连续批处理、PagedAttention、算子融合、vLLM/SGLang/TensorRT-LLM、Triton/KServe、延迟/吞吐/显存指标；
   - 训练方向：DP/TP/PP、ZeRO/FSDP、Megatron/DeepSpeed、NCCL/通信、Checkpoint/容错、K8s/Volcano/GPU 调度、MFU；
   - 平台后端：Go/Python/Java/C++、K8s、Docker、MySQL/Redis/MQ、任务调度、租户/权限、可观测性、压测/容灾/灰度。
3. **实践项目是核心**
   - 牛客「C++/CUDA/AI-infra 面试经验总结」：维护 OriginDL（C++/CUDA 从零写深度学习框架）和 AI Infra/HPC 知识地图；
     https://www.nowcoder.com/discuss/851502759596523520
     GitHub：https://github.com/jinbooooom/OriginDL 、https://github.com/jinbooooom/ai-infra-hpc
   - 牛客「阿里云 AI Infra 三面复盘」：围绕项目/学习路径深聊，路线是模型 → 工程 → CUDA/量化/算子优化/profile；
     https://www.nowcoder.com/discuss/875005711049052160
   - B 站「从零开始的 AI Infra 学习规划」：CUDA 零基础 + 自制深度学习推理框架；
     https://www.bilibili.com/video/BV1WSYyzYEiY/
   - 开源学习项目：
     - https://github.com/jwzheng96/learn-cuda-from-scratch ：15 章中文 CUDA/LLM 推理教程，含 CPU reference 和 Colab 模板（无 NVIDIA 显卡也可学）；
     - https://github.com/lingquan11/AI-Infra-Learning ：CUDA kernel → LLM 推理引擎（单卡 RTX 5060 Ti，可复现）；
     - https://github.com/ZiyuanDu/Awesome_AI_Infra_Learning ：CUDA kernel 练习/参考实现；
     - https://dlog.com.cn/learn/inference/ ：V0→V5 从零实现推理框架（注意是课程/营销内容，只借鉴项目路线）；
     - https://arganzheng.life/ai-infra-learning-roadmap.html ：面向后端工程师的 AI Infra 学习地图（17 个系列）；
     - https://sgdbs.github.io/Plan/plan/ ：AI Infra 学习清单（公用/推理/训练，速通+慢补）；
     - https://github.com/712sir/ai-infra-career ：AI Infra 求职路线图（含阶段/项目结构）。
4. **小红书上的校招/JD 侧重点**
   - 小红书 2027 校招「大模型 Infra 工程师」：千卡级后训练、高并发推理、EPD 分离、KV Cache 复用、低比特量化、国产异构芯片、万卡级 GPU 调度；
     要求 PyTorch/Megatron/DeepSpeed/veRL/vLLM/SGLang/TensorRT-LLM 等至少一个方向深入实践/源码/性能优化。
     https://job.xiaohongshu.com/campus/theme/position/22061
   - 小红书「AI Infra 研发实习生（搜广推训练推理平台）」：任务编排、分布式训练、资源调度、模型管理、发布、在线服务、Kubernetes Runtime。
     https://job.xiaohongshu.com/campus/position/21597
   - 小红书「大模型算力平台研发实习生」：模型数据/训练/压缩/推理部署/评估工具链、微服务/权限/任务管理/可观测性、GPU 调度（Quota/优先级/抢占/碎片整理/拓扑感知）、LLMOps。
     https://job.xiaohongshu.com/campus/intern/position/22154
   - 转引文章（来源小红书 2027 校招）「AI Agent Infra 工程师技术全景与学习路径」：Harness Kernel/执行架构、Managed Runtime/长任务、工具权限/上下文/记忆/审批/遥测，是 AI Infra 与 Agent 的交集。
     https://juejin.cn/post/7708953356709986339
5. **现实门槛（要正视）**
   - LINUX DO 讨论「如何找到第一份 AI Infra 实习」里有人指出：Infra 很吃学校/实验室资源，没上手过集群很多底层东西不知道；
     也有人建议从 GitHub 指南、开源项目、平台/推理方向切入。
     https://linux.do/t/topic/2636128
   - 结论：**核心训练/集群 Infra 校招确实偏实验室/实习/集群经历；但推理服务、平台后端、Agent Infra 可以用单卡/CPU/云 GPU + 可复现项目切入。**

### 9.2 没有 GPU/集群时怎么获得经历

1. **先把“不需要 GPU”的部分做扎实**：Linux/OS/网络、C++/Python、PyTorch、LLM 原理、vLLM/SGLang 源码阅读、K8s/Docker、网关/队列/压测/可观测性。很多平台/推理后端岗并不要求你手上有千卡。
2. **小规模 GPU 渠道**：
   - 学校实验室/超算中心/学长项目（最推荐，也是经验帖常见路径）；
   - Google Colab / Kaggle 免费 GPU（跑小 kernel、GPT-2 小模型、profile）；
   - 国内按小时租 GPU（AutoDL 等，注意成本/合规；只跑短实验）；
   - 现有笔记本 MX450 2GB 可做极简 CUDA kernel 验证，但无法支撑 LLM 推理基准；可作为“能跑通”而非性能依据。
3. **CPU 也能做的项目**：
   - 从零实现迷你推理框架（Python/C++）：Tensor、GPT-2 小模型加载、KV cache、采样、朴素 batching；
   - CPU reference 校验 + 对比 PyTorch；之后在 Colab/租卡上补 GPU kernel 和 profile；
   - 量化（权重 INT8/动态量化）前后内存/延迟/精度对比（小模型 CPU 即可）；
   - 推理服务网关：FastAPI/Go + 请求队列 + 动态批处理/超时重试/限流/降级/指标 + 压测；可接 mock 模型或小模型 CPU。
4. **高性价比项目组合（选 1–2 个，不要全做）**
   - **项目 A：mini inference framework / serving**
     - CPU baseline + GPT-2/Qwen tiny 推理 → KV cache → 连续批处理/PagedAttention-lite → HTTP/gRPC 服务 → 指标/压测；GPU 端补 1–2 个 CUDA/Triton kernel（softmax/layernorm/GEMM/FlashAttention-lite）；
     - 产出：repo + 正确性测试 + 基准表（延迟/吞吐/显存/CPU）+ 与 PyTorch/vLLM 对比 + 失败/优化记录。
   - **项目 B：Agent Infra / Harness runtime（你项目二可直接升级）**
     - 状态机、任务队列、工具/Skill 网关、权限/审批、上下文/记忆、Trace/Metric、回放/评测；
     - 不需要 GPU，直接对齐小红书「AI Agent Infra」方向和车企 Agent 平台 JD。
   - 可选 C：CUDA kernel 练习集（elementwise/reduce/softmax/GEMM/FlashAttention-lite）+ profiler 报告，作为项目 A 的 GPU 补充。
5. **开源/实习敲门**
   - 给 vLLM/SGLang/Triton/DeepSpeed/PyTorch 提小 PR（文档、测试、benchmark、bug fix 都算），或维护自己的可复现仓库；
   - 参加校内 GPU 实验室/超算/导师项目，或先投“推理服务/平台后端/Agent Infra/边缘 AI”实习，再转核心 Infra；
   - 简历不要写“熟悉千卡训练”；写清楚真实环境（单卡/Colab/CPU）、指标、瓶颈、你改了什么。

### 9.3 针对你当前情况的建议

- 你已有：Python/FastAPI/后端、Agent 项目、D4 索引/图/向量经验、部分 Linux/Docker/MySQL/Redis。
- 最顺的切入口：**Agent Infra / 推理平台后端**（不需要先有 GPU 集群），再补 1 个手写 mini 推理/算子项目作为 AI Infra 硬凭证。
- 时间节奏：
  - 0–2 周：Transformer/KV Cache/量化/vLLM 原理 + CUDA 入门（Colab）；完成一个 CPU mini 推理 demo；
  - 2–6 周：mini 推理框架 + 1-2 个 CUDA/Triton kernel + 服务化/压测/指标（项目 A）；同时把项目二做成 Agent Harness/平台；
  - 6–10 周：投平台/推理后端/Agent Infra 实习，补面经（项目深挖 + 八股 + 手写 kernel/算法题）；如目标核心训练 Infra，再争取实验室/实习接触集群。
- 若你更想稳拿 Offer：把 **Agent 应用/平台 + AI Infra 相邻子集** 作为主线；若确定冲 AI Infra 核心岗，则把第二个项目改成项目 A，并投入 C++/CUDA/GPU/K8s 训练，接受更长周期和更高门槛。

## 10. 低学习成本备选方向（排除搜广推算法 / AI Infra 核心后）

| 方向 | 做什么 | 需要新学 | 与项目一重叠 | 适配岗位 | 学习成本 | 建议 |
|---|---|---|---|---|---|---|
| **A. Agent Harness / 多智能体任务编排平台** | 状态机、多 Agent 调度、工具/Skill 网关、人工审批、MQ/持久化、审计、Trace/评测；车企售后/制造异常 demo | Python 复用，新增 PostgreSQL + RabbitMQ/Redis Streams + 状态机/权限 | 数据层与问题域不重叠（不做 Qdrant/Neo4j/tree-sitter） | Agent 应用/平台、车企 Agent、后端平台 | 中低（4–6 周） | **首选**，JD 命中最高 |
| **B. LLM/Agent 评测平台（EvalOps）** | 测试集/用例管理、回放、LLM/Agent 评分、回归对比、trace、失败样本回流、报告 | Prompt/评测口径/简单指标，复用 FastAPI/Postgres | 低；作为 A 的子模块也可 | AI 应用开发、平台、AI 质量/落地 | 低–中（2–3 周） | 作为 A 的模块或独立小项目 |
| **C. 企业工作流/工单审批（Agent 辅助）** | 工单状态机、审批流、RBAC、消息通知、重试/超时、审计；可选 Agent 路由/建议 | 工作流/权限建模、MQ、Postgres | 低；技术偏业务后端 | 后端、车企数字化/售后/制造 IT | 低–中（3–4 周） | 想投纯后端可选，可和 A 二选一 |
| **D. Text-to-SQL / 制造业数据分析助手** | 自然语言查询工单/质量/设备数据；schema 检索、SQL 生成、校验、只读执行、图表/报告 | SQL 执行安全、schema 建模、DuckDB/Postgres、LLM 工具调用 | 中（检索/LLM 相邻，但不用图库/向量库） | 数据应用、制造/质量分析、Agent 应用 | 中（3–5 周） | 想偏数据/制造数字化可选 |
| **E. LLM Gateway / 模型路由与配额** | 多模型接入、路由/灰度、限流/重试/降级、token 计费/配额、缓存、可观测性 | 网关/限流/计费、MQ/Redis/Postgres；无需 GPU | 中（缓存/模型接入复用，但无代码索引） | 后端、Agent 平台、LLM 应用平台 | 中（3–5 周） | 更适合作为 A 的模块，单独做略窄 |
| **F. Go/Java 高并发后端业务** | 秒杀/订单/任务调度等，补语言与分布式 | 新语言 + 高并发体系 | 低 | 通用后端/AI 平台后端 | 高（4–8 周） | 只有在明确投 Java/Go 后端时再选 |

### 推荐结论

- **不要再开第三条主线**：搜广推算法、AI Infra 核心训练/引擎、Agent 平台三选二已经很满。
- 排除搜广推与 AI Infra 后，性价比最高的是 **A（Agent Harness/多智能体任务编排平台）**，把 **B（评测/可观测）** 和 **E（模型网关/路由/配额）** 作为 A 的子模块；一个项目同时覆盖 Agent 应用、平台后端、车企 Agent 岗位。
- 如果明确想转纯后端/制造数字化，再考虑 **C 或 D**；两者学习成本低于 AI Infra，但简历差异化不如 A。
- 避免再做“通用聊天机器人/RAG 问答”：和项目一重合，且深度难以体现。

## 11. Agent 组件拆解与前沿深挖路线

> 目标：从“会搭 Agent 项目”提升到“能定义一个可靠性问题、做对照实验、用指标证明改进”，避免只停留在 LangGraph/Dify 调 API。
> 参考来源以 Anthropic 工程/研究文章为主，链接见 11.3。

### 11.1 Agent 由哪些部分组成、各自的前沿问题

| 组件 | 负责什么 | 前沿问题 | 可落地实验/指标 |
|---|---|---|---|
| **Harness / Runtime** | model + harness；Agent loop、状态机、步骤/预算/超时、暂停/恢复、子 Agent 调度、沙箱、审批、遥测 | 长任务可恢复、durable execution、状态持久化、权限/隔离、何时用 workflow vs autonomy、同步编排瓶颈、成本/延迟预算 | 单 Agent vs workflow vs orchestrator-worker；故障恢复成功率；最大步数/预算；人工打断续跑；任务成功率/成本/P95 |
| **Context Engineering** | 每一步给模型看什么上下文；系统提示/工具/记忆/历史/工具结果；压缩与清理 | context rot/预算管理、compaction、tool-result clearing、just-in-time retrieval、progressive disclosure、子 Agent 上下文隔离、长上下文退化 | compaction 阈值/策略；tool-result clearing；随轮次 token 数、成功率、延迟、失败类型 |
| **Memory** | 跨轮/跨会话持久化用户偏好/任务事实/经验；读写与检索策略 | 记忆写入选择、遗忘/更新/冲突、长期记忆与任务规划联动、多会话记忆评测 | 记忆写入/召回策略对照；记忆相关任务成功率；MemoryArena/Mem2ActBench 类指标 |
| **Tools / Skills / MCP / Tool Gateway** | 工具注册、描述、schema、错误信息、权限、审批、执行调度；Skills 渐进披露 | 工具“affordance”设计（不是 API 包装）、工具选择与参数正确率、少工具/多工具、错误信息可恢复、MCP 网关与治理、Skills 组合 | 改工具 description/错误信息前后：工具选择正确率、参数正确率、成功率、token/轮次 |
| **Planning / Multi-Agent 协作** | 任务分解、规划、Subagent 分工、handoff 协议、冲突仲裁、终止条件 | 何时不应用多 Agent（协调成本/同步瓶颈）；orchestrator-worker 规模化规则；规划/工具调度评测；并行 vs 串行 | 单 Agent vs 多 Agent 对照：成功率、耗时、token 成本、handoff 失败、重复工作比例 |
| **Evaluation & Observability** | 测试集/用例、自动评分、回归、trace/log/metric、失败样本回流、线上灰度 | capability vs regression evals、结果 vs 过程评测、LLM-as-judge/规则 grader、trace 与 eval 关联、production→golden dataset、回放 | 建立 golden set + 规则/LLM grader；每次改动跑 capability + regression；trace 关联失败；报告通过率/成本/延迟 |
| **Safety / Guardrails / HITL** | 最小权限、沙箱、提示注入防护、风险工具分类、人工确认、审计 | 工具权限边界、注入/越权、不可信内容隔离、审批中断恢复、审计与回放、保密数据 | 风险工具审批拦截率、越权尝试拦截率、审批后恢复率、审计完整性 |
| **Model Routing / Serving / 成本** | 多模型路由/降级/缓存/重试、token 预算、并发限制 | 模型选择/回退、prefix/prompt caching、成本-质量权衡、超时降级 | 路由策略对照：质量/成本/P95；降级后成功率；缓存命中成本 |
| **FDE / 产品落地** | 从真实业务流程抽需求、边界、数据、评测、迭代 | 如何从真实工作流出发设计 Agent，而不是先选框架；golden dataset 来自真实工单/代码/流程 | 真实场景任务完成率、人工接管率、迭代前后指标 |

### 11.2 推荐你的“深挖组合”

不要每个组件都浅尝，建议选择一个主轴 + 一个支撑轴，绑定到项目二（Agent Harness / 多智能体任务编排）：

- **主轴：Agent Harness + Context Engineering + Evaluation**
  - 核心论点：Agent 的竞争力不在“模型多聪明”，而在 harness 如何管理状态/上下文/工具/失败/评测。
  - 产出：同一任务下对比不同 context strategy / single-vs-multi-agent / workflow-vs-agent；
    报告成功率、token、轮次、延迟、失败分类、恢复率。
- **支撑轴：Tool/Skill Contract + Permission/HITL**
  - 对项目二的工具网关做“工具描述/错误信息/参数校验/权限分级/人工审批”对照实验；
  - 指标：工具选择正确率、参数正确率、重试率、越权拦截率、人工审批率。

### 11.3 阅读清单（Anthropic 及评测基准）

- [Building effective AI agents](https://www.anthropic.com/research/building-effective-agents)
- [Effective context engineering for AI agents](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents)
- [Writing effective tools for AI agents](https://www.anthropic.com/research/writing-tools-for-agents)
- [Equipping agents with Agent Skills](https://www.anthropic.com/research/equipping-agents-for-the-real-world-with-agent-skills)
- [Agent Skills 文档（progressive disclosure）](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview)
- [How we built our multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system)
- [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)
- [Trace agents with OpenTelemetry](https://claude.com/resources/articles/agent-observability-on-the-claude-platform)
- [How Anthropic's engineers turn ideas into AI agents](https://claude.com/resources/articles/how-anthropics-engineers-turn-ideas-into-ai-agents)
- [Don't let infrastructure slow down your agent build](https://claude.com/resources/articles/dont-let-infrastructure-slow-down-your-agent-build)
- [Context engineering: memory, compaction, tool clearing Cookbook](https://platform.claude.com/cookbook/tool-use-context-engineering-context-engineering-tools)
- 评测基准示例：[MemoryArena](https://proceedings.mlr.press/v306/he26am.html)、[Mem2ActBench](https://aclanthology.org/2026.acl-long.370.pdf)、[Agent Planning Benchmark](https://aclanthology.org/2026.findings-emnlp.1041/)、[PlanBench-XL](https://aclanthology.org/2026.emnlp-main.385/)、[TPS-Bench](https://aclanthology.org/2026.acl-long.1614/)、[DeepPlanning](https://aclanthology.org/2026.acl-long.335/)、[Toward Efficient Agents: Memory, Tool Use, Planning Survey](https://arxiv.org/html/2601.14192v2)

### 11.4 4 周“深挖 + 实验”落地法

1. **第 1 周：读 + 建基线**
   - 精读 `Building effective agents`、`Effective context engineering`、`Writing effective tools`、`Demystifying evals`；
   - 在项目二里定义 10–20 条 golden tasks（如售后工单诊断），写规则 grader + trace；
   - 跑基线：single agent / simple workflow；记录成功率、平均步数、token、P95、失败类型。
2. **第 2 周：做 Context 实验**
   - 实现/对照：naive 全历史 vs compaction vs tool-result clearing vs just-in-time retrieval；
   - 固定 eval + 模型，记录成功率、token、轮次、失败分类；把结论写 `decisions.md`。
3. **第 3 周：做 Tools / HITL 实验**
   - 改写工具描述/schema/错误信息/idempotency/权限分级/审批；
   - 记录工具选择正确率、参数正确率、重试/审批率、越权拦截；对比前后。
4. **第 4 周：做 Multi-Agent / 评测体系收口**
   - 单 Agent vs orchestrator-worker；明确何时多 Agent 不划算（同步瓶颈/协调成本/重复工作）；
   - 产出：GitHub 可复现实验脚本 + `docs/experiments.md`/技术博客 + README 指标表 + 面试问答卡。

### 11.5 深挖成果怎么证明（比“我用了 LangGraph”强）

- 一个可复现的对照实验：固定模型与 eval，只改一个变量（context/工具/编排），有前后指标；
- 一份失败分类：如 handoff 丢信息、工具参数错、上下文超预算、审批后状态丢失……；
- 一个决策：为什么某场景用 workflow 不用多 Agent、为什么某工具这样描述、为什么 compaction 阈值设在 X；
- 一次开源/博客/报告：GitHub `experiments/` + 表格 + trace 示例；面试能打开讲。

