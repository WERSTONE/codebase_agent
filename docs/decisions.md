# 技术决策与验证记录（decisions）

> 记录：选了什么、为什么选、代价是什么、验证结果与数字。
> 通用原理知识写在 `docs/knowledge/`；过程记录写在 `docs/daily-log/`。

## D1 · 2026-12-18

### 1. 本地中间件（docker-compose）

- **决定**：四个服务一次定义，按阶段启动（MySQL D2 → Neo4j D6 → Qdrant D9 → Redis D16）。
- **内存预算（估算值，待 `docker stats` 实测校准）**：MySQL 512m / Neo4j 768m / Qdrant 256m / Redis 48m，合计约 1.58Gi；
  原 8GB 宿主机（WSL 4GB）按阶段启动；现已迁移到 16GB 笔记本（WSL 7.7GB，2GB swap），内存压力缓解。
  相比计划建议值（320/640/192/48）上调了 MySQL/Neo4j/Qdrant，避免 MySQL 8 基线与 Neo4j JVM 非 heap 开销导致 OOM kill。
- **Neo4j 配置**：heap initial=max=256m，pagecache=128m。若启动 OOM，优先降低 heap/pagecache 或确认 limit。
- **Redis 配置**：容器内 `maxmemory 32mb` + `allkeys-lru`，避免接近 48m 上限被 OOM kill。
- **MySQL**：512m，buffer pool 64M、关闭 performance_schema；健康检查用 `mysqladmin ping`；`MYSQL_ROOT_HOST=%` 仅用于本地开发。
- **镜像拉取**：WSL 桥接模式无法用宿主机代理时，优先通过 `/etc/docker/daemon.json` 的 `registry-mirrors` 走镜像源（备用方案：显式 pull 镜像站后 `docker tag`）。
- **验证**：`docker compose config` 通过；MySQL 已启动 healthy，`docker stats` 实测约 149.5MiB / 512MiB（迁移后新机空闲态）；
  四个镜像（mysql:8.0 / neo4j:5.26-community / qdrant/qdrant:latest / redis:7-alpine）已本地拉取就绪；其余服务与负载峰值待后续实测。

### 2. LLM provider（opencodego）

- **决定**：OpenAI 兼容接口，环境变量 `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL`。
- **候选配置**：`LLM_BASE_URL=https://opencode.ai/inference/go/openai/v1`，`LLM_MODEL=deepseek-v4.1-flash`。
- **验证结果（2026-12-19）**：普通对话成功（约 3043ms）；结构化输出成功（`Route(route='content')`，约 2053ms）。
- **注意**：opencodego 的 OpenAI 兼容接口要求请求头 `x-opencode-session`（缺失时 400：`Request is missing x-opencode-session and cannot be routed efficiently`）。
  `scripts/test_LLM.py` 通过 `default_headers={"x-opencode-session": "codebase-agent-d1"}` 传入；后续统一在 `services/llm.py` 配置。
- **降级方案**：结构化输出已可用，无需降级；保留 JSON 模式 + Pydantic 校验作为异常处理备选。

### 3. Embedding（本地）

- **决定**：`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`，384 维，本地 CPU 推理。
- **理由**：支持中文问句检索英文代码；本机有 CPU 推理能力（无需 GPU）。
- **验证结果（2026-12-19，迁移后笔记本）**：经 `HF_ENDPOINT=https://hf-mirror.com` 首次下载并加载，输出 shape `(2, 384)`；
  首次含下载 `load_s=159.92`、`encode_s=0.23`；离线二次加载 `load_s=2.87`、`encode_s=0.071`；
  模型缓存约 458MB（`~/.cache/huggingface`）。中文问句 + 英文代码均能正常编码。
