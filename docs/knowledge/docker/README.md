# Docker · 学习地图

> 对应目录：`docs/knowledge/docker/` ｜ 最后更新：2026-12-18

## 这个领域在本项目中用在哪

用 Docker Compose 管理 MySQL / Neo4j / Qdrant / Redis 四个中间件，并按阶段启停、限制内存。

## 分类与文档

### 01-basics · 基础概念

| 编号 | 文档 | 状态 |
|---|---|---|
| 01 | [docker run 与 docker compose 的关系](01-basics/01-docker-run-vs-compose.md) | 已掌握 |

### 02-mechanism · 底层原理

| 编号 | 文档 | 状态 |
|---|---|---|
| — | （暂无） | — |

### 03-engineering · 工程实践

| 编号 | 文档 | 状态 |
|---|---|---|
| 01 | [Docker 镜像源替换与代理配置](03-engineering/01-registry-mirror-and-proxy.md) | 已掌握 |

### 04-troubleshooting · 排障与性能

| 编号 | 文档 | 状态 |
|---|---|---|
| — | （暂无） | — |

## 推荐阅读顺序

1. `01-basics/01-docker-run-vs-compose.md`
2. `03-engineering/01-registry-mirror-and-proxy.md`
3. 后续：镜像分层、namespace/cgroup、volume、compose healthcheck

## 跨领域关联

- `../linux/README.md`（待创建）：资源限制与 namespace/cgroup 的 Linux 基础
- `../databases/mysql/README.md`（待创建）：MySQL 容器与连接
