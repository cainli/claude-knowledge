# Agent 协议与多 Agent 系统（A2A）

> 基于 A2A Protocol v1.0.1 官方规范整理（2026/06）。覆盖 Google/LF A2A 协议核心、与 MCP 的关系、多 Agent 互操作架构、与 Claude Agent SDK 的集成路径。

---

## 目录

1. [概述](#1-概述)
2. [A2A 与 MCP：互补不竞争](#2-a2a-与-mcp互补不竞争)
3. [核心角色](#3-核心角色)
4. [核心通信元素](#4-核心通信元素)
5. [交互机制](#5-交互机制)
6. [Agent Card](#6-agent-card)
7. [Messages 与 Parts](#7-messages-与-parts)
8. [Tasks 与生命周期](#8-tasks-与生命周期)
9. [Artifacts：具体交付物](#9-artifacts具体交付物)
10. [Agent Discovery](#10-agent-discovery)
11. [Streaming 与异步](#11-streaming-与异步)
12. [认证与多租户](#12-认证与多租户)
13. [扩展机制](#13-扩展机制)
14. [A2A + MCP + Claude 集成架构](#14-a2a--mcp--claude-集成架构)
15. [何时该用 A2A](#15-何时该用-a2a)
16. [快速上手](#16-快速上手)

---

## 1. 概述

### 什么是 A2A？

**Agent2Agent (A2A) Protocol** 是 Google 发起、捐给 Linux Foundation 的开放标准，用于 **不同框架、不同厂商的 AI agent 之间**的无缝通信与协作。

> 在 LangGraph、CrewAI、Semantic Kernel、ADK、自研 agent 之间，A2A 提供"通用语"。

### 关键特性

| 特性 | 说明 |
|------|------|
| **互操作性** | 连接不同平台（LangGraph / CrewAI / Semantic Kernel / 自研）的 agent |
| **复杂工作流** | 让 agent 委派子任务、交换信息、协调行动 |
| **安全与黑盒** | Agent 互不暴露内部 memory、工具、专有逻辑 |
| **可扩展** | 通过正式扩展 + 自定义绑定增加能力 |
| **企业就绪** | v1.0 已 GA，AWS、Cisco、Google、IBM、Microsoft、Salesforce、ServiceNow 等联合治理 |

### 治理

A2A 由 Google 捐给 Linux Foundation。技术指导委员会包含 AWS / Cisco / Google / IBM Research / Microsoft / Salesforce / SAP / ServiceNow 代表。**Apache 2.0 协议**。

### A2A 不是什么

| 不是 | 用什么替代 |
|------|----------|
| Agent 开发框架（LangGraph / CrewAI / ADK） | 用这些框架做 agent；A2A 做它们之间的通信 |
| 子 agent 或 tool-call 协议 | 用框架原生原语或 MCP |
| MCP 的替代品 | MCP = agent ↔ tool；A2A = agent ↔ agent；互补 |
| Slack / Discord / 微信之类的聊天应用 | A2A 是机器对机器协议，面向自主 agent |

---

## 2. A2A 与 MCP：互补不竞争

这是最常见的误解。两者解决**完全不同**的问题：

```
┌─────────────────────────┐
│   Agent (任意框架)       │
│   ┌─────────────────┐   │
│   │  MCP 工具集      │   │  ← MCP: 给 agent 装工具
│   │  • GitHub       │   │
│   │  • Postgres     │   │
│   │  • Slack        │   │
│   └─────────────────┘   │
│   ┌─────────────────┐   │
│   │  A2A 通信能力     │   │  ← A2A: 让 agent 找同伴
│   │  • 远端 sales    │   │
│   │    agent        │   │
│   │  • 远端 research │   │
│   │    agent        │   │
│   └─────────────────┘   │
└─────────────────────────┘
```

| 维度 | MCP | A2A |
|------|------|------|
| **谁和谁通信** | Agent ↔ 工具 / API / 资源 | Agent ↔ Agent |
| **典型用例** | 接 GitHub、读 DB、调 Slack | 委派子任务、协作交付 |
| **协议层** | JSON-RPC over stdio/HTTP/SSE | JSON-RPC over HTTP(S) |
| **黑盒程度** | 工具实现对 agent 透明 | Agent 内部对 client 不透明 |
| **关系** | 给 agent 装技能 | 让 agent 找同事 |

**实践中的组合：**

1. 用 **MCP** 给单个 agent 装上 GitHub / SQL / Slack 等工具
2. 用 **A2A** 让这个专业化 agent 安全地与其它 agent 跨框架协作

---

## 3. 核心角色

```
┌──────────┐   发起请求    ┌──────────────┐
│   User   │ ───────────► │ A2A Client   │
│ (人或服务)│              │ (代理 user)   │
└──────────┘              └──────┬───────┘
                                 │ A2A protocol
                                 ▼
                          ┌──────────────┐
                          │ A2A Server   │
                          │ (Remote      │
                          │  Agent)      │
                          └──────────────┘
```

| 角色 | 是什么 |
|------|--------|
| **User** | 最终用户（人或自动化服务）。发起请求或定义目标 |
| **A2A Client** | 代表 user 的应用 / 服务 / 另一个 agent。用 A2A 协议发起通信 |
| **A2A Server (Remote Agent)** | 暴露 HTTP endpoint 实现 A2A 的 AI agent。接收请求，处理任务，返回结果或状态 |

**核心约束**：从 client 视角，remote agent 是**不透明（黑盒）** —— 内部 memory、tools、逻辑一律不暴露。这保护了 IP 和商业机密。

---

## 4. 核心通信元素

| 元素 | 描述 | 用途 |
|------|------|------|
| **Agent Card** | JSON 元数据文档，描述 agent 的身份、能力、endpoint、skills、auth 需求 | 让 client 发现 agent，安全高效地接入 |
| **Task** | 有状态的工作单元，由 agent 发起，有唯一 ID 和生命周期 | 追踪长任务、支持多轮交互与协作 |
| **Message** | Client 和 agent 的单轮通信，包含 content 和 role（`"user"` 或 `"agent"`） | 传递指令、上下文、问题、答案、状态更新 |
| **Part** | Message 和 Artifact 的基础容器。包含 text / raw / url / data 中的一种 | 灵活承载多模态内容 |
| **Artifact** | Agent 任务期间产生的具体产出（文档、图片、结构化数据） | 交付可结构化、可检索的结果 |

### Part 的 oneof 字段结构

每个 Part 必须恰好包含以下**一个**：

| 字段 | 类型 | 说明 |
|------|------|------|
| `text` | string | 纯文本 |
| `raw` | bytes | 二进制文件（内联） |
| `url` | string | 外部文件 URI |
| `data` | JSON | 结构化数据（机器可读） |

可选字段：
- `mediaType`：MIME（如 `"text/plain"`、`"image/png"`、`"application/json"`）
- `filename`：可选文件名
- `metadata`：额外 key-value

---

## 5. 交互机制

A2A 支持多种交互模式，适应不同响应速度和持久性需求：

| 机制 | 用法 |
|------|------|
| **Request/Response（Polling）** | 短任务。客户端轮询 server 获取更新 |
| **Streaming with SSE** | 长任务。客户端发起流，server 通过开放的 HTTP 连接实时推送增量结果 |
| **Push Notifications** | 超长任务或断连场景。Server 在重大状态变化时主动回调 client 提供的 webhook |

选择原则：
- 简单短任务 → Request/Response
- 长任务需实时反馈 → SSE
- 任务跨越断连 / 异步 → Push Notifications

---

## 6. Agent Card

### 6.1 是什么

Agent Card = 数字名片。一个 JSON 文档，供 client 做发现和接入决策。

**位置：** 通常在 `/.well-known/agent.json`。

### 6.2 包含的信息

| 字段 | 说明 |
|------|------|
| `identity` | agent 的标识 |
| `serviceEndpoint` | URL，A2A server 的 HTTP endpoint |
| `capabilities` | A2A 能力（streaming / pushNotifications 等） |
| `authentication` | 认证要求（schemes、credentials） |
| `skills` | agent 能做什么的列表 |

### 6.3 用途

Client 解析 Agent Card 来决定：
1. 这个 agent 适不适合这个任务？
2. 请求怎么构造？
3. 怎么安全通信？

---

## 7. Messages 与 Parts

### 7.1 Message 结构

```json
{
  "role": "user",              // 或 "agent"
  "messageId": "uuid",
  "parts": [
    { "text": "查找上周营收数据" },
    { "data": { "filter": { "region": "APAC" } } }
  ]
}
```

### 7.2 Part 的灵活性

A2A **与模态无关** —— 一个消息可以混合文本、文件、结构化数据。

例：客户支持场景
```json
{
  "role": "user",
  "parts": [
    { "text": "这是订单截图，请解释这个错误" },
    {
      "url": "https://customer.example.com/uploads/order-12345.png",
      "mediaType": "image/png"
    }
  ]
}
```

---

## 8. Tasks 与生命周期

### 8.1 Task 是什么

Agent 启动的**有状态工作单元**：
- 有唯一 ID
- 有定义好的生命周期（submitted → working → completed/failed/canceled）
- 可跨多轮交互追踪

### 8.2 与 Message 的区别

| 维度 | Task | Message |
|------|------|---------|
| 持续时间 | 长，可能跨多次交互 | 单轮 |
| 状态 | 完整生命周期 | 无 |
| 用途 | 实际执行 | 传递信息 |

### 8.3 Server 响应可以是 Task 或 Message

- 短问题：server 直接返回 Message
- 长任务：server 返回 Task，client 跟进（poll / stream / push）

---

## 9. Artifacts：具体交付物

### 9.1 是什么

Artifact = agent 任务期间生成的**具体产出**。不同于通用 Message，Artifact 是"实际交付物"。

例子：
- 生成的 PDF 报告
- 渲染的图表
- 结构化数据表

### 9.2 结构

```json
{
  "artifactId": "uuid",
  "name": "Q1 Revenue Report",
  "parts": [
    {
      "mediaType": "application/pdf",
      "url": "https://agent.example.com/artifacts/q1-report.pdf"
    }
  ]
}
```

可以增量流式传给 client，与 Task 生命周期紧密关联。

---

## 10. Agent Discovery

### 10.1 流程

```
Client                Registry / Catalog           A2A Server
  │                          │                         │
  │  GET /.well-known/...    │                         │
  │ ───────────────────────► │                         │
  │                          │  GET /.well-known/agent.json
  │                          │ ──────────────────────► │
  │                          │ ◄────────────────────── │
  │                          │     AgentCard JSON      │
  │  AgentCard JSON          │                         │
  │ ◄─────────────────────── │                         │
```

### 10.2 发现方式

1. **直接**：client 已知 server URL（私域部署、内部系统）
2. **目录/注册中心**：通过 catalog 服务聚合 Agent Cards（公网、跨组织）
3. **链接传递**：Agent Card 嵌在其它 Agent Card 的 skill 中（链式发现）

---

## 11. Streaming 与异步

### 11.1 SSE Streaming

客户端发起流 → server 在开放的 HTTP 连接上推送增量结果或状态更新。

典型场景：长任务的实时进度反馈。

### 11.2 Push Notifications

超长任务（小时/天级）或客户端会断连的场景。Server 在关键状态变化时主动回调 client 提供的 webhook。

Client 需在请求中提供 webhook URL 和认证凭据。

---

## 12. 认证与多租户

### 12.1 认证

A2A 依赖标准 Web 安全实践：

- 认证要求声明在 **Agent Card** 中
- 凭据（OAuth token、API key）通过 **HTTP headers** 传递（**与 A2A 消息体分离**）
- 不在协议消息里混入凭据

### 12.2 多租户

详见 [Multi-Tenancy](https://a2a-protocol.org/latest/topics/multi-tenancy/)。要点：

- Agent Card 可声明每个租户的能力差异
- 多租户隔离可在 transport 层和 message 层同时实现
- 推荐配合 OAuth scope 做细粒度权限

---

## 13. 扩展机制

### 13.1 扩展能做什么

A2A v1.0 支持正式扩展 —— 在 Agent Card 中声明，让 client 知道 server 支持什么"非核心"功能。

### 13.2 自定义协议绑定

可以把 A2A 绑定到其它传输 / 序列化（如 gRPC、QUIC）。详见 [Custom Protocol Bindings](https://a2a-protocol.org/latest/extensions/custom-bindings/)。

### 13.3 扩展治理

按分层流程提升（tiered promotion），核心保持稳定。详见 [Extension Governance](https://a2a-protocol.org/latest/extensions/governance/)。

---

## 14. A2A + MCP + Claude 集成架构

### 14.1 三层协议栈

```
┌────────────────────────────────────────────────────────┐
│  应用层                                                 │
│  • A2A Client（你的应用 / 另一个 Claude agent）           │
│  • 通过 A2A 发现并委派任务给远端 agent                   │
└─────────────┬──────────────────────────────────────────┘
              │
              ▼  JSON-RPC over HTTP(S)
┌────────────────────────────────────────────────────────┐
│  A2A 层                                                 │
│  • Agent Card 发现                                      │
│  • Task / Message / Part / Artifact 编排                │
│  • Streaming / Push Notifications                      │
└─────────────┬──────────────────────────────────────────┘
              │
              ▼  A2A server 是任意的 agent 实现
┌────────────────────────────────────────────────────────┐
│  Agent 实现                                             │
│  • Claude Agent SDK（最常用）                            │
│  • LangGraph / CrewAI / Semantic Kernel / ADK / 自研    │
│  • 通过 MCP 连接工具                                     │
└─────────────┬──────────────────────────────────────────┘
              │
              ▼  JSON-RPC over stdio/HTTP/SSE
┌────────────────────────────────────────────────────────┐
│  MCP 层                                                 │
│  • GitHub / Postgres / Sentry / Slack / 自定义工具      │
└────────────────────────────────────────────────────────┘
```

### 14.2 典型集成模式

#### 模式 1：A2A server = Claude Agent SDK 应用

```
┌─────────────────────┐         ┌──────────────────────────┐
│  A2A Client         │  A2A    │  A2A Server              │
│  (任意 agent/应用)   │ ──────► │  Claude Agent SDK        │
│                     │         │  + MCP tools             │
└─────────────────────┘         │  + Sub-Agents            │
                                └──────────────────────────┘
```

#### 模式 2：Claude Code 自身作为 A2A Client

Claude Code 当前通过 MCP 连接工具。如果你想让 Claude Code 调用其它远端 agent（A2A server），可以：

- 写一个 A2A MCP adapter（**MCP 把 A2A 协议包装成工具**）—— Claude Code 看到的就是几个 tool：`a2a_delegate_to_research_agent`、`a2a_get_task_status` 等
- 详见下面的"快速上手"

#### 模式 3：Agent Team（Claude Code 内置）

Claude Code 自带的 [Agent Teams](https://code.claude.com/docs/en/agent-teams) 是另一条多 agent 路径，但用 Claude Code 自己的消息总线。**A2A 更适合跨框架、跨厂商、跨网络边界**的场景。

### 14.3 何时选哪个

| 场景 | 推荐 |
|------|------|
| 多 Claude Code 协同 | Claude Code Agent Teams |
| 你的应用 + Claude 工具调用 | Claude Agent SDK + MCP |
| 跨框架 agent 协作 | A2A |
| 跨厂商 agent 协作（公网/异构） | A2A |
| 让外部 agent 用 Claude Code 工具 | Claude Agent SDK 暴露 A2A endpoint |
| 集成企业内部多个异构 agent | A2A（标准互操作） |

---

## 15. 何时该用 A2A

### 15.1 适合

✅ 不同框架的 agent 需要协作（LangGraph + Claude + CrewAI + 自研）
✅ 跨组织/跨厂商的 agent 集成（合作伙伴、客户）
✅ 复杂工作流，需要 agent 委派和编排
✅ 需要保护 IP —— 不希望暴露 agent 内部实现
✅ 企业级多租户 SaaS agent 平台

### 15.2 不适合

❌ 单 agent + 多个工具 → 用 MCP
❌ 单一框架内的多 agent → 用框架原生（LangGraph subgraphs、CrewAI crews）
❌ 同一 Claude Code 内多个 sub-agent → 用 [Sub-Agent](../guides/sub-agents/development-guide.md)
❌ 简单的请求-响应 API → 用 REST / GraphQL

---

## 16. 快速上手

### 16.1 安装 SDK

A2A 官方 SDK：Python / JavaScript / Java / C#/.NET / Golang / Rust

```bash
# Python
pip install a2a-sdk

# TypeScript
npm install @a2a-js/sdk
```

### 16.2 定义 Agent Skills 和 Agent Card

```python
# my_agent.py
from a2a.types import AgentCard, AgentSkill


skill = AgentSkill(
    id="research",
    name="Web Research",
    description="Search the web and synthesize findings on a topic",
    input_modes=["text"],
    output_modes=["text", "application/json"],
)

agent_card = AgentCard(
    name="research-agent",
    description="Performs multi-source web research and returns a structured report",
    url="http://localhost:8000/",
    skills=[skill],
    capabilities={"streaming": True},
)
```

### 16.3 实现 Agent Executor

```python
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue


class ResearchAgentExecutor(AgentExecutor):

    async def execute(self, context: RequestContext, event_queue: EventQueue):
        user_text = context.get_user_input()
        # 调你的实际逻辑（这里调 Claude Agent SDK / LangGraph / 自研）
        report = await do_research(user_text)

        # 推回结果
        await event_queue.enqueue_event({
            "artifact": {
                "artifactId": "report-1",
                "name": "Research Report",
                "parts": [{"text": report}],
            }
        })

    async def cancel(self, context: RequestContext, event_queue: EventQueue):
        # 处理取消逻辑
        ...
```

### 16.4 启动 Server

```python
from a2a.server import A2AServer


server = A2AServer(agent_card=agent_card, executor=ResearchAgentExecutor())
server.start(host="0.0.0.0", port=8000)
```

### 16.5 客户端调用

```python
from a2a.client import A2AClient


async with A2AClient("http://research-agent:8000/") as client:
    task = await client.send_message(
        message={
            "role": "user",
            "parts": [{"text": "总结过去一周 AI agent 领域最重要进展"}],
        }
    )

    # 流式结果
    async for event in client.stream_task(task.id):
        if event.type == "artifact":
            print("Got artifact:", event.artifact.name)
        elif event.type == "status":
            print("Status:", event.status.state)
```

### 16.6 整合 Claude Agent SDK 作为 A2A Server

```python
# claude_a2a_server.py
from a2a.server import A2AServer
from claude_agent_sdk import query, ClaudeAgentOptions


class ClaudeResearchExecutor:
    async def execute(self, context, event_queue):
        async for msg in query(
            prompt=context.get_user_input(),
            options=ClaudeAgentOptions(
                allowed_tools=["WebSearch", "WebFetch"],
                mcp_servers={...},   # MCP 工具
            ),
        ):
            # 把 Claude 的输出流映射到 A2A events
            await event_queue.enqueue_event(msg)


server = A2AServer(
    agent_card=claude_agent_card,
    executor=ClaudeResearchExecutor(),
)
server.start(port=8000)
```

这样其它 agent（任何框架）就能通过 A2A 调用一个 Claude-backed 的研究 agent。

### 16.7 把 A2A Client 包装为 MCP Server（让 Claude Code 用）

```python
# a2a_mcp_bridge.py
from mcp.server import Server
from mcp.types import Tool, TextContent
import httpx


server = Server("a2a-bridge")
RESEARCH_AGENT_URL = "http://research-agent:8000/"


@server.list_tools()
async def list_tools():
    return [
        Tool(
            name="delegate_to_research_agent",
            description="委托研究任务给远端 A2A research agent",
            inputSchema={
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
        )
    ]


@server.call_tool()
async def call_tool(name, args):
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{RESEARCH_AGENT_URL}/v1/message:send",
            json={
                "message": {
                    "role": "user",
                    "parts": [{"text": args["query"]}],
                }
            },
        )
        data = resp.json()
        return [TextContent(type="text", text=str(data))]
```

Claude Code 用：
```json
// .mcp.json
{
  "mcpServers": {
    "a2a-bridge": {
      "command": "python",
      "args": ["a2a_mcp_bridge.py"]
    }
  }
}
```

现在 Claude Code 可以 `delegate_to_research_agent` 把子任务交给远端 A2A agent。

---

## 附录

### 资源

- [A2A 官方协议](https://a2a-protocol.org/) — v1.0.1 完整规范
- [A2A GitHub](https://github.com/a2aproject/A2A) — 24.4k stars
- [A2A + MCP 深度解析](https://a2a-protocol.org/latest/topics/a2a-and-mcp/)
- [DeepLearning.AI A2A 课程](https://www.deeplearning.ai/short-courses/)
- [A2A Python Quickstart](https://a2a-protocol.org/latest/tutorials/python-quickstart/)

### 治理

- Apache License 2.0
- Linux Foundation 托管
- TSC: AWS / Cisco / Google / IBM Research / Microsoft / Salesforce / SAP / ServiceNow

---

## 相关文档

- [MCP Server 开发指南](../guides/mcp/development-guide.md) — agent ↔ tool 协议
- [Agent SDK 完整指南](../guides/sdk/development-guide.md) — 在 Claude 上构建 agent
- [Sub-Agent 开发指南](../guides/sub-agents/development-guide.md) — Claude Code 内的 sub-agent
- [RAG 与知识管理架构](rag-knowledge-architecture.md) — agent 怎么读你的私有知识