- **风险/降级**：内存紧张或下载受限时，考虑 `fastembed` + `BAAI/bge-small-zh-v1.5`（512 维，ONNX），并记录跨语言召回局限。
- **模型更新评估（2026-12-18）**：
  - 先用计划基线 `paraphrase-multilingual-MiniLM-L12-v2`（384 维，轻量、支持中文问英文代码），保证 D1 落地与 D10 指标有基线；
  - 候补 `intfloat/multilingual-e5-small`（384 维、体积相近、多语言检索更新，需要 `query:` / `passage:` 前缀）——D10 若 baseline hit@1/MRR 不理想可替换；
  - `BAAI/bge-m3`（1024 维、参数大、常驻内存高）和 `multilingual-e5-base`（768 维、~1.1GB）在 3.8Gi CPU 环境下不优先；
  - 换模型必须重建 Qdrant collection 并重算向量，collection 名带模型版本与维度。

### 4. 配置读取方式

- **决定**：使用 `pydantic-settings`（`BaseSettings` + `SettingsConfigDict(env_file=".env")`）读取配置；
  `.env` 不提交，仅提交 `.env.example`。
- **参考**：hello-agents 中使用 `python-dotenv` 的 `load_dotenv()` 也能工作，但本项目用 pydantic-settings
  可同时获得类型转换与字段校验。
- **备注**：`.env.example` 曾在迁移/改名时丢失，已恢复；`.env` 仍不入 git。

### 5. 基准仓库克隆

- **决定**：GitHub 直连不可用，使用 `https://gh-proxy.com/https://github.com/pallets/flask.git` 镜像克隆。
- **命令**：`git clone --depth 1 https://gh-proxy.com/https://github.com/pallets/flask.git repos/flask`
- **结果**：83 个 `.py` 文件，commit `49943b5 add versionchanged for ctx signature change (#6176)`。
- **备注**：`repos/` 已加入 `.gitignore`；若后续需要完整历史可 `git fetch --unshallow`。

### 6. GPU 与 Embedding 设备选择（2026-12-19）

- **实测环境**：新笔记本 WSL2 可通过 `/dev/dxg` + `nvidia-smi` 识别到 `NVIDIA GeForce MX450`，显存 **2048MiB**
  （当前占用约 61MiB），驱动 596.49 / 驱动侧 CUDA 13.2；WSL 里 `nvidia-smi` 可用。
- **当前 PyTorch**：`torch 2.16.0+cpu`（`torch.version.cuda is None`，`torch.cuda.is_available() == False`），
  `pyproject.toml` 中 `torch` 源指向 `https://download.pytorch.org/whl/cpu`。
- **CPU benchmark**（`paraphrase-multilingual-MiniLM-L12-v2`，缓存加载，batch_size=32）：
  32 条短代码片段 0.360s（88.9 条/s），64 条 0.610s（105.0 条/s）；按 flask 规模（约几百至几千块）估算，
  全量向量化在 CPU 上几十秒内可完成。
- **决定**：**暂不换 CUDA 版 torch，Embedding 继续用 CPU**；理由：MX450 仅 2GB 显存，PyTorch CUDA 上下文 +
  模型 + 激活容易逼近显存上限；CPU 吞吐已够用；当前 C 盘仅剩约 26GB，CUDA wheel 与解压体积较大；
  `pyproject.toml` 需改 torch 源并重装，收益有限。
- **Embedding 模型**：继续用 384 维的 `paraphrase-multilingual-MiniLM-L12-v2`；2GB 显存也不适合更大的
  bge-m3（约 2.2GB）/ e5-base（约 1.1GB），D10 若召回指标不佳优先换 `multilingual-e5-small`（384 维）并重建 collection。
- **何时重试 GPU**：若 Qdrant 建库或批量编码成为瓶颈，再改 CUDA wheel、确认 `torch.cuda.is_available()`，
  用 `device="cuda"`、小 batch_size 监控显存。仅当长稳运行且不 OOM 才保留。

## D2 · 2026-12-19

### 1. 配置文件与 `.env` 加载

- **决定**：`src/config.py` 用 `python-dotenv` 的 `load_dotenv()` + `os.getenv` 读取配置；
  `python-dotenv` 在 `pyproject.toml` 显式中声明为直接依赖（`python-dotenv>=1.2.4`，`uv.lock` 同步更新）。
