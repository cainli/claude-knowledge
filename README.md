# Claude Knowledge

Claude Code 扩展开发知识库。涵盖 Skill、Sub-Agent、Output Style、Agent SDK、MCP Server 五大扩展机制，以及 A2A 协议、RAG 架构、Slash Command 等周边主题。

## 目录结构

```
claude-knowledge/
├── README.md                        # 本文件：唯一入口
├── CONTRIBUTING.md                  # 命名/目录/写法规约（强约束）
├── CLAUDE.md                        # Claude Code 在本仓库的工作约定
│
├── guides/                          # 五大机制的开发指南
│   ├── skills/development-guide.md
│   ├── sub-agents/development-guide.md
│   ├── output-styles/development-guide.md
│   ├── mcp/development-guide.md
│   └── sdk/
│       ├── development-guide.md
│       └── api-cheatsheet.md
│
├── topics/                          # 跨机制横向主题
│   ├── agent-protocols.md              # A2A + MCP + Claude 集成
│   ├── rag-knowledge-architecture.md   # RAG / NotebookLM 范式
│   └── slash-commands.md               # Slash Command 完整手册
│
├── references/                      # 全局参考
│   ├── extension-overview.md          # 五大机制对比与共享最佳实践
│   └── quick-reference-cards.md       # ASCII 速查卡 + 变量速查
│
├── assets/                          # 可安装/可分发的资产
│   └── design-review/                 # 设计方案审查 skill 实例
│       ├── SKILL.md
│       ├── README.md
│       └── references/
│
├── .agents/                         # 元文档（agent 工作流约定）
├── .scratch/                        # 临时工作目录 + 归档（不入仓）
└── .claude/                         # Claude Code 本地配置
```

> 命名/目录/写法规约见 [CONTRIBUTING.md](./CONTRIBUTING.md)。

## 内容索引

### guides/ — 五大机制开发指南

| 机制 | 入口 | 范围 |
|------|------|------|
| Skill | [guides/skills/development-guide.md](./guides/skills/development-guide.md) | SKILL.md 架构、字段、动态注入、参数替换、测试、模板 |
| Sub-Agent | [guides/sub-agents/development-guide.md](./guides/sub-agents/development-guide.md) | 创建、配置、工具权限、Hooks、记忆、Fork |
| Output Style | [guides/output-styles/development-guide.md](./guides/output-styles/development-guide.md) | 机制与当前生态（含 deprecation）、自定义 frontmatter、TODO 边界 |
| Agent SDK | [guides/sdk/development-guide.md](./guides/sdk/development-guide.md) | query、options、MCP 集成、Sub-Agent、Hooks、Session、托管、CI/CD、可观测性、安全 |
| Agent SDK 速查 | [guides/sdk/api-cheatsheet.md](./guides/sdk/api-cheatsheet.md) | `ClaudeAgentOptions` 全字段 + 入口函数速查（离线可查） |
| MCP Server | [guides/mcp/development-guide.md](./guides/mcp/development-guide.md) | 协议基础、stdio/HTTP/WebSocket transport、与 Claude Code 集成、OAuth、Tool Search、安全 |

### topics/ — 横向主题

| 文档 | 说明 |
|------|------|
| [topics/agent-protocols.md](./topics/agent-protocols.md) | A2A 协议（v1.0）：核心概念、Agent Card、Task/Message/Artifact、与 MCP 的差异与互补 |
| [topics/rag-knowledge-architecture.md](./topics/rag-knowledge-architecture.md) | RAG 架构：NotebookLM 范式、演进史（朴素 → Advanced → Agentic → Graph）、Chunking、Embedding |
| [topics/slash-commands.md](./topics/slash-commands.md) | Claude Code Slash Command 完整手册：三层频率分级、五大心智模型、十大高频场景 |

### references/ — 全局参考

| 文档 | 说明 |
|------|------|
| [references/extension-overview.md](./references/extension-overview.md) | 五大机制对比、共享最佳实践、跨机制排错 |
| [references/quick-reference-cards.md](./references/quick-reference-cards.md) | ASCII 速查卡 + 变量速查表 |

### assets/ — 可安装资产

| 资产 | 说明 |
|------|------|
| [assets/design-review/](./assets/design-review/) | 设计方案审查 skill 实例：9 种发散检查 + PENDING 决策治理 + DESIGN↔PLAN 一致性校验 |

## 快速导航

**我想开发一个...**

| 场景 | 推荐 | 入口 |
|------|------|------|
| 可复用的工作流或操作流程 | Skill | [guides/skills/development-guide.md](./guides/skills/development-guide.md) |
| 隔离上下文的专业代理 | Sub-Agent | [guides/sub-agents/development-guide.md](./guides/sub-agents/development-guide.md) |
| 改变 Claude 的默认输出风格 / 语气 | Output Style | [guides/output-styles/development-guide.md](./guides/output-styles/development-guide.md) |
| 让 Claude 调用外部 API / 数据库 / 工具 | MCP Server | [guides/mcp/development-guide.md](./guides/mcp/development-guide.md) |
| 编程式构建自动化 agent（Python/TS） | Agent SDK | [guides/sdk/development-guide.md](./guides/sdk/development-guide.md) |
| 跨框架 / 跨厂商的 agent 协作 | A2A 协议 | [topics/agent-protocols.md](./topics/agent-protocols.md) |
| 给 agent 接入私有知识库（Notion / Confluence / 代码） | RAG + MCP | [topics/rag-knowledge-architecture.md](./topics/rag-knowledge-architecture.md) |
| 用好 Claude Code 的命令、快捷键、工作流 | Slash Command | [topics/slash-commands.md](./topics/slash-commands.md) |
| 项目固定约定 | CLAUDE.md | Claude Code 内置功能 |
| 浏览器自动化测试 | Sub-Agent + MCP | [guides/sub-agents/](./guides/sub-agents/) + [guides/mcp/](./guides/mcp/) |
| CI/CD 中的自动化任务 | Agent SDK (Headless) | [guides/sdk/development-guide.md §12-14](./guides/sdk/development-guide.md) |
| 不确定用哪个 | 先看对比 | [references/extension-overview.md §1-2](./references/extension-overview.md) |

**扩展机制对比（精简版）**

| 维度 | Skill | Sub-Agent | Output Style | MCP Server | Agent SDK |
|------|-------|-----------|--------------|------------|-----------|
| 上下文 | 注入主对话 | 独立窗口 | 追加 system prompt | 暴露给 Claude 的工具 | 你的 Python/TS 程序 |
| 工具限制 | 无 | 精确控制 | 无 | 由 server 决定 | 精确控制 |
| 模型 | 继承 | 可独立指定 | 继承 | 继承 | 可独立指定 |
| 适合 | 工作流/知识 | 隔离任务/限工具 | 持续风格偏好 | 外部系统接入 | 程序化自动化 |

完整对比与共享最佳实践见 [references/extension-overview.md](./references/extension-overview.md)。

---

> 仓库本身的命名/目录/写法规约见 [CONTRIBUTING.md](./CONTRIBUTING.md)。