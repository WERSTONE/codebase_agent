# GitHub 无法直连时的仓库克隆方式

> 领域/分类：`git / 03-engineering` ｜ 来源问题：2026-12-18 ｜ 难度：入门 ｜ 状态：已掌握
> 前置知识：`../01-basics/01-identity-vs-authentication.md`

## 1. 我当时的问题

- 原问题：WSL 里没有可用代理，`git clone https://github.com/pallets/flask.git` 网络不通，有没有其他办法？
  后续追问：如果拉取都不通，以后怎么 push？`gh-proxy.com` 是官方服务吗？
- 为什么问它：D1 需要把基准仓库 flask 克隆到 `repos/flask`，后续索引与评测都依赖它。

## 2. 一句话结论

不是只能直连 GitHub。常见办法：**用 GitHub 加速镜像前缀**（如 `https://gh-proxy.com/https://github.com/...`）、
用 Gitee/GitClone 等镜像站、或用 git 的 `url.insteadOf` 永久改写；克隆时加 `--depth 1` 减少流量。
关键是选一个当前**实测可达**且尽量同步上游的镜像，并记录下实际 commit。

## 3. 原理展开

### 3.1 镜像克隆的几种形态

1. **代理前缀（推荐，保留上游 commit）**
   ```bash
   git clone --depth 1 https://gh-proxy.com/https://github.com/pallets/flask.git repos/flask
   ```
   本质是反向代理转发 GitHub 的 git 协议请求，仓库内容与上游一致。
2. **第三方镜像站同步**
   ```bash
   git clone --depth 1 https://gitee.com/mirrors/Flask.git repos/flask
   git clone --depth 1 https://gitclone.com/github.com/pallets/flask.git repos/flask
   ```
   可能滞后于上游，提交历史或默认分支可能不同；适合只要源码、不要求特定 commit 的场景。
3. **下载压缩包**
   ```bash
   curl -L -o flask.tar.gz https://gh-proxy.com/https://github.com/pallets/flask/archive/refs/heads/main.tar.gz
   ```
   没有 `.git` 历史，但有源码。
4. **永久改写 git URL**（全局配置，谨慎）
   ```bash
   git config --global url."https://gh-proxy.com/https://github.com/".insteadOf "https://github.com/"
   ```
   之后所有 GitHub 克隆都走镜像；镜像失效时记得 `--unset`。

### 3.2 镜像站是什么性质？能用来 push 吗？

- `gh-proxy.com` 这类是**第三方公益/社区加速代理**，不是 GitHub 官方服务；原理是反向代理 GitHub 的下载/克隆请求。
  同类还有 `ghproxy.net`、`ghfast.top`、Gitee 镜像同步等，可用性会变化。
- 风险：第三方能看到请求；**不要用于私有仓库、不要输入任何凭证**；只用于公开仓库下载，并尽量记录 commit hash 校验一致性。
- **不能用于 `git push`**：代理一般只转发读请求，`receive-pack`（推送）不走这类加速；推送必须走能双向通信的真实 GitHub 链路。

### 3.3 推送（push）怎么办

推送和克隆一样需要能到达 GitHub 的网络，常见方式：

1. **直连**：若本机网络能到 `github.com:443` / `github.com:22`，直接用 HTTPS 或 SSH 即可；
   本次实测同一环境曾直连失败、之后又恢复，说明链路可能不稳定。
2. **给 git 配代理**（WSL 能访问宿主机代理时）：
   ```bash
   git config --global http.proxy http://<host-ip>:<port>
   git config --global https.proxy http://<host-ip>:<port>
   ```
   需要宿主机代理允许 LAN 连接、防火墙放行；用 `curl -x http://<host-ip>:<port> https://github.com` 验证。
3. **SSH 认证 + 443 端口**（防火墙封 22 时）：
   ```bash
   ssh-keygen -t ed25519 -C "你的邮箱"
   # 将 ~/.ssh/id_ed25519.pub 添加到 GitHub → Settings → SSH and GPG keys
   ```
   `~/.ssh/config`：
   ```sshconfig
   Host github.com
     HostName ssh.github.com
     Port 443
     User git
   ```
   测试：`ssh -T git@github.com`。
4. 若只是临时无法推送，可先用本地 commit 记录，网络恢复后 `git remote add origin ... && git push -u origin main`。

### 3.4 怎么选和验证

- 先 `git ls-remote <url> HEAD` 测试连通性，成功再 clone；比 `curl` 首页更能验证 git 协议是否可用。
- 加 `--depth 1`：只拉最新快照，省时省流量；后续需要完整历史再 `git fetch --unshallow`。
- 记录 `git -C repos/flask log -1 --oneline` 的 commit：基准仓库版本影响索引规模与评测数字，需可复现。
- 镜像站可用性会变化；镜像适用**拉取**，推送代码仍需要 GitHub 认证（SSH/PAT），不要往镜像站 push。

## 4. 与本项目的关系

- 已用 `gh-proxy.com` 克隆 `flask` 到 `repos/flask`（`--depth 1`，83 个 `.py` 文件）。
- 当次 commit：`49943b5 add versionchanged for ctx signature change (#6176)`。
- `repos/` 已在 `.gitignore` 中，不会提交到本项目仓库。

## 5. 跨领域关联

- 主知识点：本篇
- 相关：`../01-basics/01-identity-vs-authentication.md`（推送时的认证）、
  `../../docker/03-engineering/01-registry-mirror-and-proxy.md`（镜像源思路类似）

## 6. 自测题

1. 镜像前缀克隆和 Gitee 镜像克隆有什么差别？各自风险是什么？
2. 为什么基准仓库要记录 commit hash 和 `--depth 1`？
3. `git config url.insteadOf` 改写后如何恢复？
4. `gh-proxy.com` 是 GitHub 官方吗？能否用于 push 或私有仓库？
5. 把宿主机代理给 git 使用时，要验证哪些前置条件？

## 7. 常见误区 / 面试追问

- 误区：以为镜像站可以用 `git push` 提交代码。
- 误区：公共加速前缀一直稳定；它们会下线或限流，需临时切换。
- 追问：`--depth 1` 的浅克隆有什么限制？什么时候需要 `--unshallow`？
