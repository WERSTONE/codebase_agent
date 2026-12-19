# LLM 与 Embedding · 学习地图

> 对应目录：`docs/knowledge/llm/` ｜ 最后更新：2026-12-18

## 这个领域在本项目中用在哪

- LLM：router 分类与 generator 生成，使用 opencodego 的 OpenAI 兼容接口。
- Embedding：本地 `sentence-transformers` 模型，把代码块与中文 query 编码成 384 维向量存入 Qdrant。

## 分类与文档

### 01-basics · 基础概念

| 编号 | 文档 | 状态 |
|---|---|---|
| — | （暂无） | — |

### 02-mechanism · 底层原理

| 编号 | 文档 | 状态 |
|---|---|---|
| — | （暂无） | — |

### 03-engineering · 工程实践

| 编号 | 文档 | 状态 |
|---|---|---|
| 01 | [sentence-transformers 本地模型加载与下载](03-engineering/01-local-embedding-download.md) | 已掌握 |

### 04-troubleshooting · 排障与性能

| 编号 | 文档 | 状态 |
|---|---|---|
| — | （暂无） | — |

## 推荐阅读顺序

1. `03-engineering/01-local-embedding-download.md`

## 跨领域关联

- `../python/03-engineering/01-env-file-and-secrets.md`
- `../databases/qdrant/README.md`（待创建）
