# MCP Server 完整开发指南

> 基于 Claude Code 官方文档与 MCP 协议规范整理（2026/06），覆盖协议基础、三种 transport、与 Claude Code 的集成（.mcp.json、scope、OAuth）、官方资源引用、典型 server 剖析、性能与安全最佳实践。

---

## 目录

1. [概述](#1-概述)
2. [MCP 协议基础](#2-mcp-协议基础)
3. [三种 Transport 详解](#3-三种-transport-详解)
4. [Claude Code 集成方式](#4-claude-code-集成方式)
5. [安装作用域：Local / Project / User](#5-安装作用域local--project--user)
6. [`.mcp.json` 完整参考](#6-mcpjson-完整参考)
7. [认证：环境变量、Header、OAuth 2.0](#7-认证环境变量headeroauth-20)
8. [用 Claude Code 自身当 MCP Server](#8-用-claude-code-自身当-mcp-server)
9. [MCP Resources、Prompts、Channels、Tool Search](#9-mcp-resourcespromptschannelstool-search)
10. [构建自己的 MCP Server](#10-构建自己的-mcp-server)
11. [托管与组织级管控](#11-托管与组织级管控)
12. [性能与安全最佳实践](#12-性能与安全最佳实践)
13. [常见问题与排错](#13-常见问题与排错)

---

## 1. 概述

### 什么是 MCP？

**Model Context Protocol (MCP)** 是连接 AI agent 与外部工具、数据源的开放标准。Claude Code 通过 MCP 可以访问 GitHub、Postgres、Sentry、Slack 等数百个外部系统，无需为每个集成写自定义工具。

**一句话：** MCP = AI agent 的 **USB-C** 接口标准。

### 它能解决什么？

| 你想做的 | MCP 之后 |
|---------|---------|
| 让 Claude 看 GitHub issue | 装 GitHub MCP server |
| 让 Claude 查 Postgres 表 | 装 Postgres MCP server |
| 让 Claude 读 Sentry 错误 | 装 Sentry MCP server |
| 让 Claude 联动内部系统 | 自己写一个 MCP server |

### 何时该用 MCP？

✅ **适合：**
- 需要访问多个外部系统（每个都有自己的 API）
- 想避免为每个集成写一遍工具适配代码
- 想让多个 agent（不只是 Claude Code）共用同一套连接

❌ **不适合：**
- 只需要操作本地文件（用内置 Read/Write/Edit 即可）
- 只是想定义一个 Python 函数供 Claude 调用 → 用 [Agent SDK 的 SDK MCP server](../sdk/development-guide.md#6-自定义工具sdk-mcp-server)
- 跨 agent 系统通信 → 用 [A2A 协议](../../topics/agent-protocols.md)

---

## 2. MCP 协议基础

### 2.1 架构

```
┌──────────────┐    JSON-RPC    ┌──────────────┐    stdio/HTTP/SSE    ┌──────────────┐
│  MCP Client  │ ─────────────► │  MCP Server  │ ─────────────────►  │   资源 / 工具  │
│ (Claude Code) │ ◄───────────── │ (你的服务)    │ ◄─────────────────  │   后端系统    │
└──────────────┘                └──────────────┘                       └──────────────┘
```

- **Host**：跑 Claude Code / Agent SDK 的进程
- **Client**：host 内部的 MCP 客户端（SDK/CLI 内置）
- **Server**：独立的 MCP 服务进程（你写的，或第三方）

### 2.2 三大原语（Primitives）

| 原语 | 类比 | 调用方式 | 例子 |
|------|------|---------|------|
| **Tools** | 函数 / 动词 | 模型决定何时调用 | `list_issues`, `query_database` |
| **Resources** | 文件 / 名词 | 用户用 `@server:protocol://path` 引用 | `@github:issue://123` |
| **Prompts** | 模板 / 命令 | 用户输入 `/mcp__server__prompt` | `/mcp__github__pr_review` |

### 2.3 消息格式

MCP 使用 **JSON-RPC 2.0** 作为 payload 格式，HTTP(S) 作为传输层。

### 2.4 工具命名规范

MCP 工具暴露给 Claude 时，命名格式：

```
mcp__<server-name>__<tool-name>
```

例：GitHub server 的 `list_issues` → `mcp__github__list_issues`。

---

## 3. 三种 Transport 详解

### 3.1 对比

| Transport | 进程模型 | 用例 | 配置字段 |
|-----------|---------|------|---------|
| **stdio** | 本地子进程，stdin/stdout JSON-RPC | 本地工具、npx 启动的 server | `command` + `args` + `env` |
| **HTTP / streamable-http** | 远端服务，HTTP POST + SSE 流式响应 | 云托管 server、OAuth 集成 | `type: "http"` + `url` + `headers` |
| **SSE**（deprecated） | 远端服务，单向 SSE | 历史遗留 | `type: "sse"` + `url` + `headers` |
| **WebSocket** | 远端持久双向连接 | server 主动推送事件 | `type: "ws"` + `url` + `headers` |

### 3.2 选型决策树

```
你写的 server 在哪里？
├── 本机进程 ────────────► stdio
└── 远端服务
    ├── 只是请求-响应 ─────► HTTP（推荐）
    ├── 需要 server 主动推送 ► WebSocket
    └── 旧版 ──────────────► SSE（不推荐新用）
```

### 3.3 stdio 详解

适合本地进程。**最简单也最广泛**。

```json
{
  "mcpServers": {
    "filesystem": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem", "/Users/me/projects"]
    }
  }
}
```

**环境变量注入：**
```json
{
  "mcpServers": {
    "github": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-github"],
      "env": {
        "GITHUB_TOKEN": "${GITHUB_TOKEN}"
      }
    }
  }
}
```

> Claude Code 自动为 stdio server 设置 `CLAUDE_PROJECT_DIR` 环境变量指向项目根，server 可读取。`${VAR}` 在加载时展开，未设置时报错；用 `${VAR:-default}` 给默认值。

### 3.4 HTTP 详解

云托管 MCP server 的**推荐方式**。支持 OAuth。

```bash
# 远程 HTTP server
claude mcp add --transport http notion https://mcp.notion.com/mcp

# 带 Bearer token
claude mcp add --transport http secure-api https://api.example.com/mcp \
  --header "Authorization: Bearer your-token"
```

`.mcp.json` 等价形式：
```json
{
  "mcpServers": {
    "notion": {
      "type": "http",
      "url": "https://mcp.notion.com/mcp"
    }
  }
}
```

> `.mcp.json` 中 `streamable-http` 是 `http` 的别名 —— 兼容上游 MCP 规范的命名。

### 3.5 WebSocket 详解

用于 server **主动推送**事件（普通 HTTP 是请求-响应，server 无法主动喊话）。

```bash
claude mcp add-json events-server \
  '{"type":"ws","url":"wss://mcp.example.com/socket","headers":{"Authorization":"Bearer YOUR_TOKEN"}}'
```

> `claude mcp add --transport` 不接受 `ws`，必须用 `add-json`。WebSocket 不支持 OAuth。

### 3.6 配置文件 vs 代码

**Claude Code CLI** → `.mcp.json` 或 `~/.claude.json`
**Agent SDK** → 同时支持：代码里 `mcp_servers` 选项 + 加载 `.mcp.json`

### 3.7 SDK MCP Server（特殊形态）

Agent SDK 提供 **in-process MCP server**：直接在 Python/TS 函数里定义工具，**无需独立进程**。这是 SDK 独有的能力。

```python
from claude_agent_sdk import tool, create_sdk_mcp_server


@tool("get_temperature", "Get current temperature", {"latitude": float, "longitude": float})
async def get_temperature(args):
    return {"content": [{"type": "text", "text": "..."}]}


weather_server = create_sdk_mcp_server(
    name="weather", version="1.0.0", tools=[get_temperature]
)

# 传给 query()
options = ClaudeAgentOptions(
    mcp_servers={"weather": weather_server},
    allowed_tools=["mcp__weather__get_temperature"],
)
```

详见 [Agent SDK 文档 §6](../sdk/development-guide.md#6-自定义工具sdk-mcp-server)。

---

## 4. Claude Code 集成方式

### 4.1 完整命令清单

```bash
# 添加
claude mcp add --transport http <name> <url>
claude mcp add --transport sse  <name> <url>     # deprecated
claude mcp add --transport stdio <name> -- <command> [args...]
claude mcp add-json <name> '<json>'

# 管理
claude mcp list
claude mcp get <name>
claude mcp remove <name>
claude mcp reset-project-choices     # 重置 .mcp.json 审批

# 导入
claude mcp add-from-claude-desktop  # 从 Claude Desktop 导入

# 自身当 server
claude mcp serve                     # 把 Claude Code 暴露为 MCP server
```

### 4.2 添加 HTTP Server（推荐）

```bash
# 基础
claude mcp add --transport http notion https://mcp.notion.com/mcp

# 带 Bearer token
claude mcp add --transport http secure-api https://api.example.com/mcp \
  --header "Authorization: Bearer your-token"
```

### 4.3 添加 stdio Server（本地）

> **关键**：用 `--` 分隔 Claude 自己的选项和 server 命令。

```bash
# 基础
claude mcp add --transport stdio airtable \
  -- npx -y airtable-mcp-server

# 带环境变量
claude mcp add --env AIRTABLE_API_KEY=YOUR_KEY \
  --transport stdio airtable -- npx -y airtable-mcp-server

# 带 server 参数（必须用 -- 分隔）
claude mcp add --env KEY=value --transport stdio myserver \
  -- python server.py --port 8080
```

⚠️ 没有 `--` 会让 Claude Code 误把 server 的 flag（如 `--port`）当成自己的选项。

⚠️ `--env` 后立刻写 server name 会被解析成另一对 env（语法错）。至少隔一个其它选项。

### 4.4 从 JSON 添加

```bash
claude mcp add-json weather-api \
  '{"type":"http","url":"https://api.weather.com/mcp","headers":{"Authorization":"Bearer token"}}'

claude mcp add-json local-weather \
  '{"type":"stdio","command":"/path/to/weather-cli","args":["--api-key","abc123"],"env":{"CACHE_DIR":"/tmp"}}'
```

### 4.5 从 Claude Desktop 导入

```bash
claude mcp add-from-claude-desktop
# → 交互对话框选 server
# 仅 macOS 和 WSL 有效
```

### 4.6 查看 / 管理

```bash
claude mcp list                  # 列出所有 server，pending 标 ⏸
claude mcp get github            # 详情
claude mcp remove github

# 在 Claude Code 内
/mcp                             # 交互面板：显示 tool 数、auth、状态
```

> 服务器名 `workspace` 是 Claude Code 内部保留名 —— 同名配置会被跳过并警告。

### 4.7 动态工具更新

支持 MCP `list_changed` 通知。server 可中途增删工具，Claude Code 自动刷新（无需断连重连）。

### 4.8 自动重连

HTTP/SSE server 中途断开 → 自动指数退避重连（最多 5 次，从 1s 起翻倍）。Stdio server 不自动重连。

启动期连接失败：从 v2.1.121 起，对 5xx / connection refused / timeout 自动重试 3 次。

---

## 5. 安装作用域：Local / Project / User

| Scope | 加载范围 | 团队共享 | 存储位置 |
|-------|---------|---------|---------|
| **Local**（默认） | 仅当前项目 | ❌ | `~/.claude.json` 的项目条目下 |
| **Project** | 仅当前项目 | ✅（通过 git） | 项目根 `.mcp.json` |
| **User** | 你所有项目 | ❌ | `~/.claude.json` |

```bash
claude mcp add --transport http stripe --scope local   https://mcp.stripe.com
claude mcp add --transport http paypal --scope project https://mcp.paypal.com/mcp
claude mcp add --transport http hubspot --scope user   https://mcp.hubspot.com/anthropic
```

> ⚠️ **安全**：`.mcp.json` 默认会被 Claude Code 提示审批后才能用。`reset-project-choices` 可重置审批选择。

### 5.1 优先级

当同名 server 在多处定义时，Claude Code 只连一次，用**最高优先级**的定义（整条记录替换，不合并）：

1. Local
2. Project
3. User
4. Plugin 提供
5. claude.ai connectors

Plugin 和 connector 按 endpoint URL/command 匹配；其余按 server name。

---

## 6. `.mcp.json` 完整参考

```json
{
  "mcpServers": {
    "server-name": {
      // 通用字段（所有 transport）
      "alwaysLoad": false,                       // true = 强制立即加载，不走 tool search
      "timeout": 600000,                         // per-tool 硬超时 ms；最低 1000
      "headersHelper": "/opt/bin/auth.sh"        // 动态生成 headers 的脚本
    },

    // stdio
    "stdio-server": {
      "command": "npx",
      "args": ["-y", "@some/server"],
      "env": { "KEY": "${KEY:-default}" }
    },

    // HTTP / streamable-http / SSE
    "http-server": {
      "type": "http",
      "url": "${API_BASE_URL:-https://api.example.com}/mcp",
      "headers": { "Authorization": "Bearer ${API_KEY}" }
    },

    // HTTP + OAuth
    "oauth-server": {
      "type": "http",
      "url": "https://mcp.example.com/mcp",
      "oauth": {
        "clientId": "your-client-id",
        "callbackPort": 8080,
        "scopes": "channels:read chat:write",
        "authServerMetadataUrl": "https://auth.example.com/.well-known/openid-configuration"
      }
    },

    // WebSocket
    "ws-server": {
      "type": "ws",
      "url": "wss://mcp.example.com/socket",
      "headers": { "Authorization": "Bearer TOKEN" }
    }
  }
}
```

### 6.1 环境变量展开

**支持的语法：**
- `${VAR}` — 展开为 `VAR` 的值
- `${VAR:-default}` — `VAR` 未设时用 `default`

**支持的字段：** `command`、`args`、`env` 的值、`url`、`headers` 的值。

**未设置的变量**：无默认值 → **配置解析失败**。

### 6.2 Plugin 提供的 MCP Server

插件可在 `.mcp.json`（plugin 根）或 `plugin.json`（内联）声明 MCP server。

```json
// plugin.json
{
  "name": "my-plugin",
  "mcpServers": {
    "plugin-api": {
      "command": "${CLAUDE_PLUGIN_ROOT}/servers/api-server",
      "args": ["--port", "8080"]
    }
  }
}
```

可用变量：
- `${CLAUDE_PLUGIN_ROOT}` — plugin 源文件路径
- `${CLAUDE_PLUGIN_DATA}` — 持久状态（plugin 更新不丢）
- `${CLAUDE_PROJECT_DIR}` — 项目根

工具命名：`mcp__plugin_<plugin-name>_<server-name>__<tool-name>`，插件启用时自动连接。

---

## 7. 认证：环境变量、Header、OAuth 2.0

### 7.1 决策树

```
server 需要认证吗？
├── 否 ────────────────────────────────────► 直接用
└── 是
    ├── Bearer token / API key ─────────────► env 或 Authorization header
    ├── 简单 header（Kerberos、SSO）────────► headersHelper
    └── 标准 OAuth 2.0 / 2.1 ──────────────► OAuth flow
```

### 7.2 环境变量 / Header（最简单）

stdio server 用 `env`：
```json
{
  "mcpServers": {
    "github": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-github"],
      "env": { "GITHUB_TOKEN": "${GITHUB_TOKEN}" }
    }
  }
}
```

HTTP/SSE server 用 `headers`：
```json
{
  "mcpServers": {
    "secure-api": {
      "type": "http",
      "url": "https://api.example.com/mcp",
      "headers": { "Authorization": "Bearer ${API_TOKEN}" }
    }
  }
}
```

### 7.3 OAuth 2.0（推荐用于云服务）

Claude Code 在 server 返回 401 / 403 时自动标记需认证，`/mcp` 面板走标准 OAuth 流程。

**两种 OAuth 模式：**

| 模式 | 用法 |
|------|------|
| **Dynamic Client Registration** | server 自动注册 client；Claude 随机选 callback 端口 |
| **预配置 Client ID** | server 需要预注册的 redirect URI；用 `--callback-port` 固定端口 |

```bash
# 动态注册（默认）
claude mcp add --transport http my-server https://mcp.example.com/mcp

# 固定 callback 端口（与预注册 redirect URI 匹配）
claude mcp add --transport http --callback-port 8080 my-server https://mcp.example.com/mcp

# 预配置 client ID + secret
claude mcp add --transport http \
  --client-id your-client-id --client-secret --callback-port 8080 \
  my-server https://mcp.example.com/mcp
```

**JSON 等价形式：**
```json
{
  "mcpServers": {
    "slack": {
      "type": "http",
      "url": "https://mcp.slack.com/mcp",
      "oauth": {
        "clientId": "your-client-id",
        "callbackPort": 8080,
        "scopes": "channels:read chat:write search:read"
      }
    }
  }
}
```

> `--client-secret` 存到系统 keychain（macOS）或凭据文件，**不在 config 中**。CI 中可用 `MCP_CLIENT_SECRET` env 跳过交互输入。

### 7.4 限制 OAuth 作用域

```json
{
  "mcpServers": {
    "slack": {
      "type": "http",
      "url": "https://mcp.slack.com/mcp",
      "oauth": { "scopes": "channels:read chat:write search:read" }
    }
  }
}
```

> `scopes` 比 `authServerMetadataUrl` 和 `/.well-known` 探测到的 scopes 都优先。`offline_access` 会被自动追加以支持 token 刷新。

### 7.5 动态 Header（自定义认证）

对 Kerberos、短 token、内部 SSO 等，用 `headersHelper` 在连接时生成 header：

```json
{
  "mcpServers": {
    "internal-api": {
      "type": "http",
      "url": "https://mcp.internal.example.com",
      "headersHelper": "/opt/bin/get-mcp-auth-headers.sh"
    }
  }
}
```

**要求：**
- 命令 stdout 必须输出 JSON 对象：`{"Authorization": "Bearer xxx"}`
- 10 秒超时
- 每次连接都重跑（无缓存）
- 动态 header 覆盖同名静态 header

**helper 可读取的环境变量：**

| 变量 | 值 |
|------|---|
| `CLAUDE_CODE_MCP_SERVER_NAME` | server 名 |
| `CLAUDE_CODE_MCP_SERVER_URL` | server URL |

> ⚠️ `headersHelper` 执行任意 shell 命令。**项目/local scope 的 helper 只在用户接受 workspace trust 对话框后才会运行**。

### 7.6 401 时 OAuth 自动发现

Server 返回 401 + `WWW-Authenticate` header 指向授权服务器 → Claude Code 自动发现 OAuth 配置（RFC 9728 + 8414 fallback）。

### 7.7 手动 OAuth 流程

```bash
# 1. 添加 server
claude mcp add --transport http sentry https://mcp.sentry.dev/mcp

# 2. 触发认证
claude                       # 进入交互模式
/mcp                         # 面板走 OAuth 流程

# 3. 撤销
# /mcp → Clear authentication
```

---

## 8. 用 Claude Code 自身当 MCP Server

让 **其他应用**（如 Claude Desktop）通过 MCP 调用 Claude Code：

```bash
claude mcp serve
```

在 Claude Desktop 的 `claude_desktop_config.json` 中：
```json
{
  "mcpServers": {
    "claude-code": {
      "type": "stdio",
      "command": "claude",
      "args": ["mcp", "serve"],
      "env": {}
    }
  }
}
```

> ⚠️ `command` 必须指向 `claude` 可执行文件的**完整路径**（`which claude` 查看），否则会报 `spawn claude ENOENT`。

注意：这种方式只把 Claude Code 的工具暴露给外部 MCP client；**client 自己负责用户确认**每个工具调用。

---

## 9. MCP Resources、Prompts、Channels、Tool Search

### 9.1 Resources —— 用 `@` 引用

Resources 是 server 暴露的"可被引用数据"。在 prompt 里输入 `@` 触发自动补全。

格式：`@server:protocol://resource/path`

```
@github:issue://123
@postgres:schema://users
@docs:file://api/authentication
```

可一次引用多个：
```
Compare @postgres:schema://users with @docs:file://database/user-model
```

### 9.2 Prompts —— 当 `/` 命令用

MCP server 可暴露 prompt 模板。Claude Code 中以 `/mcp__servername__promptname` 触发：

```
/mcp__github__list_prs
/mcp__github__pr_review 456
/mcp__jira__create_issue "Bug in login flow" high
```

参数按空格分隔（基于 prompt 定义的 schema）。

### 9.3 Channels —— Server 主动推送

MCP server 可声明 `claude/channel` 能力，作为 **channel** 把外部消息推入 Claude 的 session（CI 结果、监控告警、聊天消息）。Claude 会实时响应。

启动时加 `--channels`：
```bash
claude --channels
```

详见 [Channels 文档](https://code.claude.com/docs/en/channels) 和 [Channels reference](https://code.claude.com/docs/en/channels-reference)。

### 9.4 Elicitation —— Server 主动问用户

MCP server 可以在任务中间向用户请求结构化输入（表单模式或浏览器跳转模式）。无需配置，dialog 会自动出现。

要自动响应：用 [Elicitation hook](https://code.claude.com/docs/en/hooks#elicitation)。

### 9.5 Tool Search —— 大工具集的性能关键

**默认开启**。MCP 工具太多时（>20 个），全部 tool definitions 会塞满 context window。Tool Search 只在 Claude 需要时按需加载工具定义。

控制方式：

| `ENABLE_TOOL_SEARCH` 值 | 行为 |
|-------------------------|------|
| （unset） | 全部 MCP 工具延迟加载；Vertex AI / 非 first-party proxy 自动 fallback 为 upfront 加载 |
| `true` | 强制延迟加载（即使在 Vertex 或 proxy） |
| `auto` | 阈值模式：context window 10% 以内时 upfront，否则延迟 |
| `auto:N` | 自定义阈值（0-100） |
| `false` | 全部 upfront 加载，无延迟 |

```bash
ENABLE_TOOL_SEARCH=auto:5 claude
ENABLE_TOOL_SEARCH=false claude
```

**跳过延迟（重要工具立即可见）：**
```json
{
  "mcpServers": {
    "core-tools": {
      "type": "http",
      "url": "https://mcp.example.com/mcp",
      "alwaysLoad": true
    }
  }
}
```

或 server 在 `tools/list` 中标记单个工具 `"anthropic/alwaysLoad": true`。

> `alwaysLoad: true` 会阻塞启动直到 server 连接（默认 5s 超时）。其他 server 仍在后台连接。

**Tool search 限制：**
- 需要支持 `tool_reference` 块的模型 —— **Haiku 不支持**
- Vertex AI：需 Sonnet 4.5+ 或 Opus 4.5+
- 通过非 first-party proxy（如 LiteLLM）通常不支持

### 9.6 MCP 输出限制

- **警告阈值**：任何 MCP 工具输出 > 10,000 tokens 时弹警告
- **默认上限**：25,000 tokens（`MAX_MCP_OUTPUT_TOKENS` 调整）
- **单个工具覆盖**：server 在 `tools/list` 中标 `_meta["anthropic/maxResultSizeChars"]: 200000`（上限 500,000）
- 图片数据始终受 token 上限约束

```bash
export MAX_MCP_OUTPUT_TOKENS=50000
claude
```

---

## 10. 构建自己的 MCP Server

### 10.1 用官方脚手架

```bash
/plugin install mcp-server-dev@claude-plugins-official
/reload-plugins
/mcp-server-dev:build-mcp-server
```

Claude 会问你用例，scaffold 一个 stdio 或 HTTP server。

### 10.2 自己写（Python）

详见 [MCP Build server 文档](https://modelcontextprotocol.io/docs/develop/build-server)。

最小示例（stdio）：

```python
import asyncio
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent


server = Server("my-tools")


@server.list_tools()
async def list_tools():
    return [
        Tool(
            name="hello",
            description="Say hello to a name",
            inputSchema={
                "type": "object",
                "properties": {"name": {"type": "string"}},
                "required": ["name"],
            },
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict):
    if name == "hello":
        return [TextContent(type="text", text=f"Hello, {arguments['name']}!")]
    raise ValueError(f"Unknown tool: {name}")


async def main():
    async with stdio_server() as (read, write):
        await server.run(read, write, server.create_initialization_options())


asyncio.run(main())
```

### 10.3 自己写（TypeScript）

```typescript
import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";

const server = new Server(
  { name: "my-tools", version: "1.0.0" },
  { capabilities: { tools: {} } }
);

server.setRequestHandler("tools/list", async () => ({
  tools: [{
    name: "hello",
    description: "Say hello to a name",
    inputSchema: {
      type: "object",
      properties: { name: { type: "string" } },
      required: ["name"]
    }
  }]
}));

server.setRequestHandler("tools/call", async (req) => {
  if (req.params.name === "hello") {
    return {
      content: [{ type: "text", text: `Hello, ${req.params.arguments.name}!` }]
    };
  }
  throw new Error(`Unknown tool: ${req.params.name}`);
});

const transport = new StdioServerTransport();
await server.connect(transport);
```

### 10.4 发布到 Anthropic Directory

构建完成后可提交到 [Anthropic Directory](https://claude.ai/directory)，让其他 Claude Code 用户一键 `claude mcp add`。

### 10.5 关键设计原则

| 维度 | 建议 |
|------|------|
| **Description** | 写清楚"何时用"（决定 Claude 是否调用） |
| **Server instructions** | 写明工具类别、何时该搜（Tool Search 时尤其重要） |
| **readOnlyHint** | 无副作用的工具标 `true`，Claude 会并行调用 |
| **工具数量** | 一个 server 几十个工具 → 启用 Tool Search |
| **大输出** | 标 `anthropic/maxResultSizeChars`，避免持久化到磁盘 |
| **错误** | handler 内 `is_error: true` 而不是抛异常（让循环继续） |

> Claude Code 会截断 description 和 server instructions 到 **2KB**。**关键信息放最前面**。

---

## 11. 托管与组织级管控

### 11.1 Managed MCP Configuration

企业/团队管理员可集中管控可用的 MCP server 集合。详见 [Managed MCP](https://code.claude.com/docs/en/managed-mcp)。

通过 `managed-mcp.json` + `allowedMcpServers` / `deniedMcpServers` 控制。

### 11.2 安全审计要点

- **项目级 `.mcp.json`** → 用户审批后才生效
- **本地 scope 不会进入 git**
- **`headersHelper` 执行任意 shell** → 仅在 workspace trust 后运行
- **Trust 但验证**：每个 server 来源审计
- **Prompt injection 风险**：server 抓取的外部内容可能含恶意指令 → 详见 [Claude Code Security](https://code.claude.com/docs/en/security)

---

## 12. 性能与安全最佳实践

### 12.1 性能

| 场景 | 优化 |
|------|------|
| 工具很多（>20） | 开启 Tool Search（默认） |
| 高频访问的关键工具 | `alwaysLoad: true` |
| 大数据查询结果 | server 端分页或 `_meta["anthropic/maxResultSizeChars"]` |
| 多个 MCP server 启动慢 | 用 HTTP transport，避免 npx 重复冷启动 |
| 输出超限被持久化到磁盘 | 调高 `MAX_MCP_OUTPUT_TOKENS` 或让 server 标注 `maxResultSizeChars` |

### 12.2 安全

| 维度 | 建议 |
|------|------|
| **认证凭据** | 不进 `.mcp.json` 提交；用 `${VAR}` 引用 env |
| **OAuth secret** | 自动存 keychain；CI 用 `MCP_CLIENT_SECRET` |
| **HTTP server** | 默认走 OAuth；自定义 auth 用 `headersHelper` |
| **stdio server args** | 不接受 Claude Code 的 prompt 注入改写 |
| **server 来源** | 只连可信 server；外部内容存在 prompt injection 风险 |
| **企业管控** | 用 `managed-mcp.json` + allow/deny 列表 |

### 12.3 工具设计

| 原则 | 为什么 |
|------|--------|
| Description 写"何时用" | Claude 决定调不调用你的工具 |
| `readOnlyHint: true` 在纯读工具上 | 触发并行调用 |
| 输入 schema 严格 | 减少 Claude 误传参 |
| 返回 `isError: true` 不抛异常 | 循环继续 |
| 工具粒度合适 | 太大 → Claude 不知何时用；太小 → 调用开销 |
| 命名清晰一致 | 让 server 的 capability 易发现 |

---

## 13. 常见问题与排错

### 13.1 `claude mcp list` 显示 `⏸ Pending approval`

`.mcp.json` 中的 server 还没被审批。进入交互模式 `claude` → `/mcp` → review。或者：

```bash
claude mcp reset-project-choices
```

### 13.2 Server 状态 `failed`

打开 `/mcp` 看错误详情，常见原因：
- **环境变量未设置**：检查 `env` 字段
- **包未安装**：`npx` 包名错 / Node.js 不在 PATH
- **数据库连接串错**：DSN 格式、端口、网络
- **远端不可达**：防火墙、URL 错、证书

### 13.3 Claude 看到工具但不用

**没有授权**。在 `allowedTools` 中加 `mcp__<server>__*` 或具体工具名。

```typescript
allowedTools: ["mcp__github__list_issues", "mcp__github__*"]
```

### 13.4 OAuth 失败：incompatible auth server

server 不支持 Dynamic Client Registration。需要：

1. 在 server 的开发者门户注册 OAuth app
2. 注册 redirect URI（`http://localhost:PORT/callback`）
3. 用 `--client-id` + `--client-secret` + `--callback-port`

### 13.5 Connection timeout

默认 60 秒。如果 server 启动慢：
- 用更轻量的 server
- 提前预热
- 检查 server 启动日志

### 13.6 MCP 工具输出被截断到文件

默认阈值 25,000 tokens。两种调高方法：

```bash
export MAX_MCP_OUTPUT_TOKENS=50000
```

或让 server 在 `tools/list` 中标注：
```json
{
  "name": "get_schema",
  "_meta": { "anthropic/maxResultSizeChars": 200000 }
}
```

### 13.7 `claude mcp serve` 报 `spawn claude ENOENT`

`command` 用了 `claude` 但 PATH 里找不到。用完整路径：

```bash
which claude
# /opt/homebrew/bin/claude

# 在 config 里
{ "command": "/opt/homebrew/bin/claude", "args": ["mcp", "serve"] }
```

### 13.8 用 WebFetch 替代 Claude Code 内置 WebFetch

```bash
claude mcp add --transport http firecrawl https://mcp.firecrawl.dev/mcp \
  --header "Authorization: Bearer YOUR_FIRECRAWL_KEY"
```

---

## 附录：常见 MCP Server 一览

| Server | 用途 | 安装 |
|--------|------|------|
| **GitHub** | 仓库、Issue、PR、Actions | `@modelcontextprotocol/server-github` |
| **Postgres** | 查数据库 | `@modelcontextprotocol/server-postgres` |
| **Filesystem** | 读沙箱目录 | `@modelcontextprotocol/server-filesystem` |
| **Playwright** | 浏览器自动化 | `@playwright/mcp` |
| **Sentry** | 错误监控 | `https://mcp.sentry.dev/mcp` |
| **Notion** | 文档管理 | `https://mcp.notion.com/mcp` |
| **Slack** | 团队聊天 | `https://mcp.slack.com/mcp` |
| **Stripe** | 支付 | `https://mcp.stripe.com` |
| **Firecrawl** | 网页抓取 | `https://mcp.firecrawl.dev/mcp` |
| **Chrome DevTools** | 浏览器调试 | `@anthropic-ai/chrome-devtools-mcp` |

完整列表：[Anthropic Directory](https://claude.ai/directory) 和 [MCP servers repo](https://github.com/modelcontextprotocol/servers)。

---

## 相关文档

- [Agent SDK 完整指南 §7](../sdk/development-guide.md#7-连接外部-mcp-server) — 在 SDK 中接入 MCP
- [Agent 协议与多 Agent 系统](../../topics/agent-protocols.md) — A2A 协议，与 MCP 互补的 agent 互操作
- [MCP 官方协议](https://modelcontextprotocol.io/) — 完整规范
- [Claude Code MCP 文档](https://code.claude.com/docs/en/mcp) — Claude Code 官方 MCP 参考