- **理由/背景**：此前它能 import 只是因为 `pydantic-settings` 的传递依赖把它带进来（`python-dotenv>=1.2.2`）；
  未声明的传递依赖不稳定，显式声明后契约清晰。`load_dotenv()` 必须放在 `Settings` 类定义之前，
  类属性表达式在 class 定义时求值，放在后面会导致 `.env` 尚未加载、字段全部使用默认值。
- **验证**：在 `/tmp` 目录 import `src.config` 后 `MYSQL_HOST` 仍从项目 `.env` 正确注入（python-dotenv 从调用源码目录向上查找 `.env`）；
  若后续换用 `pydantic-settings` 的 `env_file`，需显式写项目根绝对路径，因为它是 cwd 相对。

### 2. 时间字段统一约定

- **决定**：`mtime` 与 `last_indexed_at` 全项目统一存 **naive 本地时间**（`datetime.fromtimestamp(st.st_mtime)` / `datetime.now()`），与 MySQL `DATETIME`（不带时区）一致。
- **代价/注意**：不做跨时区迁移；若未来部署到其他时区需重新评估。`mtime` 仅做诊断展示，**不参与增量判断**（增量只比 `sha256`）。

### 3. scanner 读取失败策略：fail fast

- **决定**：`scan_repo` 对 `stat()` / 读取哈希过程中出现的 `OSError` 直接抛出，不静默跳过（review 时去掉了 `except OSError: continue`）。
- **理由**：若扫描静默跳过读失败的文件，`fingerprint_store.compute_diff` 会把它当成「磁盘已无」归入 `deleted`，后续 D6/D9 清理会误删它的图节点与向量；读失败不能和已删除混淆。

### 4. 增量 diff / 状态机约定

- **决定**：
  - `compute_diff` 是纯函数：`added`（库无）、`changed`（sha 不同或 `status != 'indexed'`：含 `failed` 重试与 `deleted` 后文件恢复）、`unchanged`（sha 相同且 `indexed`）、
    `deleted`（库里有记录但磁盘没有的路径，语义是「待清理路径集合」，含此前清理失败的 `deleted` 记录）。
  - `mark_failed` 同步写入最新 `sha256/size_bytes/mtime` 并把 `status='failed'`、写 `error_message`；下次扫描因 `status != 'indexed'` 进入 `changed` 重试（即使 sha 相同）。
  - 删除流程：`mark_deleted` → 占位清理钩子 → 成功后 `delete_record`；清理失败保持 `deleted` 记录，下次扫描重新进入 `deleted` 列表重试。
  - 每个写函数各自 `conn.commit()`；单文件处理失败不阻塞其它文件。
- **验证结果**（`repos/flask`，表先 TRUNCATE）：
  第一次 `added=83`；第二次 `added=0 changed=0 deleted=0 unchanged=83`；`touch` 后仍 `unchanged=83`；改 1 文件 `changed=1 unchanged=82`；
  `--simulate-fail` 后库中该行 `status='failed'` + `error_message` 非空，再跑（不带 simulate）`changed=1` 重试恢复 `indexed`；删除 1 文件 `deleted=1` 且行被删除。
  `simulate-fail` 仅在目标文件进入 `changed`/`added` 列表时触发。

### 5. 运行入口命令

- **决定**：统一用 `python -m src.indexing.run --repo repos/flask`（或 `uv run python -m src.indexing.run --repo repos/flask`）；
  不使用 `uv run src/indexing/run.py`（直接跑文件时 `sys.path[0]` 是 `src/indexing`，绝对导入 `from src...` 报 `ModuleNotFoundError: No module named 'src'`，已实测）。

## D4 · 2026-12-21

### 1. 同文件调用过滤与解析口径

- **过滤规则**（`ast_parser.extract_calls`）：
  - 只保留函数 `body` 内的 `call`，模块顶层、类体、装饰器/默认参数表达式中的调用第一版跳过；
  - 裸名字在 `dir(builtins)` 中（如 `print`、`len`）视为内置函数过滤；
  - 简化的自调用过滤：当前函数短名等于 `callee_raw`（`f()` 内调 `f()`），或 `callee_raw` 为 `self.<当前方法>` / `cls.<当前方法>`；
  - `call_graph_builder.resolve_call` 再兜底跳过解析出的 `callee == caller` 自环（如 `A.m` 内显式调 `A.m()`）。
