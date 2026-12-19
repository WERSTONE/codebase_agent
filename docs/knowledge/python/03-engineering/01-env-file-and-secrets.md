# .env、环境变量与密钥管理

> 领域/分类：`python / 03-engineering` ｜ 来源问题：2026-12-18 ｜ 难度：入门 ｜ 状态：已掌握
> 前置知识：无

## 1. 我当时的问题

- 原问题：之前学 hello-agents 时，LLM 变量是用一个库从环境变量里读的，避免项目里存密钥；是不是在项目下建 `.env` 文件，代码里用这个库读取 API Key？具体库名记不清了。
- 为什么问它：本项目要配置 opencodego 的 API Key 与各类连接串，不能泄露到 git。

## 2. 一句话结论

理解正确。做法是：把密钥写进**本地 `.env` 文件**（加入 `.gitignore` 不提交），
把占位模板写成 `.env.example` 提交；代码用库读取环境变量。
最常用的两个库：`python-dotenv`（简单加载）和 `pydantic-settings`（带类型与校验，本项目选它）。

## 3. 原理展开

- **`.env` 不会自动生成**，需要手动 `cp .env.example .env` 再填写；它只是本地文件，不是 Python 魔法。
- 读取方式一：`python-dotenv`
  ```python
  from dotenv import load_dotenv
  load_dotenv()  # 把 .env 里的键值写进 os.environ
  import os
  key = os.getenv("LLM_API_KEY")
  ```
- 读取方式二：`pydantic-settings`（本项目使用根据 README 约定）
  ```python
  from pydantic_settings import BaseSettings, SettingsConfigDict

  class Settings(BaseSettings):
      model_config = SettingsConfigDict(env_file=".env", extra="ignore")
      llm_api_key: str
      llm_base_url: str
      llm_model: str
  ```
  字段名自动映射到同名大写环境变量（`llm_api_key` ↔ `LLM_API_KEY`），
  并做类型转换与缺失校验；进程环境变量优先级高于 `.env`。
- **安全边界**：`.env` 进 `.gitignore`；`.env.example` 只放占位值（如 `sk-your-key`）可提交；
  不要把 Key 写进代码、README、日志或知识库。`.env` 即使曾提交过也要视为已泄露并轮换。
- 示例文件与真实文件分离，让新机器只需复制模板。

## 4. 与本项目的关系

- 根目录有 `.env.example`（含 `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL`、Embedding、MySQL、Neo4j、Qdrant、Redis 配置）。
- `.gitignore` 已忽略 `.env`。
- D1 验证时需复制为 `.env` 并填入真实 opencodego Key；后续 `src/config.py` 用 pydantic-settings 读取。

## 5. 跨领域关联

- 主知识点：本篇
- 相关：`../docker/01-basics/01-docker-run-vs-compose.md`（compose 也会读取 `.env` 做变量替换）

## 6. 自测题

1. `.env` 是工具自动生成的，还是手动创建的？`.env.example` 应不应该提交？
2. `python-dotenv` 和 `pydantic-settings` 在读配置上各有什么特点？
3. 如果环境变量里已经设置了 `LLM_API_KEY`，同时 `.env` 里也有，通常谁生效？

## 7. 常见误区 / 面试追问

- 误区：以为 `.env` 提交了只要后面删掉就安全——git 历史里仍有，必须轮换密钥。
- 追问：生产环境为什么常用环境变量/密钥管理服务而不是 `.env` 文件？
- 追问：`pydantic-settings` 的字段名如何对应环境变量？是否区分大小写（默认不区分）。
