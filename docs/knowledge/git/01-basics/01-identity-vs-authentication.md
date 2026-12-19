# Git 提交身份与 GitHub 认证

> 领域/分类：`git / 01-basics` ｜ 来源问题：2026-12-18 ｜ 难度：入门 ｜ 状态：已掌握
> 前置知识：无

## 1. 我当时的问题

- 原问题：新电脑没配置过 git，之前笔记本上配置过；是不是有 `git login` 之类的命令关联 GitHub 账号？用户身份怎么配置？
- 为什么问它：D1 要完成首次 commit，且最终要推到 GitHub。

## 2. 一句话结论

Git 没有 `git login`。要分清两件事：
**提交身份**（commit 里记录作者名和邮箱，`git config user.name/user.email`）和
**推送到 GitHub 的认证**（HTTPS 用 PAT/credential helper，或 SSH key，或 `gh auth login`）。
今天只为提交，配置前者即可；推送时再配后者。

## 3. 原理展开

### 3.1 提交身份（author metadata）

```bash
git config --global user.name "你的名字"
git config --global user.email "你绑定 GitHub 的邮箱"
```
- 只影响 commit 对象里的 author/committer 字段，不需要联网验证。
- 邮箱最好与 GitHub 账号一致，否则提交不会关联到你的 GitHub 贡献图（或可用 noreply 邮箱）。
- `--global` 写入 `~/.gitconfig`；`--local` 只影响当前仓库。

### 3.2 与 GitHub 通信的认证方式

- **SSH（推荐）**：`ssh-keygen -t ed25519 -C "邮箱"` → 把 `~/.ssh/id_ed25519.pub` 加到 GitHub → `ssh -T git@github.com` 测试。
- **HTTPS + PAT/credential helper**：GitHub 已不支持账户密码推送，需用 Personal Access Token；
  `git config --global credential.helper store`（明文存储，注意安全）或使用系统 keyring。
- **GitHub CLI**：`gh auth login` 自动配置认证。
- 远程仓库：`git remote add origin <url>` 后用 `git push -u origin main` 关联推送。

### 3.3 与 `.gitignore`

- 忽略规则只影响未跟踪文件；已提交过的文件需 `git rm --cached` 才会停止跟踪。
- `.env`、`repos/`、`data/` 应在首次提交前就写进 `.gitignore`。

## 4. 与本项目的关系

- 本项目当前 0 个 commit，且未配置 `user.name` / `user.email`；D1 收尾需配置后完成首次提交。
- commit 约定格式：`Dx: 主题`（如 `D1: 环境收口与模型接入`）。

## 5. 跨领域关联

- 主知识点：本篇
- 相关：`../../python/03-engineering/01-env-file-and-secrets.md`（密钥文件必须被忽略）

## 6. 自测题

1. `git config user.name` 和 GitHub 登录认证是一回事吗？
2. 为什么 GitHub 的 HTTPS 推送不能直接用账户密码？
3. 如果 `.env` 已经被 commit 过一次，之后加进 `.gitignore` 有用吗？该怎么处理？

## 7. 常见误区 / 面试追问

- 误区：把 `user.email` 写成 GitHub 登录用户名而不是邮箱。
- 误区：以为 `.gitignore` 能忽略已跟踪文件。
- 追问：SSH key 与 PAT 的差异分别是什么？各自泄露后的处理方式？
