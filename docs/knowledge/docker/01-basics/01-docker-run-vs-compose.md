# docker run 与 docker compose 的关系

> 领域/分类：`docker / 01-basics` ｜ 来源问题：2026-12-18 ｜ 难度：入门 ｜ 状态：已掌握
> 前置知识：无

## 1. 我当时的问题

- 原问题：之前看过教程说 `docker-compose` 和起容器的过程类似、本质不一样但逻辑差不多，主要是语法差异；这个理解对吗？
- 为什么问它：本项目需要同时管理四个中间件，要决定用 `docker run` 还是 compose。

## 2. 一句话结论

两者底层是**同一个 Docker Engine**，创建的是同一种容器；
`docker run` 是命令行逐条声明，`docker compose` 是把同样的声明写进一个 YAML 文件后批量管理，
**不是两套本质不同的东西**，可以理解成「命令 → 可版本化的配置文件 + 多容器编排」。

## 3. 原理展开

- `docker run`：解析参数 → 向 dockerd 请求创建容器（镜像层 + 可写层 + namespace/cgroup/网络/挂载）。
- `docker compose up`：读取 `docker-compose.yml` → 把每个 service 翻译成等价的容器创建请求 →
  自动创建共享网络、按依赖顺序启动、统一管理生命周期。
- Compose 额外带来的东西（单条 `docker run` 没有或很麻烦）：
  - 多容器共享网络，服务名可做 DNS（如 `mysql:3306`）；
  - 一条命令启停/查看日志/重建某一服务（`docker compose up -d mysql`）；
  - 配置可进 git，环境变量通过 `.env` 注入，团队可复现；
  - 命名 volume、healthcheck、mem_limit 集中声明。
- 代价：多一层 YAML 语法和 Compose 项目概念（project/volume 前缀）；排查底层问题时仍可回到
  `docker ps` / `docker inspect` / `docker stats`。

## 4. 与本项目的关系

本项目 `docker-compose.yml` 定义四个服务，按 `D2 MySQL → D6 Neo4j → D9 Qdrant → D16 Redis` 分阶段启动：
`docker compose up -d mysql`、`docker compose ps`、`docker compose logs -f mysql`。

## 5. 跨领域关联

- 主知识点：本篇
- 相关：`../../linux/README.md`（待创建：namespace/cgroup 如何实现隔离与限制）

## 6. 自测题

1. `docker compose up` 和一条条 `docker run` 创建的容器，在 Docker Engine 看来有区别吗？
2. 为什么 Compose 里可以直接用服务名（如 `mysql`）访问另一个容器？
3. `docker compose down` 和 `docker compose down -v` 的区别是什么？

## 7. 常见误区 / 面试追问

- 误区：以为 Compose 是另一种容器技术。它只是客户端层的编排工具。
- `mem_limit` 在 Compose 里最终落实为 cgroup 内存限制；容器内看到的内存上限取决于实现方式与配置。