- **同文件解析规则**：
  - 裸名字：在 `entry.functions` 精确匹配 → `same_file`；否则在 `entry.imports` → `unresolved_cross_file`；再否则 `unresolved_unknown`；
  - `self.m` / `cls.m`：取 caller 的最长类前缀（`A.Inner.k` → `A.Inner`），拼 `类.m` 查函数表；找不到为 `unresolved_attribute`；
  - 带点名字：先按 `qualified_name` 精确查（如 `A.m`）；否则首段是类 → `unresolved_attribute`，首段是 import 别名 → `unresolved_cross_file`，其他 → `unresolved_attribute`（如 `obj.method`）；
  - 含 `(` 或 `[` 的复杂表达式 → `unresolved_dynamic`。
- **不做的内容**：跨文件 import 解析留到 D5；不做类型推导/继承分析/动态调用，`obj.method()` 等保留为 unresolved。

### 2. 同文件调用 precision 抽样

- **指标口径**：从 JSONL 中 `resolution == "same_file"` 的边里均匀随机抽样 20 条，人工核对
  「源码行确实是该调用、caller 确实是当前函数、callee 解析目标正确」，`precision = TP / 20`。
- **抽样命令/参数**：`random.Random(2026).sample(same_file_edges, 20)`，按 `(file, line, caller, callee_raw)` 排序；
  数据源 `data/d4_call_edges.jsonl`（flask `src` 包 24 个 `.py`，共 845 条记录，其中 `same_file=125`、
  `unresolved_attribute=350`、`unresolved_cross_file=248`、`unresolved_dynamic=70`、`unresolved_unknown=52`）。
- **结果**：20/20 正确，**precision = 1.00（20/20）**。
- **样本明细**（全部 TP）：

| # | 位置 | caller | callee_raw | 解析结果 |
|---|---|---|---|---|
| 01 | flask/app.py:1049 | Flask.full_dispatch_request | self.preprocess_request | Flask.preprocess_request |
| 02 | flask/app.py:1053 | Flask.full_dispatch_request | self.handle_user_exception | Flask.handle_user_exception |
| 03 | flask/app.py:1658 | Flask.wsgi_app | self.full_dispatch_request | Flask.full_dispatch_request |
| 04 | flask/cli.py:424 | AppGroup.command.decorator | with_appcontext | with_appcontext |
| 05 | flask/debughelpers.py:153 | explain_template_loading_attempts | _dump_loader_info | _dump_loader_info |
| 06 | flask/json/tag.py:314 | TaggedJSONSerializer._untag_scan | self.untag | TaggedJSONSerializer.untag |
| 07 | flask/json/tag.py:323 | TaggedJSONSerializer.dumps | self.tag | TaggedJSONSerializer.tag |
| 08 | flask/sansio/app.py:325 | App.__init__ | self.make_aborter | App.make_aborter |
| 09 | flask/sansio/app.py:475 | App.jinja_env | self.create_jinja_environment | App.create_jinja_environment |
| 10 | flask/sansio/app.py:694 | App.template_filter.decorator | self.add_template_filter | App.add_template_filter |
| 11 | flask/sansio/app.py:801 | App.template_global | self.add_template_global | App.add_template_global |
| 12 | flask/sansio/blueprints.py:321 | Blueprint.register | self.make_setup_state | Blueprint.make_setup_state |
| 13 | flask/sansio/blueprints.py:466 | Blueprint.app_template_filter | self.add_app_template_filter | Blueprint.add_app_template_filter |
| 14 | flask/sansio/blueprints.py:638 | Blueprint.teardown_app_request | self.record_once | Blueprint.record_once |
| 15 | flask/sansio/scaffold.py:309 | Scaffold.query | self._method_route | Scaffold._method_route |
| 16 | flask/sansio/scaffold.py:661 | Scaffold.register_error_handler | self._get_exc_class_and_code | Scaffold._get_exc_class_and_code |
| 17 | flask/sessions.py:373 | SecureCookieSessionInterface.save_session | self.get_signing_serializer | SecureCookieSessionInterface.get_signing_serializer |
| 18 | flask/templating.py:71 | DispatchingJinjaLoader._get_source_explained | self._iter_loaders | DispatchingJinjaLoader._iter_loaders |
| 19 | flask/templating.py:91 | DispatchingJinjaLoader._get_source_fast | self._iter_loaders | DispatchingJinjaLoader._iter_loaders |
| 20 | flask/testing.py:216 | FlaskClient.open | self._copy_environ | FlaskClient._copy_environ |

