## D1 · 2026-12-18（周五）· 环境收口 + 模型接入

### 今日完成（截至检查时）

- [X]  Docker 免 sudo：当前用户 `werstone` 已在 `docker` 组（gid 986），`docker ps` 无需 `sudo`。
- [X]  依赖补齐与导入冒烟：`pyproject.toml` + `uv.lock` 已就绪；`.venv` 为 Python 3.11.18；
  `fastapi` / `langchain-openai` / `langgraph` / `neo4j` / `pydantic` / `pydantic-settings` /
  `pymysql` / `pytest` / `qdrant-client` / `redis` / `sentence-transformers` / `streamlit` /
  `torch(2.16.0+cpu)` / `tree-sitter` / `tree-sitter-python` / `uvicorn` 导入全部成功。
- [X]  tree-sitter 冒烟：成功解析 `def f(a): return a`，根节点 `module`，`has_error=False`。

### 待完成（今日剩余）

- [X]  补全 `docker-compose.yml`：四个服务（MySQL 512m / Neo4j 768m / Qdrant 256m / Redis 48m，
  计划建议值上调，待 `docker stats` 实测）、healthcheck、Neo4j heap 256m + pagecache 128m、volume、端口；
  `docker compose config` 校验通过。
- [X]  补 `.env.example` 与 `docs/decisions.md`：`.env` 已填入真实 Key；迁移后发现 `.env.example` 丢失已恢复；
  `docs/decisions.md` 已更新 LLM/Embedding 验证结果。
- [X]  克隆基准仓库 `flask` 到 `repos/flask`（经 `gh-proxy.com` 镜像，`--depth 1`，83 个 `.py`，commit `49943b5`）；
  `.gitignore` 已补 `.env`、`repos/`、`data/`。
- [X]  最小闭环验证：
  - [X] MySQL：容器 healthy，PyMySQL 连接返回 `('8.0.46', 'codebase_agent')`；
  - [X] opencodego 普通对话（3043ms）+ 结构化输出（2053ms，`route='content'`）各 1 次；
    注意接口需要请求头 `x-opencode-session`，已在 `scripts/test_LLM.py` 中补充；
  - [X] 本地 Embedding：shape `(2, 384)`；首次含下载 `load_s=159.92`/`encode_s=0.23`，
    离线二次加载 `load_s=2.87`/`encode_s=0.071`，缓存约 458MB。
- [ ]  八股：MySQL 索引（B+ 树、聚簇/二级索引、回表、覆盖索引、最左前缀）。
- [ ]  LeetCode ×2（建议：两数之和、有效的括号）。
- [ ]  收尾：补填本日志的八股/LeetCode 内容；首次 `git commit` 已完成（`237d9cf D1: 环境收口与模型接入`）；
  git 身份已配置（WERSTONE / 3529774493@qq.com）。

### 环境检查记录（2026-12-19 迁移到 16GB 笔记本后）

- 新环境：WSL2 Ubuntu 26.04，内存 7.7Gi（可用约 6.9Gi）、8 CPU、swap 2Gi；内存压力较旧机（3.8Gi）明显缓解。
- 依赖导入冒烟全部成功（Python 3.11.18；`.venv` 随镜像迁移后可用）。
- 四个 Docker 镜像已就绪（mysql / neo4j / redis / qdrant）；MySQL 容器 Up (healthy)，
  `docker stats` 实测 149.5MiB / 512MiB；`scripts/test_mysql.py` 返回 `('8.0.46', 'codebase_agent')`。
- `scripts/test_LLM.py` 验证通过（需 `x-opencode-session` 请求头）；`scripts/test_Embedding.py` 验证通过，模型已缓存。
- `git log`：仓库尚无任何提交；`user.name=WERSTONE` / `user.email=3529774493@qq.com` 已配置。
- `repos/flask` 已克隆（83 个 `.py`，commit `49943b5`）；`.env.example`、`docs/decisions.md`、`.vscode/settings.json` 已就绪。
- GPU 检查：WSL `nvidia-smi` 可识别 MX450（2048MiB 显存，驱动 596.49 / CUDA 13.2）；
  但 torch 为 `2.16.0+cpu`（`torch.cuda.is_available() == False`）。CPU encode 实测 32 条 0.360s、
  64 条 0.610s（约 89–105 条/s），决定暂不换 CUDA torch，Embedding 继续用 CPU（详见 `docs/decisions.md` 第 6 节）。

### 今日知识沉淀

- 初始化知识库：`docs/knowledge/README.md`（领域 → 分类 → 文档三层结构，四个固定分类）。
- [AGENTS.md 与上下文文件加载](../knowledge/ai-coding-agent/01-basics/01-agents-md-and-context-files.md)
- [docker run 与 docker compose 的关系](../knowledge/docker/01-basics/01-docker-run-vs-compose.md)
- [.env、环境变量与密钥管理](../knowledge/python/03-engineering/01-env-file-and-secrets.md)
- [Git 提交身份与 GitHub 认证](../knowledge/git/01-basics/01-identity-vs-authentication.md)
- [sentence-transformers 本地模型加载与下载](../knowledge/llm/03-engineering/01-local-embedding-download.md)
- [Docker 镜像源替换与代理配置](../knowledge/docker/03-engineering/01-registry-mirror-and-proxy.md)
- [GitHub 无法直连时的仓库克隆方式](../knowledge/git/03-engineering/01-github-clone-mirror.md)
- [WSL 内存压力、swap 与卡死排查](../knowledge/linux/04-troubleshooting/01-wsl-memory-pressure-and-swap.md)

### 遇到的问题与解决

- opencodego 接口调用报 400 `missing x-opencode-session`：补上 `default_headers={"x-opencode-session": ...}` 后恢复正常。
- 迁移后 `.env.example` 丢失（应是把原文件改名成了 `.env`），已重新创建占位模板。
- WSL 无法使用宿主机代理：Docker 镜像改为从镜像站 pull 后重打 tag（用户完成）；
  GitHub 直连不通，改用 `gh-proxy.com` 前缀镜像克隆 flask（`git ls-remote` 实测 gh-proxy / gitee / gitclone 可用）。
- 容器内存限制从计划建议值上调为 MySQL 512m / Neo4j 768m / Qdrant 256m / Redis 48m（估算值，待 `docker stats` 实测）。
- `code .` 导致 WSL 卡死：根因不是磁盘满（根分区仅用 7.8G/1007G，无 ENOSPC），也不是空的 `test_Embedding.py`；
  日志显示宿主机 8GB、WSL 默认 4GB 内存耗尽且 1GB swap 用满（`page allocation failure`、`Free swap = 0kB`），
  疑似 VS Code Server 扩展（Pylance/Copilot 等）叠加 MySQL 容器导致。已添加 `.vscode/settings.json`
  排除 `.venv`/`repos`/`data`，后续需禁用或卸载 WSL 远端无用扩展，并视情况配置 `.wslconfig`（如 memory=5GB/swap=2GB）。

### 八股主题

- MySQL 索引（待完成）

### LeetCode 题目

- （待完成）

### 今日 commit

- `237d9cf D1: 环境收口与模型接入`

### 明天第一件事

- 补完八股与 LeetCode 后更新日志并提交；随后进入 D2（`src/indexing/scanner.py` + 指纹表）。
