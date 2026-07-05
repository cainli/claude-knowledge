# CLAUDE.md

## 这是什么仓库

纯文档知识库，覆盖 Claude Code 五大扩展机制（Skill / Sub-Agent / Output Style / MCP / Agent SDK）+ 周边主题（协议、RAG、命令手册）。

完整说明见 [README.md](./README.md)。命名/目录/写法规约见 [CONTRIBUTING.md](./CONTRIBUTING.md)。

## 工作约定

仓库自身的工作流约定（issue 跟踪、triage、领域术语）见 [.agents/README.md](./.agents/README.md)。

临时工作目录 `.scratch/` 同时承担 WIP 和归档两种角色——详见该目录内 README。

## 可执行代码

仅 [guides/sdk/examples/offline-agent/agent.py](./guides/sdk/examples/offline-agent/agent.py)。

Python 编译产物（`__pycache__/`、`*.py[cod]`）已在 `.gitignore`。看到这些文件以 untracked 状态出现，说明 `.gitignore` 规则缺失，**补规则而不是 `git rm`**。

## 已知但不要修的"问题"

- 无 `CONTEXT.md`、无 `docs/adr/` 目录——由 `/grill-with-docs` 按需懒加载（详见 [.agents/domain.md](./.agents/domain.md)）。不要主动创建、不要建议创建。
- `.scratch/` 内容不入仓——这是设计，不是 bug。
- 历史归档文件（如 `.scratch/archive-2026-07-05/`）永不删除——保留可追溯性。