- **误判原因**：本次 20 条样本中未发现误判（0 FP）；不代表所有边无误判。已知风险：
  - 内置同名遮蔽会被简化过滤误删（漏检，不影响已产出边的 precision）；
  - 类方法中裸名 `m()` 被简化规则当作自调用过滤（漏检风险）；
  - `self.m()` 假定 `self` 是当前类实例（若约定被破坏或动态替换属性可能误判）；
  - 同名嵌套函数/局部变量遮蔽同名模块函数时，裸名字解析可能误判。
- **已知漏检原因**：默认参数/装饰器表达式（默认参数被跳过）、跨文件 import（248 条 unresolved_cross_file）、
  无类型推导的 `obj.method()`（350 条 unresolved_attribute 中大部分）、动态/复杂调用（70 条 unresolved_dynamic）、
  同文件找不到的裸名字（52 条 unresolved_unknown）、继承/super()/getattr/别名链/动态 import。


## D5 · 2026-12-22

### 1. M1/D5 索引范围：只索引包根下的可导入文件

- **决定**：以**可导入包根**为 `root`（flask 为 `repos/flask/src`），只索引 `root` 下的 `.py` 文件；
  包外文件（`tests/`、`examples/`、`docs/conf.py`）不在 D5 范围，显式过滤并打印跳过数量。
- **理由**：模块名必须和源码里的 import 字符串对得上。flask 是 src-layout，`src/flask/__init__.py` 存在，
  用 `root=repos/flask/src` 得到 `flask.app` / `flask.globals`，与 `from flask.globals import ...` 完全一致；
  若用仓库根做 root 会得到 `src.flask.app`，所有 import 都对不上。整仓 83 个 `.py` 里仅 24 个属于 `src/flask`。
- **代价 / 边界**：`tests/` 与 `examples/` 中的调用边不统计（写进 limitations）；`module_name_from_path`
  对不在 root 下的路径显式抛 `ValueError`，避免静默算出错误模块名；root 由调用方显式传入
  （`--root` / 函数参数），不做自动探测（避免把 `tests/test_apps/*` 的 `__init__.py` 误判成包根）。

### 2. 跨文件解析的 resolution 分类与判定规则

- **resolved（3 类）**：
  - `same_file`：D4 原有逻辑（同文件优先，不受 import 影响）；
  - `cross_file_import`：`from m import f [as g]` 后的裸名 `f()` / `g()`；
  - `cross_file_module_attr`：`import m [as a]` 后的 `m.f()` / `a.f()`（**仅 2 段**）。
- **unresolved（按原因细分，便于说清覆盖率口径）**：
  - 保留 D4：`unresolved_attribute`（`obj.method` 等）、`unresolved_dynamic`（含 `(`/`[` 的复杂表达式）、
    `unresolved_unknown`（同文件找不到且不是 import 来的）、`unresolved_cross_file`（兜底：import 形态但不在上述可解析形态，如 `from x import *`、`import a.b` 未绑定到模块本身）；
  - 新增：`unresolved_external`（目标模块不在索引，且目标顶层包 ≠ 任一已索引模块的顶层包，如 `os`/`click`/`werkzeug`）；
    `unresolved_import_missing`（目标模块不在索引但同顶层包，如相对导入指向未索引模块，或模块在索引但符号不存在）；
    `unresolved_not_function`（符号存在但是类/变量/子模块，如 `Flask(...)`、`request`）；
    `unresolved_chain`（3 段及以上，如 `a.b.f()`、`alias.Class.method()`）。
