# .agents/

**这是元文档目录，不是给读者看的。**

## 这是什么

存放"在**这个仓库**工作的 agent 应该遵守的工作流约定"。读者（来查 Claude Code 扩展机制的开发者）不需要看这里。

如果你是来查"如何开发 Skill / Sub-Agent / MCP"的，请看 `guides/`。

## 目录里的内容

| 文件 | 用途 |
|------|------|
| `domain.md` | 领域术语约定（懒加载 `CONTEXT.md` 和 `docs/adr/` 的规约） |
| `issue-tracker.md` | 本仓库的 issue 跟踪约定（`.scratch/<feature>/issues/`） |
| `triage-labels.md` | issue triage 标签表 |

## 为什么放在 `.agents/` 而不是 `docs/agents/` 或 `guides/`

- **不放在 `guides/`**：`guides/` 是给读者看的"机制开发指南"，元文档属于另一个角色。
- **不放在 `docs/`**：`docs/` 这个名字太通用，混了协议/架构/命令多种语义，已经在重构中被拆分掉。
- **用 `.` 前缀**：和 `.git/` `.claude/` 一致，视觉上表明这是"仓库自身的元配置/元约定"，而非内容。

## 维护规则

- 修改这里的内容**不**算"内容改动"——这些是工作流约定，不进入 README 索引
- 改名/合并文件时同步更新本文档的目录表
- 不要把机制文档（讲 Skill 怎么开发）放到这里