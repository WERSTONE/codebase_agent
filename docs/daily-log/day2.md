## D2 · 2026-12-19（周六）· scanner + 指纹表 + 增量 diff

### 今日任务（来自 plan.md）

- [X] 【手敲】`src/indexing/scanner.py`：递归扫描 `.py`；跳过 `.git`、`.venv`、`venv`、`__pycache__`、`node_modules`；返回 `path / size_bytes / mtime / sha256`；SHA-256 分块读取。
  - 同步补 `src/config.py`（`os.getenv` + `load_dotenv()`，并在 `pyproject.toml` 中直接声明 `python-dotenv`）；
    mtime 统一存 naive 本地时间（`datetime.fromtimestamp(st.st_mtime)`）。
  - 冒烟验证：`sha ok: True`；`repos/flask` 扫描 83 个 `.py`；结果按 path 排序；全部为相对 POSIX 路径；
    在 `/tmp` 下 import `src.config` 后 `MYSQL_HOST` 成功从项目 `.env` 注入（2026-12-19）。
- [X] 【手敲】`src/storage/mysql.py`：连接封装 + `files` 表 DDL（含 `status`、`error_message`）。
  - 复核通过并实测：`init_db` 连续执行两次成功（幂等）；`SHOW TABLES` 返回 `files`；
    `DESCRIBE files` 8 个字段正确（`path` Key=UNI，`status` 为 enum 默认 indexed）。
  - 备注：验证时 MySQL 容器未启动，已用 `docker compose up -d mysql` 拉起并等至 healthy。
- [X] 【手敲】`src/indexing/fingerprint_store.py`：算 `added / changed / deleted`；状态流转：成功 `indexed`、失败 `failed`；删除先标 `deleted`，清理完成后再删记录；`failed` 下次重试。
  - 包含 `FingerprintRecord` / `DiffResult` / `compute_diff` + 5 个连库函数（list_records / upsert_success / mark_failed / mark_deleted / delete_record）。
  - 复核修复：`records[...]` 先取值再判存在导致 `KeyError`；`cur.commit()` 应为 `conn.commit()`；
    `mark_failed` SQL 缺 `UPDATE files`；`from_row` 和字典推导用属性访问 dict 应为 `r["path"]`。
- [X] 【手敲】`src/indexing/run.py` 骨架：`--repo` 参数；先跑「扫描 → diff → 更新指纹 → 打印三类数量」。
  - 实现 `process_file`（`--simulate-fail` 模拟失败）和 `clean_deleted` 两个占位钩子，后续 D3/D6/D9 接真实逻辑。
- [X] 【验收】连续跑两次：第二次 diff=0；`touch` 文件后 diff 仍为 0；改 1 个文件后 diff=1；制造解析失败后状态为 `failed` 且下次仍会重试。
  - 已全部实测，数字见下方「验收记录」。
- [X] 收尾：commit + 日志。

> 八股与 LeetCode 按用户安排押后集中做，不阻塞今日任务。

### 今日完成

- `src/config.py`：`Settings` + `os.getenv`，`pyproject.toml` 显式声明 `python-dotenv`；mtime 统一用 naive 本地时间。
- `src/indexing/scanner.py`、`src/storage/mysql.py`、`src/indexing/fingerprint_store.py`、`src/indexing/run.py` 完成并复核。
- 修复 review 发现的 bug：
  - `file_sha256` 返回 hash 对象 repr → 改 `hexdigest()`；
  - `load_dotenv()` 在 class 定义之后调用 → 移到 class 之前；
  - `scan_repo` 静默跳过 `OSError` 有误判 deleted 风险 → 改为异常直接抛出；
  - `compute_diff` 对新增文件 `records[path]` KeyError → 先判存在再用；
  - `cur.commit()` → `conn.commit()`（Cursor 无 commit）；
  - `mark_failed` SQL 缺 `UPDATE files`；`from_row` / 字典推导以属性访问 dict → 改 `r["path"]`。

### 验收记录

- scanner 冒烟（2026-12-19）：`sha ok: True`、`files: 83`、`sorted: True`、`all relative: True`。
- `mysql.py`：`init_db` 连跑两次幂等；`DESCRIBE files` 8 字段正确（`path` UNI，`status` enum 默认 indexed）。
- 增量验收（`python -m src.indexing.run --repo repos/flask`，表已 TRUNCATE）：
  - 首次：`added=83 changed=0 deleted=0 unchanged=0`；
  - 第二次：`added=0 changed=0 deleted=0 unchanged=83`；
  - `touch src/flask/app.py` 后：`added=0 changed=0 deleted=0 unchanged=83`（内容未变不触发变更）；
  - 改 `app.py` 内容后：`added=0 changed=1 deleted=0 unchanged=82`；
  - 改内容 + `--simulate-fail src/flask/app.py`：`FAILEDsrc/flask/app.py: simulated failure: src/flask/app.py`，
    库中 `status='failed'`、`error_message='simulated failure: src/flask/app.py'`；
    不带 simulate 再跑：`changed=1` 重试成功，库中恢复 `status='indexed'`、`error_message=None`；
  - 删除 `repos/flask/src/flask/typing.py` 后：`deleted=1`，库中该行已删，总行数 82；
  - 恢复测试改动并重跑两次后：diff=0、总行数 83（与原始 flask 对齐）。
- 备注：`simulate-fail` 只有目标文件进入 `changed`/`added` 列表时才会触发（已 indexed 且未变更的文件不会进入处理循环）。

### 今日知识沉淀

- [python -m 与 sys.path：为什么直接运行文件找不到 src 包](../knowledge/python/02-mechanism/01-python-m-flag-and-sys-path.md)
- [直接依赖与传递依赖：没声明的 python-dotenv 为什么能 import](../knowledge/python/03-engineering/02-transitive-dependencies.md)
- [配置加载时机与类属性求值：load_dotenv 放后面为何读到默认值](../knowledge/python/02-mechanism/02-env-loading-order-and-class-attribute-eval.md)

### 遇到的问题与解决

- 验证环境：MySQL 容器未启动导致 `Connection refused`，执行 `docker compose up -d mysql` 后恢复（最终需等 healthy）。
- `uv run src/indexing/run.py --repo repos/flask` 报 `ModuleNotFoundError: No module named 'src'`：
  直接跑文件时 `sys.path[0]` 是 `src/indexing`，绝对导入 `from src...` 找不到；
  正确命令：`.venv/bin/python -m src.indexing.run --repo repos/flask` 或 `uv run python -m src.indexing.run --repo repos/flask`。
  另 `--repos/flask` 参数写错，应为 `--repo repos/flask`。

### 八股主题

- ACID、事务特性、隔离性问题（押后）

### LeetCode 题目

- （押后）

### 今日 commit

- `606cef4 D2:scanner + 指纹表 + 增量diff`（已 push 到远程）

### 明天第一件事

- 进入 D3：先用最简 tree-sitter 示例打印 CST 根节点与 `function_definition` 范围，
  再写 `src/indexing/ast_parser.py`（提取函数 `name` / `qualified_name` / `file_path` / `start_line` / `end_line` / 参数 / docstring），
  并补 `tests/test_parser.py` 基础 case。
- 提示词见 README 第 11.3 节；八股、LeetCode 按用户安排押后集中做。
