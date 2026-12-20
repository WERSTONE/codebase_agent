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