- **判定顺序**：同文件层（D4）先跑；只有返回 `unresolved_cross_file` 时才进入跨文件层。
  模块别名（`target_symbol is None`）只接受 2 段调用；`target_symbol` 非空只接受裸名调用。
  符号查找：先在 `functions`，再在 `classes` → 非函数的已有符号判 `unresolved_not_function`；都不在 → `unresolved_import_missing`。
- **为什么区分 external**：外部库函数不可能在仓内建边，把它们混进「解析失败」会低估内部覆盖率，
  也让 unresolved 分布失去指导意义（要不要继续写解析器，看的是仓内未解析）。

### 3. 跨文件调用边的标识口径

- **决定**：JSONL 保留 D4 全部字段（`caller/callee_raw/file/line/callee/callee_file/resolution`），
  **新增 `callee_module`**；`callee` 仍是「目标模块内的 qualified_name」（如 `Flask.full_dispatch_request`），
  `callee_file` 是目标文件绝对路径。
- **取值**：`same_file` 时 `callee_module` = 当前模块；跨文件时 = 目标模块；未解析时为 `null`。
- **理由**：调用边唯一键应为 `(module, qualified_name)`；`callee` 保持模块内名字便于人工核对源码。
  D6 写 Neo4j 时再用 `f"{callee_module}:{callee}"` 作为全局 `qualified_name`（满足 UNIQUE 约束）。
- **代价**：D4 的 JSONL schema 增一列（向后兼容，读取方可忽略）；D4 测试里断言完整记录的用例需补字段。

### 4. 覆盖率指标口径（D5 / M1）

- **total**：`extract_calls` 过滤内置函数与自调用后的调用点总数 = JSONL 记录数（含 unresolved）。
- **resolved**：`same_file + cross_file_import + cross_file_module_attr`。
- **两个覆盖率**（都写入 `data/index_stats.json`）：
  - `coverage = resolved / total`（含外部库调用的总覆盖率，偏保守）；
  - `internal_coverage = resolved / (total - unresolved_external)`（仓内可解析覆盖率，对应计划里
    「直接 import 场景目标 ≥ 0.6」的口径）。
- **分别输出**：`same_file` 与 `cross_file` 数量、`resolution_counts`、`unresolved_counts`（按原因）、
  `unresolved_share`（各原因占 total 比例，2 位小数占比在文档里展示）。
- **修正 D4 分类**：`test_unresolved_reasons_are_preserved` 里 `os.func()` 与相对导入 `.other` 的预期
  随分类细化更新为 `unresolved_external` / `unresolved_import_missing`（预期变化，非回归）。

### 5. D5 验证结果（2026-12-22，flask `src` 包）

- **测试**：`uv run pytest -q`（或 `.venv/bin/python -m pytest -q`）= **46 passed**（D4 30 + 跨文件 11 + 统计 2 + 查询 3）。
- **范围口径**：`--repo repos/flask --root repos/flask/src` → `files=24`、`skipped_outside_package=59`（83 = 24 + 59，与 D4 基线一致）；
  `modules=24`、`functions=363`、`classes=53`（与 D4 冒烟数字一致）。
- **产物**：`data/functions.jsonl`（363 行）、`data/call_edges.jsonl`（845 行）、`data/index_stats.json`；
  均为 gitignore 的输出产物，可复跑命令：
  `.venv/bin/python -m src.indexing.build_index --repo repos/flask --root repos/flask/src --out-dir data`。
