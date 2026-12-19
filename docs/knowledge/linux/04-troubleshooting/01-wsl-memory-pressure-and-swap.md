# WSL 内存压力、swap 与卡死排查

> 领域/分类：`linux / 04-troubleshooting` ｜ 来源问题：2026-12-18 ｜ 难度：进阶 ｜ 状态：待复习
> 前置知识：无

## 1. 我当时的问题

- 原问题：执行 `code .` 打开 VS Code 后，WSL 窗口直接卡死，感觉硬盘被拉满；怀疑是 `scripts/test_Embedding.py` 触发了 VS Code 相关内容。
- 为什么问它：需要判断是磁盘写满、VS Code 扩展问题，还是 WSL 资源限制导致。

## 2. 一句话结论

不是磁盘写满，也不是空文件 `test_Embedding.py`（0 字节）导致。**根因是 WSL 只有约 4GB 内存（宿主机总共 8GB），
`code .` 启动 VS Code Server + Pylance/Copilot 等扩展后内存耗尽，1GB swap 被写满，内核不断回收/换页，
磁盘 I/O 被 swap.vhdx 打满，系统看起来像“磁盘拉满并卡死”。**

## 3. 原理展开

### 3.1 如何从日志确认（本次证据）

- 磁盘并未满：`df -h /` 显示根分区只用 7.8G / 1007G（1%）；`/mnt/c` 还有 51G 可用；日志没有 ENOSPC。
- 内存耗尽：`journalctl -b -1` 在内核日志中出现
  `kworker: page allocation failure: order:7 ...`，同时 `active_anon` ~2.0GB、`inactive_anon` ~1.2GB，
  `Free swap = 0kB`、`Total swap = 1048576kB`。
- 时间线吻合：`code .` 启动的 VS Code Server 日志时间 22:01、22:38，随后 22:40/22:41 出现 page allocation failure，
  WSL  uncleanly shut down（journal 提示 corrupted or uncleanly shut down）。
- 宿主机 `Win32_OperatingSystem` 显示总内存约 8GB，WSL 默认分配 50% ≈ 4GB；`.wslconfig` 没有自定义内存配置。
- `scripts/test_Embedding.py` 大小 0 字节，`~/.cache/huggingface` 不存在，尚未跑过模型下载。

### 3.2 为什么会“像磁盘满”

Linux 内存不足时会把匿名页换出到 swap；WSL 的 swap 是 Windows 侧 `swap.vhdx` 文件。内存越紧，
换页越频繁（thrashing），磁盘 I/O 被大量占用，窗口和终端响应极慢甚至卡死。此时 df 看磁盘可能还有空间，
但 I/O 已经饱和；如果 swap 文件所在的 C 盘也接近满，就真的会 ENOSPC。

### 3.3 排查命令

```bash
free -h                 # 看内存/swap 使用
df -h                   # 看文件系统空间
journalctl -b -1 -p warning --no-pager | tail -50   # 上次启动的内核警告
journalctl -b -1 --no-pager | grep -iE "oom|page allocation|swap|killed process"
docker stats --no-stream   # 看容器占用
ps -eo pid,rss,comm,args --sort=-rss | head        # 看用户进程
```

### 3.4 处理方向

1. **优先减内存**：在 WSL 远端禁用/卸载不用的 VS Code 扩展（Copilot Chat、GitHub PR、Codespaces、
   Remote Repositories、TypeScript Next、Git Graph 等），只保留 Python/Pylance/debugpy 等必要扩展。
2. **排除大目录**：项目 `.vscode/settings.json` 已把 `.venv`、`repos`、`data`、`__pycache__` 排除出文件监听、
   搜索和 Pylance 分析，避免 Pylance 扫描 1.8G 的 `.venv`。
3. **给 WSL 合理配额**：宿主机总共 8GB，可在 `C:\Users\<用户>\.wslconfig` 设置
   ```ini
   [wsl2]
   memory=5GB
   swap=2GB
   ```
   然后在 PowerShell 执行 `wsl --shutdown` 重启 WSL；不要盲目设得比 Windows 自身所需还大。
4. **按需启容器**：不用 MySQL 时 `docker compose stop mysql`，需要时再启动；避免同时常驻全部中间件。
5. 清理 Windows `%TEMP%` 下遗留的 `swap.vhdx`（需关闭 WSL 后）可选，能回收几 GB C 盘空间。

## 4. 与本项目的关系

- 本项目在 WSL 内同时运行 Docker + MySQL + Python（Embedding 模型）以及 VS Code Remote；
  在 8GB 宿主机上必须控制同时驻留的内存。
- 已在项目根目录添加 `.vscode/settings.json` 排除 `.venv` / `repos` 等目录。
- Docker 服务本身用 `mem_limit` 限制（MySQL 512m 等），但 VS Code 扩展不受容器限制，是主要变量。

## 5. 跨领域关联

- 主知识点：本篇
- 相关：`../../docker/03-engineering/01-registry-mirror-and-proxy.md`；
  cgroup 内存限制见 `../../docker/README.md`

## 6. 自测题

1. 为什么 WSL 卡死时 `df` 显示磁盘没满，但感觉磁盘被拉满？
2. `page allocation failure` 和 `Free swap = 0kB` 说明了什么？
3. VS Code Remote 的哪些组件运行在 WSL 内并消耗 WSL 内存？如何查看和减少？
4. `.wslconfig` 修改后为什么要 `wsl --shutdown`？

## 7. 常见误区 / 面试追问

- 误区：看到“卡死”先以为磁盘满；实际要先看 `free`、swap、dmesg/journal 的 OOM 或 page allocation 日志。
- 误区：只加 swap 就能解决；swap 在磁盘上，频繁换页只会让系统更卡。
- 追问：OOM killer 如何选择被杀进程？容器 `mem_limit` 与虚拟机内存限制的区别？
