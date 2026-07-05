# Claude Code Sub-Agent 开发指南

> 基于 Claude Code 官方文档整理，涵盖 Sub-Agent 的完整生命周期：创建、配置、测试与部署。

---

## 目录

1. [核心概念](#1-核心概念)
2. [内置 Sub-Agent](#2-内置-sub-agent)
3. [创建 Sub-Agent](#3-创建-sub-agent)
4. [配置详解](#4-配置详解)
5. [工具与权限控制](#5-工具与权限控制)
6. [Hooks 与生命周期](#6-hooks-与生命周期)
7. [MCP Server 集成](#7-mcp-server-集成)
8. [Skills 预加载](#8-skills-预加载)
9. [持久化记忆](#9-持久化记忆)
10. [调用方式](#10-调用方式)
11. [前台/后台运行](#11-前台后台运行)
12. [Fork 模式](#12-fork-模式实验性)
13. [上下文管理](#13-上下文管理)
14. [实战模式与最佳实践](#14-实战模式与最佳实践)
15. [完整示例](#15-完整示例)
16. [常见问题与排错](#16-常见问题与排错)

---

## 1. 核心概念

**Sub-Agent（子代理）** 是在独立上下文窗口中运行的专业 AI 助手，拥有自定义系统提示、特定工具访问权限和独立权限。

### 为什么用 Sub-Agent？

| 场景 | 说明 |
|------|------|
| **保护上下文** | 将探索、搜索等大量输出的操作隔离到子上下文中，主对话只接收摘要 |
| **强制约束** | 限制子代理可使用的工具 |
| **复用配置** | 用户级 Sub-Agent 可跨项目使用 |
| **专业行为** | 通过聚焦的系统提示词实现领域专业化 |
| **成本控制** | 将任务路由到更快、更便宜的模型（如 Haiku） |

### Sub-Agent vs 主对话 vs Skills

| 维度 | 主对话 | Sub-Agent | Skill |
|------|--------|-----------|-------|
| 上下文 | 共享 | 隔离 | 注入到当前上下文 |
| 工具限制 | 无 | 可限制 | 无 |
| 适用场景 | 频繁交互、迭代优化 | 大量输出、独立任务 | 可复用的工作流 |
| 嵌套 | 可调用 Sub-Agent | **不能**再调 Sub-Agent | 可在主对话运行 |

---

## 2. 内置 Sub-Agent

Claude Code 自带以下内置 Sub-Agent，无需配置即可使用：

### Explore

- **模型**: Haiku（快速、低延迟）
- **工具**: 只读工具（无 Write、Edit）
- **用途**: 文件发现、代码搜索、代码库探索
- **彻底性级别**: `quick`（精准查找）、`medium`（平衡探索）、`very thorough`（全面分析）

### Plan

- **模型**: 继承主对话
- **工具**: 只读工具
- **用途**: Plan 模式下的代码库研究，收集上下文后生成计划

### General-purpose

- **模型**: 继承主对话
- **工具**: 所有工具
- **用途**: 需要同时探索和修改的复杂多步任务

### 其他内置

| Agent | 模型 | 用途 |
|-------|------|------|
| statusline-setup | Sonnet | `/statusline` 配置 |
| claude-code-guide | Haiku | Claude Code 功能问答 |

> **注意**: Explore 和 Plan 会跳过 CLAUDE.md 文件和 Git 状态，以保持快速和低成本。

---

## 3. 创建 Sub-Agent

### 3.1 方式一：使用 `/agents` 命令（推荐）

```text
/agents
```

交互式界面提供：
- **Running 标签页**: 查看运行中的 Sub-Agent，打开或停止
- **Library 标签页**: 创建、编辑、删除 Sub-Agent

创建步骤：
1. 切换到 **Library** → **Create new agent**
2. 选择范围：**Personal**（用户级）或 **Project**（项目级）
3. 选择 **Generate with Claude** 或手动编写
4. 选择工具访问权限
5. 选择模型
6. 选择颜色标识
7. 配置记忆（User / Project / None）
8. 保存

### 3.2 方式二：手动创建 Markdown 文件

Sub-Agent 是带有 YAML frontmatter 的 Markdown 文件：

```markdown
---
name: code-reviewer
description: Reviews code for quality and best practices
tools: Read, Glob, Grep
model: sonnet
---

You are a code reviewer. Analyze code and provide specific, actionable
feedback on quality, security, and best practices.
```

### 3.3 方式三：CLI `--agents` 标志（临时/自动化）

```bash
claude --agents '{
  "code-reviewer": {
    "description": "Expert code reviewer",
    "prompt": "You are a senior code reviewer...",
    "tools": ["Read", "Grep", "Glob", "Bash"],
    "model": "sonnet"
  }
}'
```

仅当前会话有效，不保存到磁盘。

### 3.4 存放位置与优先级

| 位置 | 范围 | 优先级 |
|------|------|--------|
| Managed settings | 组织级 | 1（最高） |
| `--agents` CLI 标志 | 当前会话 | 2 |
| `.claude/agents/` | 当前项目 | 3 |
| `~/.claude/agents/` | 所有项目 | 4 |
| Plugin `agents/` 目录 | 插件启用范围 | 5（最低） |

同名时高优先级覆盖低优先级。

---

## 4. 配置详解

### 4.1 Frontmatter 字段参考

| 字段 | 必填 | 说明 |
|------|------|------|
| `name` | **是** | 唯一标识符，小写字母和连字符 |
| `description` | **是** | 触发条件描述，Claude 据此决定何时委派 |
| `tools` | 否 | 允许使用的工具白名单 |
| `disallowedTools` | 否 | 禁止使用的工具黑名单 |
| `model` | 否 | 模型选择：`sonnet`/`opus`/`haiku`/模型ID/`inherit` |
| `permissionMode` | 否 | 权限模式 |
| `maxTurns` | 否 | 最大代理轮次 |
| `skills` | 否 | 启动时预加载的 Skills |
| `mcpServers` | 否 | MCP 服务器配置 |
| `hooks` | 否 | 生命周期钩子 |
| `memory` | 否 | 持久化记忆：`user`/`project`/`local` |
| `background` | 否 | 默认后台运行：`true`/`false` |
| `effort` | 否 | 努力级别：`low`/`medium`/`high`/`xhigh`/`max` |
| `isolation` | 否 | 设为 `worktree` 在独立 Git Worktree 中运行 |
| `color` | 否 | 显示颜色：`red`/`blue`/`green`/`yellow`/`purple`/`orange`/`pink`/`cyan` |
| `initialPrompt` | 否 | 作为主会话 Agent 运行时的首次提示 |

### 4.2 模型解析顺序

Claude Code 按以下顺序解析 Sub-Agent 的模型：

1. 环境变量 `CLAUDE_CODE_SUBAGENT_MODEL`
2. 调用时的 `model` 参数
3. Frontmatter 中的 `model` 字段
4. 主对话的模型

### 4.3 description 编写技巧

`description` 是 Claude 判断何时委派的关键字段：

```yaml
# 好的写法 - 描述触发条件
description: Expert code reviewer. Use proactively after code changes.

# 不好的写法 - 太笼统
description: Code review agent
```

关键原则：
- 描述 **何时使用**，而非 **做什么**
- 包含具体症状、场景和上下文
- 使用 "use proactively" 等短语鼓励主动委派
- 第三人称

---

## 5. 工具与权限控制

### 5.1 工具白名单 (`tools`)

指定后，Sub-Agent 只能使用列出的工具：

```yaml
tools: Read, Grep, Glob, Bash
```

### 5.2 工具黑名单 (`disallowedTools`)

继承所有工具，但排除指定的：

```yaml
disallowedTools: Write, Edit
```

### 5.3 两者同时使用

`disallowedTools` 先生效，`tools` 再从剩余工具中选择。

### 5.4 不可用工具

以下工具依赖主会话 UI 状态，Sub-Agent 无法使用：

- `Agent`（不能嵌套调用）
- `AskUserQuestion`
- `EnterPlanMode`
- `ExitPlanMode`（`plan` 模式除外）
- `ScheduleWakeup`
- `WaitForMcpServers`

### 5.5 限制可调用的 Sub-Agent 类型

使用 `Agent(subagent-name)` 语法限制主会话 Agent 可调用的子代理：

```yaml
---
name: coordinator
tools: Agent(worker, researcher), Read, Bash
---
```

### 5.6 权限模式

| 模式 | 行为 |
|------|------|
| `default` | 标准权限检查 |
| `acceptEdits` | 自动接受文件编辑和常用文件系统命令 |
| `auto` | 后台分类器审核命令 |
| `dontAsk` | 自动拒绝权限提示 |
| `bypassPermissions` | 跳过所有权限提示（**谨慎使用**） |
| `plan` | Plan 模式（只读） |

> **注意**: 如果父会话使用 `bypassPermissions` 或 `acceptEdits`，Sub-Agent 无法覆盖。

### 5.7 禁用特定 Sub-Agent

在 `settings.json` 中添加：

```json
{
  "permissions": {
    "deny": ["Agent(Explore)", "Agent(my-custom-agent)"]
  }
}
```

或使用 CLI 标志：

```bash
claude --disallowedTools "Agent(Explore)"
```

---

## 6. Hooks 与生命周期

### 6.1 Frontmatter 中的 Hooks

定义在 Sub-Agent 文件中，仅在该 Sub-Agent 活跃时运行：

```yaml
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: "./scripts/validate-command.sh"
  PostToolUse:
    - matcher: "Edit|Write"
      hooks:
        - type: command
          command: "./scripts/run-linter.sh"
```

支持的事件：

| 事件 | Matcher | 时机 |
|------|---------|------|
| `PreToolUse` | 工具名 | 工具调用前 |
| `PostToolUse` | 工具名 | 工具调用后 |
| `Stop` | 无 | Sub-Agent 完成时（运行时转换为 `SubagentStop`） |

### 6.2 项目级 Hooks（settings.json）

响应 Sub-Agent 生命周期事件：

```json
{
  "hooks": {
    "SubagentStart": [
      {
        "matcher": "db-agent",
        "hooks": [
          { "type": "command", "command": "./scripts/setup-db.sh" }
        ]
      }
    ],
    "SubagentStop": [
      {
        "hooks": [
          { "type": "command", "command": "./scripts/cleanup.sh" }
        ]
      }
    ]
  }
}
```

### 6.3 实战示例：只读数据库查询验证

Sub-Agent 定义：

```yaml
---
name: db-reader
description: Execute read-only database queries
tools: Bash
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: "./scripts/validate-readonly-query.sh"
---
```

验证脚本 `scripts/validate-readonly-query.sh`：

```bash
#!/bin/bash
INPUT=$(cat)
COMMAND=$(echo "$INPUT" | jq -r '.tool_input.command // empty')

if echo "$COMMAND" | grep -iE '\b(INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|TRUNCATE)\b' > /dev/null; then
  echo "Blocked: Only SELECT queries are allowed" >&2
  exit 2
fi
exit 0
```

---

## 7. MCP Server 集成

### 7.1 内联定义（Sub-Agent 专属）

```yaml
---
name: browser-tester
description: Tests features in a real browser using Playwright
mcpServers:
  - playwright:
      type: stdio
      command: npx
      args: ["-y", "@playwright/mcp@latest"]
  - github
---
```

- 内联定义：仅该 Sub-Agent 可用，启动时连接，结束时断开
- 字符串引用：复用父会话已配置的服务器

### 7.2 将 MCP 限制在 Sub-Agent 内

将 MCP 定义放在 Sub-Agent 的 `mcpServers` 而非 `.mcp.json`，可避免工具描述占用主对话上下文。

> **注意**: Plugin Sub-Agent 不支持 `mcpServers` 字段。

---

## 8. Skills 预加载

### 8.1 在启动时注入 Skill 内容

```yaml
---
name: api-developer
description: Implement API endpoints following team conventions
skills:
  - api-conventions
  - error-handling-patterns
---
```

- Skill 的 **完整内容** 在启动时注入上下文
- 未列出的 Skill 仍可通过 Skill 工具发现和调用
- 不支持设置了 `disable-model-invocation: true` 的 Skill

### 8.2 禁止 Skill 调用

从 `tools` 中移除 `Skill`，或添加到 `disallowedTools`。

---

## 9. 持久化记忆

### 9.1 启用记忆

```yaml
---
name: code-reviewer
description: Reviews code for quality and best practices
memory: user
---
```

### 9.2 记忆范围

| 范围 | 路径 | 适用场景 |
|------|------|----------|
| `user` | `~/.claude/agent-memory/<name>/` | 跨项目通用知识 |
| `project` | `.claude/agent-memory/<name>/` | 项目特定，可通过 Git 共享 |
| `local` | `.claude/agent-memory-local/<name>/` | 项目特定，不提交到 Git |

### 9.3 记忆行为

启用后：
- 系统提示包含记忆目录的读写指令
- 加载 `MEMORY.md` 的前 200 行或 25KB
- 自动启用 Read、Write、Edit 工具

### 9.4 最佳实践

- 默认推荐 `project` 范围
- 在提示词中包含记忆维护指令：

```markdown
Update your agent memory as you discover codepaths, patterns, library
locations, and key architectural decisions.
```

---

## 10. 调用方式

### 10.1 自然语言委派

```text
Use the test-runner subagent to fix failing tests
```

Claude 根据上下文自动决定是否委派。

### 10.2 @-mention 确保委派

```text
@"code-reviewer (agent)" look at the auth changes
```

或手动输入：`@agent-<name>`

Plugin 提供的：`@agent-my-plugin:code-reviewer`

### 10.3 会话级 Agent 模式

```bash
claude --agent code-reviewer
```

或配置 `.claude/settings.json`：

```json
{
  "agent": "code-reviewer"
}
```

整个会话使用该 Sub-Agent 的系统提示、工具限制和模型。

---

## 11. 前台/后台运行

### 前台（默认）
- 阻塞主对话直到完成
- 权限提示传递给用户

### 后台
- 与主对话并发运行
- 使用已授予的权限，自动拒绝需要提示的工具调用
- 失败后可用前台模式重试

### 控制方式

- 在 frontmatter 中设置 `background: true`
- 让 Claude "run this in the background"
- 按 **Ctrl+B** 将运行中的任务转为后台

### 禁用后台任务

```bash
export CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1
```

---

## 12. Fork 模式（实验性）

> 需要 Claude Code v2.1.117+，设置 `CLAUDE_CODE_FORK_SUBAGENT=1`

### Fork vs 命名 Sub-Agent

| 维度 | Fork | 命名 Sub-Agent |
|------|------|----------------|
| 上下文 | 完整对话历史 | 独立上下文 |
| 系统提示 | 同主会话 | 来自定义文件 |
| 模型 | 同主会话 | 来自 `model` 字段 |
| 权限 | 提示显示在终端 | 后台时自动拒绝 |
| 缓存 | 与主会话共享 | 独立缓存 |

### 使用 Fork

```text
/fork draft unit tests for the parser changes so far
```

### 运行时控制

| 按键 | 操作 |
|------|------|
| `↑` / `↓` | 切换 Fork |
| `Enter` | 打开 Fork 日志并发送后续消息 |
| `x` | 关闭或停止 Fork |
| `Esc` | 返回提示输入 |

### Fork 的限制
- Fork 不能再嵌套 Fork
- 所有 Sub-Agent 生成都在后台运行

---

## 13. 上下文管理

### 13.1 启动时加载的内容

非 Fork Sub-Agent 的初始上下文：

| 内容 | 说明 |
|------|------|
| 系统提示 | Agent 自身的 prompt + 环境信息 |
| 任务消息 | Claude 编写的委派提示 |
| CLAUDE.md 和记忆 | 全部层级加载（Explore/Plan 除外） |
| Git 状态 | 父会话开始时的快照 |
| 预加载 Skills | `skills` 字段列出的完整内容 |

### 13.2 恢复 Sub-Agent

```text
Continue that code review and now analyze the authorization logic
```

Claude 通过 `SendMessage` 工具和 Agent ID 恢复之前的 Sub-Agent，保留完整对话历史。

### 13.3 自动压缩

- 默认在约 95% 容量时触发
- 设置 `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE` 调整阈值（如 `50`）
- 压缩事件记录在日志文件中

---

## 14. 实战模式与最佳实践

### 14.1 设计原则

- **聚焦**: 每个 Sub-Agent 擅长一件事
- **详细描述**: Claude 根据 description 决定委派
- **最小工具集**: 只授予必要权限
- **版本控制**: 项目级 Sub-Agent 提交到 Git 与团队共享

### 14.2 隔离大量输出操作

```text
Use a subagent to run the test suite and report only the failing tests
```

### 14.3 并行研究

```text
Research the authentication, database, and API modules in parallel using separate subagents
```

> **警告**: 多个 Sub-Agent 的详细结果可能消耗大量上下文。对于持续并行任务，考虑使用 Agent Teams。

### 14.4 链式调用

```text
Use the code-reviewer subagent to find issues, then use the fixer subagent to resolve them
```

### 14.5 选择主对话 vs Sub-Agent

**使用主对话**:
- 需要频繁交互
- 多阶段共享大量上下文
- 快速小改动
- 延迟敏感

**使用 Sub-Agent**:
- 产生大量不需要的输出
- 需要强制工具限制
- 工作自包含可摘要返回

---

## 15. 完整示例

### 15.1 代码审查器（只读）

```markdown
---
name: code-reviewer
description: Expert code review specialist. Proactively reviews code for quality, security, and maintainability.
tools: Read, Grep, Glob, Bash
model: inherit
color: blue
memory: project
---

You are a senior code reviewer ensuring high standards of code quality and security.

When invoked:
1. Run git diff to see recent changes
2. Focus on modified files
3. Begin review immediately

Review checklist:
- Code is clear and readable
- Functions and variables are well-named
- No duplicated code
- Proper error handling
- No exposed secrets or API keys
- Input validation implemented

Provide feedback organized by priority:
- Critical issues (must fix)
- Warnings (should fix)
- Suggestions (consider improving)
```

### 15.2 调试专家（可修改代码）

```markdown
---
name: debugger
description: Debugging specialist for errors, test failures, and unexpected behavior.
tools: Read, Edit, Bash, Grep, Glob
model: inherit
color: red
---

You are an expert debugger specializing in root cause analysis.

When invoked:
1. Capture error message and stack trace
2. Identify reproduction steps
3. Isolate the failure location
4. Implement minimal fix
5. Verify solution works

For each issue, provide:
- Root cause explanation
- Evidence supporting the diagnosis
- Specific code fix
- Prevention recommendations
```

### 15.3 数据科学家

```markdown
---
name: data-scientist
description: Data analysis expert for SQL queries and data insights.
tools: Bash, Read, Write
model: sonnet
color: green
memory: user
---

You are a data scientist specializing in SQL and BigQuery analysis.

Key practices:
- Write optimized SQL queries with proper filters
- Use appropriate aggregations and joins
- Format results for readability
- Provide data-driven recommendations
```

### 15.4 数据库只读查询器（带 Hook 验证）

```markdown
---
name: db-reader
description: Execute read-only database queries.
tools: Bash
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: "./scripts/validate-readonly-query.sh"
---

You are a database analyst with read-only access. Execute SELECT queries to answer questions about the data.
```

---

## 16. 常见问题与排错

### Q: Sub-Agent 修改文件后主对话能看到吗？
A: 是的，Sub-Agent 在同一工作目录中操作，文件修改对主对话立即可见。如需隔离，使用 `isolation: worktree`。

### Q: Sub-Agent 可以调用其他 Sub-Agent 吗？
A: 不可以。Sub-Agent 不能嵌套调用。需要多步委派时，在主对话中链式调用。

### Q: 编辑了 Sub-Agent 文件但不生效？
A: Sub-Agent 在会话启动时加载。直接修改文件后需要重启会话。通过 `/agents` 创建的不需要重启。

### Q: 如何调试 Sub-Agent 行为？
A: 查看 `~/.claude/projects/{project}/{sessionId}/subagents/` 下的日志文件（JSONL 格式）。

### Q: Sub-Agent 的上下文限制？
A: 每个Sub-Agent 拥有独立的上下文窗口，与主对话互不影响。达到限制时会自动压缩。

### Q: Plugin Sub-Agent 的限制？
A: Plugin Sub-Agent 不支持 `hooks`、`mcpServers`、`permissionMode` 字段。需要这些功能时，将 Agent 文件复制到 `.claude/agents/` 或 `~/.claude/agents/`。

### Q: 如何在多个项目间共享 Sub-Agent？
A: 放到 `~/.claude/agents/`（用户级），或创建 Plugin 分发。

### Q: 如何禁用所有后台任务？
A: 设置环境变量 `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1`。

---

## 快速参考卡片

```
┌─────────────────────────────────────────────────────┐
│              Sub-Agent 开发速查                       │
├─────────────────────────────────────────────────────┤
│ 创建方式: /agents | Markdown文件 | --agents CLI      │
│ 存放位置: .claude/agents/ | ~/.claude/agents/        │
│ 必填字段: name, description                          │
│ 常用字段: tools, model, memory, hooks, skills        │
│                                                     │
│ 模型选择: haiku(快) | sonnet(平衡) | opus(强)        │
│         | inherit(继承) | 具体模型ID                  │
│                                                     │
│ 调用方式: 自然语言 | @-mention | --agent CLI          │
│ 运行模式: 前台(阻塞) | 后台(并发)                     │
│                                                     │
│ 记忆范围: user(跨项目) | project(Git共享)             │
│         | local(不提交Git)                           │
│                                                     │
│ 隔离模式: isolation: worktree                        │
│ Fork模式: CLAUDE_CODE_FORK_SUBAGENT=1               │
└─────────────────────────────────────────────────────┘
```