- **调用边总数守恒**：`total=845`，与 D4 相同（D5 只重分类，不新增/丢失调用点）。
- **解析结果与覆盖率**：
  - `resolved=141`（`same_file=125` + `cross_file=16`），`unresolved=704`；
  - `coverage = 141/845 = 0.1669`；`internal_coverage = 141/(845-112) = 0.1924`（分子/分母口径见 §4）；
  - `resolution_counts`：`same_file=125`、`cross_file_import=16`、`cross_file_module_attr=0`、
    `unresolved_attribute=408`、`unresolved_external=112`、`unresolved_dynamic=70`、
    `unresolved_chain=55`、`unresolved_unknown=52`、`unresolved_not_function=7`、`unresolved_import_missing=0`。
  - `unresolved_share`（占 total）：attribute 0.4828、external 0.1325、dynamic 0.0828、chain 0.0651、unknown 0.0615、not_function 0.0083。
- **D4 → D5 账目**：D4 的 248 条 `unresolved_cross_file` 全部被拆分：16 → `cross_file_import`（已解析）、
  112 → `unresolved_external`、55 → `unresolved_chain`、7 → `unresolved_not_function`、58 → `unresolved_attribute`；
  D4 其余类别（same_file 125 / attribute 350 / dynamic 70 / unknown 52）不变（attribute 净增 58）。
- **为什么 `cross_file` 只有 16、且没有 `cross_file_module_attr`**：flask 源码几乎全部用
  `from .helpers import ...` 形态；`import 模块` 形态多为外部库（`os` / `inspect` / `weakref` / `click` 等）
  或链式调用（`os.path.join`），因此解析成功的跨文件边全是 `from ... import` 形态；
  外部库调用占 112 条被单列为 `unresolved_external`。
- **`unresolved_chain` 构成**：55 条全部是外部模块多级属性（`os.path.join` 44、`importlib.*` 7、`sys.*` 2、`werkzeug.*` 2）；
  **仓内多级链 0 条**——若要继续提高覆盖率，优先级是 `unresolved_attribute`（408，主要是 `obj.method()`/`self.config.get` 无类型推导与 `cli.*`），
  而不是 chain。
- **资产 credibility（precision）**：
  - `same_file`：沿用 D4 抽样 `20/20 = 1.00`（本轮重跑产物字段只增 `callee_module`，同文件解析逻辑未改）；
  - `cross_file`：flask 共 16 条 `cross_file_*` 边**全量人工核对**（文件:行 → 源码调用 → 目标模块函数存在性），
    16/16 正确，**precision = 1.00**；示例：`flask/app.py:408 Flask.send_static_file -> send_from_directory`
    → `flask.helpers.send_from_directory`（函数在 helpers.py:543 定义）、`flask/sansio/app.py:516 -> find_package`
    → `flask.sansio.scaffold.find_package`（scaffold.py:762）。
- **`data/call_edges.jsonl` 字段**：`caller / callee_raw / file / line / callee / callee_file / callee_module / resolution`
  共 8 字段（原 7 字段兼容，新增 `callee_module`：same_file 填当前模块、跨文件填目标模块、unresolved 为 `null`）。
- **M1 查询验证**（`python -m src.indexing.query`）：
  - `--function get_debug_flag --direction callers` → 4 条（`flask/app.py:723`、`flask/cli.py:369/972`、`flask/sansio/app.py:493`），均为 `cross_file_import`；
  - `--function Flask.run --direction callees` → 13 条（含 `cross_file_import`、`unresolved_external`、`unresolved_attribute`、`unresolved_unknown` 与 `unresolved_chain` 混合），未解析边正常保留。
- **已知限制（D5 范围）**：
  - 仅索引包根（`src/flask`，24 个文件），`tests/`、`examples/`、`docs/` 共 59 个文件不在统计范围；
  - 仅解析直接 import 两种形态；`import a.b` 后 `a.b.f()`（三段）、`from m import f` 后 `f.attr()`、别名链/星号导入/动态 import/类型推导均不做（见上述 unresolved 分类）；
  - `lookup_import_target` 对「模块在索引、符号缺失」与「模块不存在但顶层包在索引」统一记 `unresolved_import_missing`；
  - `unresolved_external` 依赖「顶层包名不在索引顶层包集合」判断（flask 场景准确；若仓库存在与外部库同名的本地包可能误分）。
