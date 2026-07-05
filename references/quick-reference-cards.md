# Claude Code 扩展开发速查卡

> 从 [extension-overview.md](./extension-overview.md) §5 拆出。快速翻阅用，完整说明看各机制的 `development-guide.md`。

---

## 一、五机制速查卡

```
┌─────────────────────────────────────────────────────────────────┐
│                Claude Code 扩展开发速查                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  SKILL                                                          │
│  ├ 存放: .claude/skills/<name>/SKILL.md                         │
│  ├ 调用: /skill-name 或自动触发                                  │
│  ├ 必填: name, description                                      │
│  ├ 核心: description 是触发关键，要具体且主动                     │
│  ├ 高级: 动态注入 !`cmd`，参数 $name/$N/$ARGUMENTS               │
│  └ 附属: references/, scripts/, examples/                       │
│                                                                 │
│  SUB-AGENT                                                      │
│  ├ 存放: .claude/agents/<name>.md 或 ~/.claude/agents/          │
│  ├ 调用: @agent-name / 自然语言 / --agent CLI                    │
│  ├ 必填: name, description                                      │
│  ├ 模型: haiku(快) | sonnet(平衡) | opus(强) | inherit           │
│  ├ 记忆: user(跨项目) | project(Git共享) | local                 │
│  ├ 运行: 前台(阻塞) | 后台(并发)                                 │
│  ├ 隔离: isolation: worktree                                    │
│  └ Fork: CLAUDE_CODE_FORK_SUBAGENT=1（继承完整对话）             │
│                                                                 │
│  OUTPUT STYLE                                                   │
│  ├ 存放: .claude/output-styles/<name>.md                        │
│  ├ 调用: /config 选 → /clear 生效                               │
│  ├ 必填: （无）name 取文件名                                     │
│  ├ 可选: name / description / keep-coding-instructions          │
│  ├ keep-coding-instructions=true → 叠加 SWE 指令                 │
│  └ keep-coding-instructions=false → 整体替换 SWE 指令            │
│                                                                 │
│  MCP SERVER                                                     │
│  ├ 协议: JSON-RPC 2.0（stdio / HTTP / WebSocket transport）      │
│  ├ 配置: .mcp.json 或 ClaudeAgentOptions.mcp_servers             │
│  ├ 暴露: tools / resources / prompts                            │
│  ├ 鉴权: OAuth 2.0（HTTP transport）                             │
│  └ 工具发现: Tool Search（超大规模工具集懒加载）                   │
│                                                                 │
│  AGENT SDK                                                      │
│  ├ 入口: query() / ClaudeSDKClient()                            │
│  ├ 语言: Python + TypeScript                                     │
│  ├ 能力: MCP / Sub-Agent / Skill / Hook / Session / 托管         │
│  ├ 部署: headless / CLI / CI / 容器                              │
│  └ 可观测: log file / Sentry / OpenTelemetry                     │
│                                                                 │
│  选择决策                                                        │
│  ├ 项目固定约定     → CLAUDE.md                                  │
│  ├ 可复用工作流/知识 → Skill                                     │
│  ├ 隔离上下文/限工具 → Sub-Agent                                 │
│  ├ 改变持续语气/风格 → Output Style                              │
│  ├ 外部系统接入     → MCP Server                                 │
│  └ 程序化自动化     → Agent SDK                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 二、变量速查

| 变量 | 适用 | 说明 | 示例 |
|------|------|------|------|
| `$ARGUMENTS` | Skill | 所有参数 | `/fix 123 urgent` → `123 urgent` |
| `$0`, `$1`... | Skill | 第 N 个参数 | `/fix 123 urgent` → `$0`=123 |
| `$name` | Skill | 命名参数 | `arguments: [id]` → `$id`=123 |
| `${CLAUDE_SESSION_ID}` | Skill | 会话 ID | `abc-123-def` |
| `${CLAUDE_EFFORT}` | Skill | 推理强度 | `high` |
| `${CLAUDE_SKILL_DIR}` | Skill | Skill 目录 | `/Users/x/.claude/skills/my-skill` |
| `CLAUDE_CODE_SUBAGENT_MODEL` | Agent | 全局子代理模型 | `haiku` |
| `CLAUDE_CODE_FORK_SUBAGENT` | Agent | 启用 Fork 模式 | `1` |
| `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS` | Agent | 禁用后台任务 | `1` |
| `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE` | Agent | 压缩阈值 | `50` |

---

## 三、协议层速查

| 协议 | 层 | 关系 |
|------|-----|------|
| **MCP** | Agent ↔ Tool | 给单个 agent 装工具 |
| **A2A** | Agent ↔ Agent | 让 agent 找同事 |
| **OpenAPI / REST** | App ↔ App | 通用 Web API |
| **gRPC** | Service ↔ Service | 高性能 RPC |

MCP 和 A2A **不竞争**——一个解决"工具"，一个解决"协作"。详见 `topics/agent-protocols.md §2`。