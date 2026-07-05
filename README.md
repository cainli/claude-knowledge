# Claude Knowledge

Claude Code 扩展开发知识库。涵盖 Skill、Sub-Agent、Output Style、Agent SDK、MCP Server 五大扩展机制，以及多 Agent 协议（A2A）、RAG 知识架构等周边主题。

## 目录结构

```
claude-knowledge/
├── skills/             # Skill 开发
├── sub-agents/         # Sub-Agent 开发
├── output-styles/      # Output Style 开发
├── sdk/                # Agent SDK（含 examples/offline-agent）
├── mcp/                # MCP Server
├── references/         # 综合参考文档
└── docs/               # 协议、架构与命令手册
    ├── agent-protocols.md              # A2A + MCP + Claude 集成
    ├── rag-knowledge-architecture.md   # RAG / NotebookLM 范式 / 向量库
    ├── claude-commands.md              # Slash Command 完整手册（PM 实操视角）
    └── agents/                         # 给 Agent 自己看的工作流约定
```

## 内容索引

### [skills/](skills/) — Skill 开发

| 文档 | 说明 |
|------|------|
| [development-guide.md](skills/development-guide.md) | Skill 完整开发指南：架构、字段、动态注入、参数替换、测试、模板 |
| [design-review/](skills/design-review/) | 设计方案审查 skill 实例（纯知识型）：9 种发散检查 + PENDING 决策治理 + DESIGN↔PLAN 一致性校验。提炼自 s-design，剥离重型基建，降维为模型自查清单。既是可用 skill，也是高质量 skill 范例 |

### [sub-agents/](sub-agents/) — Sub-Agent 开发

| 文档 | 说明 |
|------|------|
| [development-guide.md](sub-agents/development-guide.md) | Sub-Agent 完整开发指南：创建、配置、工具权限、Hooks、记忆、Fork |

### [output-styles/](output-styles/) — Output Style 开发

| 文档 | 说明 |
|------|------|
| [development-guide.md](output-styles/development-guide.md) | Output Style 开发指南：机制与当前生态（含 deprecation 说明）、自定义 frontmatter、TODO 边界 |

### [sdk/](sdk/) — Agent SDK

| 文档 | 说明 |
|------|------|
| [development-guide.md](sdk/development-guide.md) | Claude Agent SDK 完整开发指南：query、options、MCP 集成、Sub-Agent、Hooks、Session、托管、CI/CD、可观测性、安全 |

### [mcp/](mcp/) — MCP Server

| 文档 | 说明 |
|------|------|
| [development-guide.md](mcp/development-guide.md) | MCP Server 完整开发指南：协议基础、stdio/HTTP/WebSocket 三种 transport、与 Claude Code 集成、OAuth、Tool Search、安全最佳实践 |

### [docs/](docs/) — 协议、架构与命令手册

| 文档 | 说明 |
|------|------|
| [agent-protocols.md](docs/agent-protocols.md) | A2A 协议（v1.0）：核心概念、Agent Card、Task/Message/Artifact、与 MCP 的差异与互补、与 Claude 的集成模式 |
| [rag-knowledge-architecture.md](docs/rag-knowledge-architecture.md) | RAG 架构：NotebookLM 范式、演进史（朴素 → Advanced → Agentic → Graph）、Chunking、Embedding、向量库选型、Claude Agent 集成 |
| [claude-commands.md](docs/claude-commands.md) | Claude Code Slash Command 完整手册：三层使用频率分级、五个核心心智模型、十大高频场景、命令关系图、PM 视角核心洞察 |
| [agents/](docs/agents/) | 给 Agent 自己看的工作流约定（issue-tracker、triage-labels、domain） |

### [references/](references/) — 综合参考

| 文档 | 说明 |
|------|------|
| [extension-overview.md](references/extension-overview.md) | Skill vs Sub-Agent 对比、共享最佳实践、跨机制排错、变量与速查卡片 |

## 快速导航

**我想开发一个...**

| 场景 | 推荐 | 入口 |
|------|------|------|
| 可复用的工作流或操作流程 | Skill | [skills/development-guide.md](skills/development-guide.md) |
| 隔离上下文的专业代理 | Sub-Agent | [sub-agents/development-guide.md](sub-agents/development-guide.md) |
| 改变 Claude 的默认输出风格 / 语气 | Output Style | [output-styles/development-guide.md](output-styles/development-guide.md) |
| 让 Claude 调用外部 API / 数据库 / 工具 | MCP Server | [mcp/development-guide.md](mcp/development-guide.md) |
| 编程式构建自动化 agent（Python/TS） | Agent SDK | [sdk/development-guide.md](sdk/development-guide.md) |
| 跨框架 / 跨厂商的 agent 协作 | A2A 协议 | [docs/agent-protocols.md](docs/agent-protocols.md) |
| 给 agent 接入私有知识库（Notion / Confluence / 代码） | RAG + MCP | [docs/rag-knowledge-architecture.md](docs/rag-knowledge-architecture.md) |
| 用好 Claude Code 的命令、快捷键、工作流 | Slash Command | [docs/claude-commands.md](docs/claude-commands.md) |
| 项目固定约定 | CLAUDE.md | Claude Code 内置功能 |
| 浏览器自动化测试 | Sub-Agent + MCP | [sub-agents/](sub-agents/) + [mcp/](mcp/) |
| CI/CD 中的自动化任务 | Agent SDK (Headless) | [sdk/ §12-14](sdk/development-guide.md#12-headless--cli-模式) |
| 不确定用哪个 | 先看对比 | [references/extension-overview.md](references/extension-overview.md) §1-2 |

**扩展机制对比**

| 维度 | Skill | Sub-Agent | Output Style | MCP Server | Agent SDK |
|------|-------|-----------|--------------|------------|-----------|
| 上下文 | 注入主对话 | 独立窗口 | 注入主对话（追加到 system prompt） | 暴露给 Claude 的工具 | 你的 Python/TS 程序 |
| 工具限制 | 无 | 精确控制 | 无 | 由 server 决定 | 精确控制 |
| 模型 | 继承 | 可独立指定 | 继承 | 继承 | 可独立指定 |
| 适合 | 工作流/知识 | 隔离任务/限工具 | 持续风格偏好 | 外部系统接入 | 程序化 agent 自动化 |

**协议层对比**

| 协议 | 层 | 关系 |
|------|-----|------|
| **MCP** | Agent ↔ Tool | 给单个 agent 装工具 |
| **A2A** | Agent ↔ Agent | 让 agent 找同事 |
| **OpenAPI / REST** | App ↔ App | 通用 Web API |
| **gRPC** | Service ↔ Service | 高性能 RPC |

MCP 和 A2A **不竞争** —— 一个解决"工具"，一个解决"协作"。详见 [docs/agent-protocols.md §2](docs/agent-protocols.md#2-a2a-与-mcp互补不竞争)。