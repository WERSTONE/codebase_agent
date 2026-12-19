# AGENTS.md — AI 协作约定

本项目按 `plan.md` 的 20 天计划推进，每天新开一个会话。

## 会话开始必做

1. 读 `README.md`、`plan.md`，以及 `docs/daily-log/` 下最新一天的日志和 `docs/knowledge/README.md`。
2. 核对仓库实际状态（文件、容器、git），向用户报告「已完成 / 今日剩余任务」。
3. 按 `plan.md` 当天任务顺序推进，优先完成可验收的项。

## 会话中必须维护的文档

- **进度**：每完成一项任务，立刻更新当天 `docs/daily-log/dayX.md`：勾选、命令、输出数字、遇到的问题。
- **原理问答**：用户问「为什么 / 原理 / 区别 / 底层实现」时，回答后将问题整理进
  `docs/knowledge/<领域>/<分类>/<编号-主题>.md`（模板见 `docs/knowledge/_TEMPLATE.md`），
  并同步更新领域 `README.md`、`docs/knowledge/README.md` 索引、当天日志的「今日知识沉淀」。
  - **按分类归档，不按提问时间堆编号**：固定四类 `01-basics`（概念）/ `02-mechanism`（原理）/
    `03-engineering`（实践）/ `04-troubleshooting`（排障与性能）；先判断问题核心再选分类。
  - 领域首次写入时按 `_DOMAIN_TEMPLATE.md` 创建该领域 `README.md`；不预先创建空文档。
  - 只记录用户真实问过的问题，不扩写成教材。
  - 多领域交叉时：主文档写清原理，其他领域文档只放要点 + 相对路径链接。
- **决策**：涉及选型/踩坑/指标口径的结论写入 `docs/decisions.md`。
- **不写入**：API Key、密码、token 等 secrets；`.env` 不入库。

## 会话收尾检查

- 当天日志：完成项、命令/数字、问题与解决、知识沉淀、八股、LeetCode、commit 是否填写。
- 验收命令实际跑过，未验证内容标注「待验证」。
- 提醒用户按 `Dx: 主题` 提交 commit（除非用户明确要求 AI 代提交）。

## 文档责任边界

| 位置 | 内容 |
|---|---|
| `docs/daily-log/` | 过程记录：做了什么、数字、命令、commit |
| `docs/decisions.md` | 项目决策：选型、理由、代价、验证结果 |
| `docs/knowledge/` | 原理知识：用户提过的问题、底层机制、自测题 |
| `docs/benchmark.md` | 量化指标与基线 |
| `docs/limitations.md` | 边界与限制 |
