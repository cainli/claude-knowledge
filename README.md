# Claude Knowledge

Claude Code 扩展开发知识库。涵盖 Skill、Sub-Agent、Agent SDK、MCP Server 四大扩展机制的完整开发知识。

## 目录结构

```
claude-knowledge/
├── skills/           # Skill 开发
├── sub-agents/       # Sub-Agent 开发
├── sdk/              # Agent SDK
├── mcp/              # MCP Server
└── references/       # 综合参考文档
```

## 内容索引

### [skills/](skills/) — Skill 开发

| 文档 | 说明 |
|------|------|
| [development-guide.md](skills/development-guide.md) | Skill 完整开发指南：架构、字段、动态注入、参数替换、测试、模板 |

### [sub-agents/](sub-agents/) — Sub-Agent 开发

| 文档 | 说明 |
|------|------|
| [development-guide.md](sub-agents/development-guide.md) | Sub-Agent 完整开发指南：创建、配置、工具权限、Hooks、记忆、Fork |

### [sdk/](sdk/) — Agent SDK

Agent SDK 相关知识（待填充）。

### [mcp/](mcp/) — MCP Server

MCP Server 开发相关知识（待填充）。

### [references/](references/) — 综合参考

| 文档 | 说明 |
|------|------|
| [extension-guide.md](references/extension-guide.md) | Skill + Sub-Agent 合并版完全指南，含对比选择和速查卡片 |

## 快速导航

**我想开发一个...**

| 场景 | 推荐 | 入口 |
|------|------|------|
| 可复用的工作流或操作流程 | Skill | [skills/development-guide.md](skills/development-guide.md) |
| 隔离上下文的专业代理 | Sub-Agent | [sub-agents/development-guide.md](sub-agents/development-guide.md) |
| 项目固定约定 | CLAUDE.md | Claude Code 内置功能 |
| 浏览器自动化测试 | Sub-Agent + MCP | [sub-agents/](sub-agents/) + [mcp/](mcp/) |
| 不确定用哪个 | 先看对比 | [references/extension-guide.md](references/extension-guide.md) §1-2 |

**扩展机制对比**

| 维度 | Skill | Sub-Agent |
|------|-------|-----------|
| 上下文 | 注入主对话 | 独立窗口 |
| 工具限制 | 无 | 精确控制 |
| 模型 | 继承 | 可独立指定 |
| 适用 | 工作流/知识 | 隔离任务/限工具 |
