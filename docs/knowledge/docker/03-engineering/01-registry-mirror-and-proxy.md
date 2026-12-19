# Docker 镜像源替换与代理配置

> 领域/分类：`docker / 03-engineering` ｜ 来源问题：2026-12-18 ｜ 难度：进阶 ｜ 状态：已掌握
> 前置知识：`../01-basics/01-docker-run-vs-compose.md`

## 1. 我当时的问题

- 原问题：WSL 是桥接模式、宿主机开了代理但 WSL 里用不了代理，想尽量用镜像源替代。是不是先 `docker pull` 再把仓库地址改成镜像仓库？还是有命令可以直接替换镜像源？记得有临时替换和永久替换。
- 为什么问它：本项目四个中间件镜像都还没拉取，需要在不依赖 WSL 代理的情况下拉下 `mysql` / `neo4j` / `qdrant` / `redis`。

## 2. 一句话结论

镜像名 `mysql:8.0` 本质是 `docker.io/library/mysql:8.0`。三种做法：
**永久**：改 Docker daemon 的 `registry-mirrors`（`/etc/docker/daemon.json`，重启 docker 生效）；
**临时**：显式从镜像站拉取后 `docker tag` 成原镜像名，或在 compose 里临时把 `image:` 换成镜像站地址；
`docker pull` 本身没有 `--mirror` 这类参数，镜像源要么在 daemon 层配，要么写在镜像名里。

## 3. 原理展开

### 3.1 镜像名的结构

`[registry/][namespace/]name[:tag]`
- `mysql:8.0` → `docker.io/library/mysql:8.0`
- `qdrant/qdrant:latest` → `docker.io/qdrant/qdrant:latest`
- `docker.m.daocloud.io/library/mysql:8.0` → 直接指定镜像站地址

`docker pull` / `docker compose up` 在本地找不到镜像时，才会去 registry 拉取（default pull policy 为 missing）。

### 3.2 永久替换：daemon.json 的 registry-mirrors

```json
{
  "registry-mirrors": [
    "https://docker.m.daocloud.io",
    "https://docker.1ms.run"
  ]
}
```

```bash
sudo mkdir -p /etc/docker
sudo tee /etc/docker/daemon.json >/dev/null <<'JSON'
{
  "registry-mirrors": ["https://docker.m.daocloud.io", "https://docker.1ms.run"]
}
JSON
sudo systemctl daemon-reload
sudo systemctl restart docker
docker info | grep -A5 "Registry Mirrors"
```

- 只对 Docker Hub（`docker.io`）生效；拉其他 registry（如 `ghcr.io`）不走这个镜像源。
- 镜像站列表按顺序尝试，失败会回退；公共镜像站可用性会变，需自行实测。
- 本机是 WSL 内原生 dockerd（systemd active），路径是 `/etc/docker/daemon.json`；如果用的是 Docker Desktop，应改 Docker Desktop → Settings → Docker Engine。

### 3.3 临时替换：不改 daemon

方式一：从镜像站拉取并重打本地 tag，compose 仍写 `mysql:8.0`：

```bash
docker pull docker.m.daocloud.io/library/mysql:8.0
docker tag docker.m.daocloud.io/library/mysql:8.0 mysql:8.0
```

方式二：临时改 compose 的 `image:` 为镜像站完整路径（不推荐长期，会把项目绑到某个镜像站）。

### 3.4 如果仍需要代理（备选）

WSL 桥接模式下若镜像站不可用，可给 dockerd 配置代理（需要代理监听 LAN/0.0.0.0 且防火墙放行）：

```bash
sudo mkdir -p /etc/systemd/system/docker.service.d
sudo tee /etc/systemd/system/docker.service.d/http-proxy.conf >/dev/null <<'EOF'
[Service]
Environment="HTTP_PROXY=http://<宿主机IP>:<端口>"
Environment="HTTPS_PROXY=http://<宿主机IP>:<端口>"
Environment="NO_PROXY=localhost,127.0.0.1"
EOF
sudo systemctl daemon-reload && sudo systemctl restart docker
```

注意：这与 shell 里的 `http_proxy` 不是一回事；`docker pull` 是 dockerd 在拉，代理要配给 dockerd。

## 4. 与本项目的关系

- `docker-compose.yml` 中四个 image 均来自 Docker Hub；若 WSL 不能直连，优先在 `/etc/docker/daemon.json` 配 registry-mirrors，再执行 `docker compose pull` / `up`。
- 验证：`docker compose pull` 成功后查看 `docker images`；之后 compose 使用本地镜像不再重复拉取。

## 5. 跨领域关联

- 主知识点：本篇
- 相关：`../01-basics/01-docker-run-vs-compose.md`

## 6. 自测题

1. `mysql:8.0` 的完整镜像名是什么？`registry-mirrors` 对 `ghcr.io` 生效吗？
2. 临时从镜像站拉镜像后，为什么还要 `docker tag`？
3. `docker pull` 用的代理是 shell 的 `http_proxy` 还是 dockerd 的代理？

## 7. 常见误区 / 面试追问

- 误区：以为在 shell 里 `export http_proxy` 就能让 Dockerd 走代理；Docker 服务进程有自己的环境。
- 误区：改完 `daemon.json` 不重启 docker 就以为生效。
- 追问：为什么公共镜像站地址经常失效？镜像站实际做的是 registry 代理/缓存，仍依赖上游同步。
