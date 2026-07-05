# Claude Agent SDK 完整开发指南

> 基于 Claude Code 官方文档整理（2026/06），覆盖 Python 与 TypeScript SDK 的完整生命周期：安装、查询、自定义工具、MCP 集成、Sub-Agent、Hooks、权限、Session、托管与 CI/CD。

---

## 目录

1. [概述](#1-概述)
2. [安装与环境](#2-安装与环境)
3. [快速开始：第一个 Agent](#3-快速开始第一个-agent)
4. [`query`、消息流与 Agent Loop 内部机制](#4query消息流与-agent-loop-内部机制)
5. [工具与权限控制](#5-工具与权限控制)
6. [自定义工具（SDK MCP Server）](#6-自定义工具sdk-mcp-server)
7. [连接外部 MCP Server](#7-连接外部-mcp-server)
8. [Hooks：拦截与控制行为](#8-hooks拦截与控制行为)
9. [Sub-Agent：隔离与并行](#9-sub-agent隔离与并行)
10. [Session：多轮、恢复与会话客户端](#10-session多轮恢复与会话客户端)
11. [结构化输出与流式响应](#11-结构化输出与流式响应)
12. [Headless / CLI 模式](#12-headless--cli-模式)
13. [托管：Docker / K8s / 沙箱](#13-托管docker--k8s--沙箱)
14. [CI/CD 集成](#14-cicd-集成)
15. [可观测性（OpenTelemetry）](#15-可观测性opentelemetry)
16. [多租户隔离与安全](#16-多租户隔离与安全)
17. [离线环境开发 Agent（专章）](#17-离线环境开发-agent专章)
18. [常见问题与排错](#18-常见问题与排错)

> **离线开发读者**：可直接跳 [§17 离线环境开发 Agent](#17-离线环境开发-agent专章)，并配合 [API 速查表](./api-cheatsheet.md) 与 [离线示例工程](./examples/offline-agent/)。

---

## 1. 概述

### 什么是 Claude Agent SDK？

Agent SDK 把 Claude Code 的能力以 Python 和 TypeScript 库的形式暴露出来，让你以编程方式构建能 **自主读文件、跑命令、搜索网页、编辑代码** 的 AI agent。它和 Client SDK 的核心区别是：**Claude 自己执行工具**，你不再手写 `tool_use` 循环。

### 三种 SDK 形态对比

| 形态 | 谁执行工具 | 适用场景 |
|------|----------|---------|
| **Anthropic Client SDK** | 你自己实现 `tool_use` 循环 | 需要完全自定义工具执行逻辑 |
| **Claude Agent SDK**（本文档） | Claude 通过内置工具 + MCP 自动执行 | 让 Claude 像在终端里那样自主工作 |
| **Managed Agents**（REST API） | Anthropic 托管执行 | 不希望运营基础设施 |

### 核心抽象

```
┌────────────────────────────────────────────────────────────┐
│ 你的应用（Python / TypeScript）                              │
│   query(prompt, options) → 异步迭代消息                      │
│      ↓  stdio / JSON-RPC                                    │
│   claude CLI 子进程（SDK 捆绑的 native binary）              │
│      ↓  HTTPS                                                │
│   api.anthropic.com（或 Bedrock / Vertex / Foundry）         │
└────────────────────────────────────────────────────────────┘
```

> 关键事实：**每次 `query()` 调用 = 一个独立的 `claude` CLI 子进程**。这是为什么 Hosting 设计强烈受"子进程生命周期"影响。

### 与 Claude Code CLI 的关系

| 场景 | 推荐 |
|------|------|
| 交互式开发 | CLI |
| CI/CD 管道 | SDK |
| 自定义应用 | SDK |
| 一次性任务 | CLI |
| 生产自动化 | SDK |

很多团队两者并用：CLI 日常开发，SDK 生产部署。

---

## 2. 安装与环境

### 2.1 安装 SDK

**TypeScript：**
```bash
npm install @anthropic-ai/claude-agent-sdk
# Node.js 18+；捆绑平台对应的 native Claude Code 二进制，无需单独安装
```

**Python：**
```bash
# 需要 Python 3.10+
uv add claude-agent-sdk          # 推荐 uv
# 或
python3 -m venv .venv && source .venv/bin/activate
pip install claude-agent-sdk
```

### 2.2 配置 API Key

`.env`：
```bash
ANTHROPIC_API_KEY=sk-ant-xxx
```

### 2.3 多平台身份验证

| 平台 | 环境变量 | 凭据来源 |
|------|---------|---------|
| Anthropic API（默认） | `ANTHROPIC_API_KEY` | Console |
| Amazon Bedrock | `CLAUDE_CODE_USE_BEDROCK=1` | AWS 凭据 |
| Claude Platform on AWS | `CLAUDE_CODE_USE_ANTHROPIC_AWS=1` + `ANTHROPIC_AWS_WORKSPACE_ID` | AWS 凭据 |
| Google Vertex AI | `CLAUDE_CODE_USE_VERTEX=1` | GCP 凭据 |
| Microsoft Azure AI Foundry | `CLAUDE_CODE_USE_FOUNDRY=1` | Azure 凭据 |

> ⚠️ 除非事先获得批准，Anthropic 不允许第三方开发者为其产品（包括基于 Agent SDK 构建的 agent）提供 claude.ai 登录或速率限制。**请使用上表的 API key 方式**。

---

## 3. 快速开始：第一个 Agent

### 3.1 准备 buggy 文件 `utils.py`

```python
def calculate_average(numbers):
    total = 0
    for num in numbers:
        total += num
    return total / len(numbers)  # 空列表会崩溃


def get_user_name(user):
    return user["name"].upper()  # None 会崩溃
```

### 3.2 让 Agent 自动修 bug

**Python（`agent.py`）：**
```python
import asyncio
from claude_agent_sdk import query, ClaudeAgentOptions, AssistantMessage, ResultMessage


async def main():
    async for message in query(
        prompt="Review utils.py for bugs that would cause crashes. Fix any issues you find.",
        options=ClaudeAgentOptions(
            allowed_tools=["Read", "Edit", "Glob"],
            permission_mode="acceptEdits",
        ),
    ):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if hasattr(block, "text"):
                    print(block.text)
                elif hasattr(block, "name"):
                    print(f"Tool: {block.name}")
        elif isinstance(message, ResultMessage):
            print(f"Done: {message.subtype}")


asyncio.run(main())
```

**TypeScript（`agent.ts`）：**
```typescript
import { query } from "@anthropic-ai/claude-agent-sdk";

for await (const message of query({
  prompt: "Review utils.ts for bugs that would cause crashes. Fix any issues you find.",
  options: {
    allowedTools: ["Read", "Edit", "Glob"],
    permissionMode: "acceptEdits"
  }
})) {
  if (message.type === "assistant" && message.message?.content) {
    for (const block of message.message.content) {
      if ("text" in block) console.log(block.text);
      else if ("name" in block) console.log(`Tool: ${block.name}`);
    }
  } else if (message.type === "result") {
    console.log(`Done: ${message.subtype}`);
  }
}
```

### 3.3 运行

```bash
# TypeScript
npx tsx agent.ts

# Python
uv run agent.py        # 或 python agent.py
```

Agent 会自主：
1. **Read** `utils.py` 理解代码
2. **分析** 识别会崩溃的边界条件
3. **Edit** 添加空列表和 null 防御

### 3.4 `query` 三要素

| 部分 | 作用 |
|------|------|
| `query()` | 创建 agent 循环的入口；返回异步迭代器 |
| `prompt` | 你想让 Claude 做什么；Claude 自选工具 |
| `options` | agent 配置：`allowedTools`、`permissionMode`、`systemPrompt`、`mcpServers` 等 |

---

## 4. `query`、消息流与 Agent Loop 内部机制

### 4.1 三种消息类型

`query()` 在循环中持续产出三类消息：

| 类型 | Python 类 | TypeScript `type` | 用途 |
|------|----------|------------------|------|
| `SystemMessage` | `SystemMessage` | `"system"` | 初始化、API 重试、镜像错误 |
| `AssistantMessage` | `AssistantMessage` | `"assistant"` | Claude 的推理 + 工具调用 |
| `ResultMessage` | `ResultMessage` | `"result"` | 最终结果（成功 / 错误） |

### 4.2 处理消息

```python
from claude_agent_sdk import (
    query, ClaudeAgentOptions,
    SystemMessage, AssistantMessage, ResultMessage
)


async def stream(prompt: str):
    async for msg in query(prompt=prompt):
        if isinstance(msg, SystemMessage):
            if msg.subtype == "init":
                print("Session:", msg.data.get("session_id"))
                print("MCP servers:", msg.data.get("mcp_servers"))
            elif msg.subtype == "api_retry":
                print(f"Retrying attempt {msg.data['attempt']}")

        elif isinstance(msg, AssistantMessage):
            for block in msg.content:
                if hasattr(block, "text"):
                    print("REASONING:", block.text)
                elif hasattr(block, "name"):
                    print("TOOL CALL:", block.name, getattr(block, "input", {}))

        elif isinstance(msg, ResultMessage):
            if msg.subtype == "success":
                print("RESULT:", msg.result)
            elif msg.subtype == "error_during_execution":
                print("FAILED")
            print("Cost:", msg.total_cost_usd)
```

### 4.3 流式 vs 单次

| 模式 | 适用 |
|------|------|
| **Streaming（默认）** | 实时显示进度；交互式 UI |
| **Single-turn** | 收集全部消息一次性返回；后台任务、Cron、CI |

> 离线查阅：streaming-vs-single-mode、streaming-output 两篇官方文档要点已内联于 §11.2，无需联网。

### 4.4 Agent Loop 如何运转

`query()` 启动后，SDK 跑的就是 Claude Code 的 **agentic loop**。每个 session 遵循同一循环：

```
1. 接收 prompt   → 产出 SystemMessage(subtype="init")，含 session 元数据
2. 评估并响应    → Claude 决定：纯文本回复 / 请求工具调用 / 两者皆有
                  → 产出 AssistantMessage（文本块 + 工具调用块）
3. 执行工具      → SDK 跑每个被请求的工具，收集结果回喂给 Claude
                  → 可用 hooks 在工具运行前拦截/改写/阻断
4. 循环 2-3      → 每完整一轮 = 一个 turn；直到 Claude 产出无工具调用的回复
5. 返回结果      → 最后一个 AssistantMessage（纯文本）+ ResultMessage（含 cost/usage/session_id）
```

**一个 turn = 一次往返**：Claude 产出含工具调用的输出 → SDK 执行工具 → 结果自动回喂。这一过程**不把控制权交回你的代码**。turn 持续到 Claude 产出不含工具调用的回复为止，循环结束，最终结果交付。

例：`"修复 auth.ts 里失败的测试"` 可能经历 4 个 turn：
1. Turn 1：调 `Bash` 跑 `npm test`（3 个失败）→ `UserMessage` 回喂输出
2. Turn 2：`Read` auth.ts 和 auth.test.ts
3. Turn 3：`Edit` 修 auth.ts，再 `Bash` 重跑测试（全过）
4. 最终 turn：纯文本 "已修复，三个测试通过" → `AssistantMessage` + `ResultMessage`

#### 轮次与预算（Turns & Budget）

| 选项 | 控制什么 | 默认 |
|------|---------|------|
| `max_turns` / `maxTurns` | 最大工具调用往返数（**仅计 tool-use 轮**） | 无限制 |
| `max_budget_usd` / `maxBudgetUsd` | 达到此 USD 花费即停（客户端估算，与 `total_cost_usd` 同口径） | 无限制 |

触达任一上限时，SDK 返回 `ResultMessage`，subtype 为 `error_max_turns` 或 `error_max_budget_usd`。

> **生产建议**：开放式 prompt（"改进这个代码库"）可能跑很久。**给生产 agent 设预算上限是良好默认**。任务被预算/轮次截断后，可用 `resume` 续跑（见 §10）。

#### Effort 级别（推理深度）

`effort` 控制每轮 Claude 投入多少推理。越低 → 每轮 token 越少、越便宜越快。**并非所有模型都支持**。

| 级别 | 行为 | 适用 |
|------|------|------|
| `low` | 最少推理，快速响应 | 查文件、列目录 |
| `medium` | 平衡 | 常规编辑、标准任务 |
| `high` | 深入分析 | 重构、调试 |
| `xhigh` | 扩展推理深度 | 编码与 agentic 任务（Opus 4.8 / 4.7 推荐） |
| `max` | 最大推理深度 | 需深度分析的多步问题 |

不设 `effort` 则两个 SDK 都留空，交给模型默认。`effort` 可在顶层 `query()` 设全局，也可在 `AgentDefinition.effort` 为单个 subagent 覆盖。**`effort` 与 extended thinking 是两个独立特性**（可 `effort:"low"` 同时开 thinking，或 `effort:"max"` 不开 thinking）。

#### 并行工具执行

单个 turn 里 Claude 请求多个工具调用时，SDK 按工具类型决定并发或串行：
- **只读工具**（`Read`/`Glob`/`Grep`/标记 `readOnlyHint` 的 MCP 工具）→ 可并发
- **修改状态的工具**（`Edit`/`Write`/`Bash`）→ 串行，避免冲突
- **自定义工具**默认串行；设 `readOnlyHint: true` 才能并发

#### 结果处理（Result subtype）

`ResultMessage.subtype` 是判断任务终态的主依据。**`result` 字段仅 `success` 变体才有**，读之前务必判 subtype。

| Result subtype | 发生了什么 | `result` 可用？ |
|---------------|----------|----------------|
| `success` | 任务正常完成 | 是 |
| `error_max_turns` | 触达 `maxTurns` 上限 | 否 |
| `error_max_budget_usd` | 触达 `maxBudgetUsd` 上限 | 否 |
| `error_during_execution` | 错误打断循环（API 失败、请求取消） | 否 |
| `error_max_structured_output_retries` | 结构化输出校验失败超重试上限 | 否 |

所有 subtype 都带 `total_cost_usd`、`usage`、`num_turns`、`session_id`，便于即使出错也追踪成本与 resume。Python 中 `total_cost_usd`/`usage` 为 Optional，格式化前先判 None。

另有 `stop_reason`（`str | None`）说明最后一轮为何停止：`end_turn`（正常结束）、`max_tokens`（触达输出上限）、`refusal`（模型拒绝）。检测拒绝：`stop_reason == "refusal"`。

```python
from claude_agent_sdk import query, ClaudeAgentOptions, ResultMessage
import asyncio

async def run():
    session_id = None
    async for message in query(
        prompt="Find and fix the bug causing test failures in the auth module",
        options=ClaudeAgentOptions(
            allowed_tools=["Read", "Edit", "Bash", "Glob", "Grep"],
            setting_sources=["project"],   # 加载 CLAUDE.md / skills / hooks
            max_turns=30,                  # 防失控
            effort="high",                 # 复杂调试用深度推理
        ),
    ):
        if isinstance(message, ResultMessage):
            session_id = message.session_id
            if message.subtype == "success":
                print(f"Done: {message.result}")
            elif message.subtype == "error_max_turns":
                # 轮次用尽，可 resume 续跑
                print(f"触达轮次上限，resume {session_id} 继续。")
            elif message.subtype == "error_max_budget_usd":
                print("触达预算上限。")
            else:
                print(f"停止：{message.subtype}")
            if message.total_cost_usd is not None:
                print(f"Cost: ${message.total_cost_usd:.4f}")

asyncio.run(run())
```

#### Context Window（上下文窗口）

Context window 是 session 内 Claude 可用信息的总量，**turn 间不重置**，持续累积：系统提示、工具定义、对话历史、工具输入、工具输出。跨 turn 不变的部分（系统提示、工具定义、CLAUDE.md）会自动 **prompt cache**，降低重复前缀的成本与延迟。

| 来源 | 何时加载 | 影响 |
|------|---------|------|
| 系统提示 | 每次请求 | 固定小成本，始终在 |
| CLAUDE.md | session 启动（经 `settingSources`） | 每次请求全量（但被 cache，仅首请求付全价） |
| 工具定义 | 每次请求；MCP schema 默认延迟 | 内置 schema 每次加载；Tool search 延迟 MCP schema |
| 对话历史 | 随 turn 累积 | 每轮增长：prompt、响应、工具输入输出 |
| Skill 描述 | session 启动 | 仅短摘要；调用时才加载全文 |

**大工具输出吃 context 凶猛**：读大文件或跑输出冗长的命令，单轮可能烧数千 token。长 session + 多次工具调用会显著堆高 context。

#### 自动压缩（Automatic Compaction）

Context window 接近上限时，SDK 自动 **compact**：把较老的历史摘要掉腾空间，保留最近交互与关键决策。此时产出 `subtype == "compact_boundary"` 的系统消息（Python 是 `SystemMessage`，TS 是独立 `SDKCompactBoundaryMessage`）。

> **关键陷阱**：compact 会用摘要替换老消息，**早期对话里的具体指令可能丢失**。持久规则应放 CLAUDE.md（每次请求重新注入），**不要**只写在首条 prompt 里。

三种定制 compact 行为的方式：
1. **CLAUDE.md 里写摘要指令**：compactor 会读 CLAUDE.md，加一节告诉它摘要时保留什么（标题随意，按意图匹配）：
   ```markdown
   # Summary instructions
   When summarizing this conversation, always preserve:
   - 当前任务目标与验收标准
   - 已读或已改的文件路径
   - 测试结果与错误信息
   - 已做决策及其理由
   ```
2. **`PreCompact` hook**：compact 前跑自定义逻辑（如归档完整 transcript），hook 带 `trigger`（`manual`/`auto`）字段。
3. **手动 compact**：把 `/compact` 作为 prompt 字符串发送，按需触发。

#### 让 context 保持高效

- **用 subagent 做子任务**：每个 subagent 开全新对话（无父历史），只把最终摘要返回父 agent。父 context 只增长那份摘要，不是子任务全量 transcript。
- **精挑工具**：每个工具定义都占 context；用 `AgentDefinition.tools` 给 subagent 配最小工具集。
- **警惕 MCP 成本**：Tool search 默认延迟 MCP schema；关闭时、用 Vertex AI、或非一方 `ANTHROPIC_BASE_URL` 时，每个 MCP server 的全部 schema 每次请求都加载——几个大 server 可能在 agent 干活前就吃光 context。
- **常规任务用低 effort**：只需读文件/列目录的 agent 设 `effort:"low"`，省 token 省钱。

---

## 5. 工具与权限控制

### 5.1 内置工具

| 工具 | 做什么 |
|------|--------|
| **Read** | 读工作目录中的任意文件 |
| **Write** | 创建新文件 |
| **Edit** | 精确编辑已有文件 |
| **Bash** | 跑终端命令、脚本、git 操作 |
| **Monitor** | 监听后台脚本，逐行作为事件喂给 agent |
| **Glob** | 按模式找文件（`**/*.ts`、`src/**/*.py`） |
| **Grep** | 用 regex 搜文件内容 |
| **WebSearch** | 联网搜最新信息 |
| **WebFetch** | 抓取并解析网页 |
| **AskUserQuestion** | 向用户提多选澄清问题 |
| **Agent** | 调用 subagent |

### 5.2 权限模式（`permission_mode`）

| 模式 | 行为 | 用例 |
|------|------|------|
| `acceptEdits` | 自动批准文件编辑 + 常见 fs 命令；其它仍询问 | 受信任的开发流 |
| `dontAsk` | 不在 `allowedTools` 中的全部拒绝 | 锁死的 headless agent |
| `auto`（仅 TS） | 模型分类器自动批准/拒绝每个调用 | 自主 agent + 安全护栏 |
| `bypassPermissions` | 无视一切提示直接运行（除非显式 `ask` 规则） | 沙箱 CI / 完全信任环境 |
| `default` | 需要 `canUseTool` 回调处理批准 | 自定义审批流 |

### 5.3 工具配置：可用性 vs 权限

| 选项 | 层 | 效果 |
|------|-----|------|
| `tools: ["Read", "Grep"]` | 可用性 | 只列出这些内置；未列出的从 context 移除；不影响 MCP |
| `tools: []` | 可用性 | 移除全部内置；Claude 只能用你的 MCP 工具 |
| `allowedTools` | 权限 | 列出的工具无需权限提示直接运行 |
| `disallowedTools`（裸名如 `"Bash"`） | 两者 | 从 context 移除 |
| `disallowedTools`（带范围如 `"Bash(rm *)"`） | 仅权限 | 工具仍可见，但匹配调用被拒 |

### 5.4 工具组合示例

| 工具集 | 能力 |
|--------|------|
| `Read, Glob, Grep` | 只读分析 |
| `Read, Edit, Glob` | 分析并改代码 |
| `Read, Edit, Bash, Glob, Grep` | 全自动 |

### 5.5 权限评估顺序（核心）

Claude 请求工具时，SDK 按以下顺序评估（**记住这个顺序，是所有权限问题的关键**）：

```
① 跑 hooks        → hook 可直接 deny，或放行（hook 返回 allow 不跳过下面的 deny/ask 规则）
② 查 deny 规则    → disallowed_tools + settings.json 的 deny 规则
                    匹配即阻断（即使在 bypassPermissions 模式！）
                    裸名 deny（如 "Bash"）在评估前就把工具移出 context，
                    所以本步只查带范围的（如 "Bash(rm *)"）
③ 查 ask 规则     → settings.json 的 ask 规则
                    匹配则落到 canUseTool 回调确认（即使在 bypassPermissions！）
                    dontAsk 模式下，匹配 ask 规则改为直接 deny
④ 套用权限模式    → bypassPermissions：批准到达此步的一切
                    acceptEdits：批准文件操作
                    plan：文件编辑/shell 写一律走 canUseTool（写操作无法自动批准）
                    其它模式：落空
⑤ 查 allow 规则   → allowed_tools + settings.json 的 allow 规则
                    匹配即批准
⑥ canUseTool 回调 → 以上都未解决则调用你的回调决策
                    dontAsk 模式下跳过此步，直接 deny
```

> **三个反直觉点**：
> 1. **`allowed_tools` 不能约束 `bypassPermissions`**。`allowed_tools=["Read"]` 配 `bypassPermissions` 仍会批准**所有**工具（含 Bash/Write/Edit）。要 `bypassPermissions` 又想封某些工具，用 `disallowed_tools`。
> 2. **deny 规则和 ask 规则在 bypassPermissions 之前评估**，所以它们能覆盖 bypass。
> 3. **Subagent 继承**：父用 `bypassPermissions`/`acceptEdits`/`auto` 时，所有 subagent 继承该模式且**无法逐 subagent 覆盖**。subagent 可能有比主 agent 更宽松的行为，继承 bypass 等于给它完全自主的系统访问。

### 5.6 `canUseTool` 回调（运行时审批）

未匹配任何规则时，SDK 调用 `canUseTool` 让你决策。签名：

```python
CanUseTool = Callable[
    [str, dict[str, Any], ToolPermissionContext],  # (tool_name, input_data, context)
    Awaitable[PermissionResult]                     # 返回 Allow 或 Deny
]
```

回调可做三件事：**批准**、**拒绝**、**改写输入再批准**（如把写路径重定向到沙箱）。

```python
from claude_agent_sdk import (
    ClaudeSDKClient, ClaudeAgentOptions,
    PermissionResultAllow, PermissionResultDeny, ToolPermissionContext,
)
from claude_agent_sdk.types import ToolPermissionContext

async def custom_permission_handler(
    tool_name: str, input_data: dict, context: ToolPermissionContext
) -> PermissionResultAllow | PermissionResultDeny:
    # 1) 拒绝写系统目录
    if tool_name == "Write" and input_data.get("file_path", "").startswith("/system/"):
        return PermissionResultDeny(
            message="系统目录写入被拒", interrupt=True
        )
    # 2) 把 config 文件操作重定向到沙箱
    if tool_name in ("Write", "Edit") and "config" in input_data.get("file_path", ""):
        safe_path = f"./sandbox/{input_data['file_path']}"
        return PermissionResultAllow(updated_input={**input_data, "file_path": safe_path})
    # 3) 其它放行
    return PermissionResultAllow(updated_input=input_data)

options = ClaudeAgentOptions(
    can_use_tool=custom_permission_handler,
    allowed_tools=["Read", "Write", "Edit"],
)
```

| 返回类型 | 关键字段 |
|---------|---------|
| `PermissionResultAllow` | `updated_input`（改写后的输入）、`updated_permissions`（可持久化规则到 settings.local.json） |
| `PermissionResultDeny` | `message`（拒因，发给 Claude）、`interrupt`（是否中断当前执行） |

`ToolPermissionContext` 还带 `title`（完整审批句，如 "Claude wants to read foo.txt"）、`display_name`（短按钮标签）、`suggestions`（CLI 建议的权限更新）等，便于构建审批 UI。

### 5.7 沙箱（Sandbox）

`sandbox` 选项可编程式启用命令沙箱并配置网络限制。沙箱让 Bash 命令在隔离环境跑，agent 仍可自主工作但无法越界。

```python
from claude_agent_sdk import query, ClaudeAgentOptions, SandboxSettings

sandbox_settings: SandboxSettings = {
    "enabled": True,
    "autoAllowBashIfSandboxed": True,          # 沙箱开启时自动批准 bash
    "network": {"allowLocalBinding": True},     # 允许绑定本地端口（如 dev server）
}

async for message in query(
    prompt="Build and test my project",
    options=ClaudeAgentOptions(sandbox=sandbox_settings),
):
    print(message)
```

`SandboxNetworkConfig` 关键字段：

| 字段 | 作用 |
|------|------|
| `allowedDomains` / `deniedDomains` | 域名白/黑名单（denied 优先） |
| `allowLocalBinding` | 允许绑定本地端口 |
| `allowUnixSockets` / `allowAllUnixSockets` | 允许访问指定 Unix socket（⚠️ `/var/run/docker.sock` 等于给主机 root，慎用） |
| `httpProxyPort` / `socksProxyPort` | 沙箱代理端口 |

> **安全提醒**：内置沙箱代理按请求 hostname 强制白名单，但**不终止/检查 TLS**，domain fronting 可能绕过。需要更强隔离时配 TLS-terminating proxy。生产部署见 §16。

`allowUnsandboxedCommands: True` 时，模型可在工具输入设 `dangerouslyDisableSandbox: True` 请求逃逸沙箱，此时回退到权限系统（你的 `can_use_tool` 被调用）。若同时 `bypassPermissions`，模型可**静默逃逸沙箱**——绝不这么组合。

### 5.8 settingSources（哪些文件配置生效）

`setting_sources`（TS：`settingSources`）控制 SDK 从文件系统加载哪些配置。省略时 = `["user", "project", "local"]`（同 CLI）。传 `[]` 完全禁用文件配置（多租户必做，见 §16）。

| 源 | 加载什么 | 位置 |
|----|---------|------|
| `project` | 项目 CLAUDE.md、`.claude/rules/*.md`、项目 skills、hooks、`settings.json` | `<cwd>/.claude/` 及父目录 |
| `user` | 用户 CLAUDE.md、用户 skills、用户 settings | `~/.claude/` |
| `local` | CLAUDE.local.md、`settings.local.json`（gitignored） | `<cwd>/.claude/` |

**合并优先级**（高→低）：local > project > user；编程选项（`agents`/`allowed_tools` 等）覆盖三者；managed policy 覆盖一切。

**`settingSources` 管不到的（始终加载）**：managed policy、`~/.claude.json` 全局配置、`~/.claude/projects/*/memory/` auto-memory。多租户要彻底隔离须 `settingSources: []` + `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` + 独立 `CLAUDE_CONFIG_DIR`。

---

## 6. 自定义工具（SDK MCP Server）

SDK 提供进程内 MCP server 机制，让你在 Python/TS 函数里直接定义工具，**无需起独立进程**。

### 6.1 快速参考

| 你想做 | 怎么做 |
|--------|--------|
| 定义工具 | `@tool`（Python）或 `tool()`（TS）四要素：name + description + schema + handler |
| 注册工具 | `create_sdk_mcp_server()` 包装 → 传给 `mcpServers` |
| 预先批准工具 | 加到 `allowedTools` |
| 从 context 移除内置 | `tools` 数组只列想保留的 |
| 让工具并行执行 | 设置 `readOnlyHint: true` |
| 不终止循环地报错 | handler 返回 `isError: true` |
| 返回图片或文件 | `content` 数组里用 `image` 或 `resource` 块 |
| 返回结构化 JSON | `result.structuredContent` |
| 工具很多 | 用 [Tool search](https://code.claude.com/docs/en/agent-sdk/tool-search) 按需加载 |

### 6.2 定义工具

**Python：**
```python
from typing import Any
import httpx
from claude_agent_sdk import tool, create_sdk_mcp_server


@tool(
    "get_temperature",
    "Get the current temperature at a location",
    {"latitude": float, "longitude": float},
)
async def get_temperature(args: dict[str, Any]) -> dict[str, Any]:
    async with httpx.AsyncClient() as client:
        r = await client.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": args["latitude"],
                "longitude": args["longitude"],
                "current": "temperature_2m",
                "temperature_unit": "fahrenheit",
            },
        )
        data = r.json()

    return {
        "content": [{
            "type": "text",
            "text": f"Temperature: {data['current']['temperature_2m']}°F",
        }]
    }


weather_server = create_sdk_mcp_server(
    name="weather",
    version="1.0.0",
    tools=[get_temperature],
)
```

**TypeScript（Zod schema）：**
```typescript
import { tool, createSdkMcpServer } from "@anthropic-ai/claude-agent-sdk";
import { z } from "zod";

const getTemperature = tool(
  "get_temperature",
  "Get the current temperature at a location",
  {
    latitude: z.number().describe("Latitude coordinate"),
    longitude: z.number().describe("Longitude coordinate")
  },
  async (args) => {
    const r = await fetch(
      `https://api.open-meteo.com/v1/forecast?latitude=${args.latitude}&longitude=${args.longitude}&current=temperature_2m&temperature_unit=fahrenheit`
    );
    const data: any = await r.json();
    return {
      content: [{ type: "text", text: `Temperature: ${data.current.temperature_2m}°F` }]
    };
  }
);

const weatherServer = createSdkMcpServer({
  name: "weather",
  version: "1.0.0",
  tools: [getTemperature]
});
```

### 6.3 调用自定义工具

工具命名格式：`mcp__{server_name}__{tool_name}`。例：`weather` server 里的 `get_temperature` → `mcp__weather__get_temperature`。

```python
options = ClaudeAgentOptions(
    mcp_servers={"weather": weather_server},
    allowed_tools=["mcp__weather__get_temperature"],
)

async for message in query(prompt="What's the temperature in San Francisco?", options=options):
    if isinstance(message, ResultMessage) and message.subtype == "success":
        print(message.result)
```

通配符 `mcp__weather__*` 可以一次性批准整个 server 的全部工具。

### 6.4 工具注解（Annotations）

| 字段 | 默认 | 含义 |
|------|------|------|
| `readOnlyHint` | `false` | 无副作用；可与其他只读工具并行调用 |
| `destructiveHint` | `true` | 可能执行破坏性操作（仅提示） |
| `idempotentHint` | `false` | 同参数重复调用无额外影响（仅提示） |
| `openWorldHint` | `true` | 触达进程外系统（仅提示） |

> 注解是元数据不是强制约束。`readOnlyHint: true` 的工具仍可能写文件 —— **注解要与实际 handler 行为一致**。

```python
from claude_agent_sdk import tool, ToolAnnotations

@tool("get_temperature", "Get temperature", {"lat": float, "lon": float},
      annotations=ToolAnnotations(readOnlyHint=True))
async def get_temperature(args): ...
```

### 6.5 错误处理

| 发生了什么 | 结果 |
|----------|------|
| handler 抛出未捕获异常 | 循环停止；Claude 看不到错误；`query` 整体失败 |
| handler catch 后返回 `is_error: true` | 循环继续；Claude 把错误当数据处理（重试、换工具、解释） |

```python
@tool("fetch_data", "Fetch data from an API", {"endpoint": str})
async def fetch_data(args: dict[str, Any]) -> dict[str, Any]:
    try:
        async with httpx.AsyncClient() as client:
            r = await client.get(args["endpoint"])
            if r.status_code != 200:
                return {
                    "content": [{"type": "text", "text": f"API error: {r.status_code}"}],
                    "is_error": True,
                }
            return {"content": [{"type": "text", "text": json.dumps(r.json(), indent=2)}]}
    except Exception as e:
        return {
            "content": [{"type": "text", "text": f"Failed: {e}"}],
            "is_error": True,
        }
```

### 6.6 返回图片与资源

**图片块（内联 base64）：**
```typescript
return {
  content: [{
    type: "image",
    data: buffer.toString("base64"),
    mimeType: "image/png"
  }]
};
```

**资源块（URI 标识）：**
```typescript
return {
  content: [{
    type: "resource",
    resource: {
      uri: "file:///tmp/report.md",   // Claude 用来引用的标签
      mimeType: "text/markdown",
      text: "# Report\n..."           // 实际内容
    }
  }]
};
```

### 6.7 返回结构化数据

```typescript
return {
  content: [{ type: "image", data: pngBuffer.toString("base64"), mimeType: "image/png" }],
  structuredContent: {
    series: "temperature_2m",
    unit: "fahrenheit",
    points: [62.1, 63.4, 65.0, 64.2]
  }
};
```

> 注意：Python `@tool` 只转发 `content` 和 `is_error`。要从 Python 返回 `structuredContent`，需改用独立的 MCP server。

---

## 7. 连接外部 MCP Server

详见 [MCP 开发指南](../mcp/development-guide.md)。本节只列 SDK 的差异点。

### 7.1 配置方式

**代码里：**
```python
options = ClaudeAgentOptions(
    mcp_servers={
        "github": {
            "command": "npx",
            "args": ["-y", "@modelcontextprotocol/server-github"],
            "env": {"GITHUB_TOKEN": os.environ["GITHUB_TOKEN"]},
        }
    },
    allowed_tools=["mcp__github__list_issues"],
)
```

**项目根 `.mcp.json`：**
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

> SDK 默认从 `.claude/` 工作目录和 `~/.claude/` 加载设置。要限制源，用 `setting_sources`（Python `settingSources`）选项。

### 7.2 三种 transport

| Transport | 何时用 | 配置字段 |
|-----------|-------|---------|
| **stdio** | 本地进程；服务器文档给 `npx ...` 命令 | `command` + `args` + 可选 `env` |
| **HTTP / streamable-http** | 云托管服务器；服务器文档给 URL | `type: "http"` + `url` + 可选 `headers` |
| **SSE** | （deprecated）尽量用 HTTP 替代 | `type: "sse"` + `url` + `headers` |
| **SDK MCP** | 进程内自定义工具 | 直接传 `create_sdk_mcp_server()` 返回的对象 |

> `.mcp.json` 中 `streamable-http` 是 `http` 的别名。编程接口只接受 `"http"`。

### 7.3 工具命名与授权

```
mcp__<server-name>__<tool-name>
```

- 必须在 `allowedTools` 中显式列出 MCP 工具
- `permissionMode: "acceptEdits"` **不会**自动批准 MCP 工具（只覆盖文件编辑 + 常见 fs 命令）
- `permissionMode: "bypassPermissions"` 会全部放行，但太宽 —— 推荐用通配符 `mcp__github__*`

### 7.4 错误处理

```python
async for message in query(prompt="...", options=options):
    if isinstance(message, SystemMessage) and message.subtype == "init":
        failed = [s for s in message.data.get("mcp_servers", [])
                  if s.get("status") != "connected"]
        if failed:
            print(f"⚠️ Failed to connect: {failed}")
    if isinstance(message, ResultMessage) and message.subtype == "error_during_execution":
        print("Execution failed")
```

### 7.5 Tool Search

工具很多时，MCP tool definitions 会吃光 context。**Tool Search 默认开启**，只把工具名 + server 指令放进去，Claude 按需查找并加载。详见 [Tool search](https://code.claude.com/docs/en/agent-sdk/tool-search)。

---

## 8. Hooks：拦截与控制行为

Hooks 是回调函数，在 agent 生命周期关键点运行。可用于验证、日志、阻断、改写行为。

### 8.1 可用事件

`PreToolUse` / `PostToolUse` / `Stop` / `SessionStart` / `SessionEnd` / `UserPromptSubmit` 等。

### 8.2 审计所有文件修改

```python
from datetime import datetime
from claude_agent_sdk import query, ClaudeAgentOptions, HookMatcher


async def log_file_change(input_data, tool_use_id, context):
    path = input_data.get("tool_input", {}).get("file_path", "unknown")
    with open("./audit.log", "a") as f:
        f.write(f"{datetime.now()}: modified {path}\n")
    return {}


async def main():
    async for message in query(
        prompt="Refactor utils.py to improve readability",
        options=ClaudeAgentOptions(
            permission_mode="acceptEdits",
            hooks={
                "PostToolUse": [
                    HookMatcher(matcher="Edit|Write", hooks=[log_file_change])
                ]
            },
        ),
    ):
        if hasattr(message, "result"):
            print(message.result)


asyncio.run(main())
```

`matcher` 支持正则，可匹配工具名。详见 [Hooks reference](https://code.claude.com/docs/en/agent-sdk/hooks)。

---

## 9. Sub-Agent：隔离与并行

Sub-agent 在 **独立上下文** 里运行专业任务，把大量输出隔离，主对话只收到摘要。

### 9.1 定义 Sub-Agent

```python
from claude_agent_sdk import query, ClaudeAgentOptions, AgentDefinition


async def main():
    async for message in query(
        prompt="Use the code-reviewer agent to review this codebase",
        options=ClaudeAgentOptions(
            allowed_tools=["Read", "Glob", "Grep", "Agent"],   # 别忘了 Agent
            agents={
                "code-reviewer": AgentDefinition(
                    description="Expert code reviewer for quality and security reviews.",
                    prompt="Analyze code quality and suggest improvements.",
                    tools=["Read", "Glob", "Grep"],
                )
            },
        ),
    ):
        if hasattr(message, "result"):
            print(message.result)
```

> 在 `allowedTools` 中加入 `"Agent"` 以让主 agent 自动批准对 subagent 的调用。

### 9.2 追踪来源

Sub-agent 内部产出的消息带 `parent_tool_use_id`，可用来识别消息属于哪次 subagent 执行。

详见 [Subagents in the SDK](https://code.claude.com/docs/en/agent-sdk/subagents)。

---

## 10. Session：多轮、恢复与会话客户端

Session 让 Claude **跨多次调用保留上下文**（读过的文件、分析、对话历史）。可以恢复或分叉。

> Session 持久化的是**对话**，不是文件系统。要快照/回滚 agent 对文件的改动，用 [file checkpointing](https://code.claude.com/docs/en/agent-sdk/file-checkpointing)（`enable_file_checkpointing=True` + `ClaudeSDKClient.rewind_files()`）。

### 10.0 选对接口：query() vs ClaudeSDKClient（Python）

Python SDK 提供两种入口，按场景选：

| 特性 | `query()` | `ClaudeSDKClient` |
|------|----------|-------------------|
| Session | 默认每次新建 | 复用同一 session |
| 对话 | 单次交换 | 同上下文多次交换 |
| 连接 | 自动管理 | 手动控制 |
| Streaming Input | ✅ | ✅ |
| **Interrupt（中断）** | ❌ | ✅ |
| Hooks / 自定义工具 | ✅ | ✅ |
| 续聊 | 手动 `continue_conversation` / `resume` | ✅ 自动 |
| 适用 | 一次性任务 | 持续对话、REPL、交互应用 |

**何时用 `ClaudeSDKClient`**：需要 Claude 记住上下文、追问、交互式聊天界面、响应驱动逻辑（下一步取决于 Claude 的响应）、显式管理会话生命周期。

`ClaudeSDKClient` 关键方法：

| 方法 | 作用 |
|------|------|
| `connect(prompt=None)` | 连接 Claude，可选首条 prompt |
| `query(prompt, session_id="default")` | 流式发新请求 |
| `receive_response()` | 异步迭代消息，直到含 `ResultMessage` |
| `receive_messages()` | 异步迭代所有消息 |
| `interrupt()` | 中断当前任务（仅流式） |
| `set_permission_mode(mode)` | 动态改权限模式 |
| `set_model(model)` | 动态改模型（`None` 重置默认） |
| `rewind_files(user_message_id)` | 回滚文件到某消息时的状态（需 `enable_file_checkpointing=True`） |
| `get_mcp_status()` | 查所有 MCP server 状态 |
| `disconnect()` | 断开 |

```python
import asyncio
from claude_agent_sdk import (
    ClaudeSDKClient, ClaudeAgentOptions,
    AssistantMessage, ResultMessage, TextBlock,
)

async def main():
    options = ClaudeAgentOptions(allowed_tools=["Read", "Edit", "Glob", "Grep"])
    async with ClaudeSDKClient(options=options) as client:
        # 第一次：client 内部捕获 session ID
        await client.query("Analyze the auth module")
        async for msg in client.receive_response():
            if isinstance(msg, AssistantMessage):
                for b in msg.content:
                    if isinstance(b, TextBlock):
                        print(b.text)

        # 第二次：自动续同一 session，无需 resume
        await client.query("Now refactor it to use JWT")
        async for msg in client.receive_response():
            if isinstance(msg, AssistantMessage):
                for b in msg.content:
                    if isinstance(b, TextBlock):
                        print(b.text)

asyncio.run(main())
```

> ⚠️ 迭代消息时**避免 `break` 提前退出**（会引发 asyncio 清理问题），改用标志位跟踪，让迭代自然完成。

**Interrupt（中断）要点**：`interrupt()` 发停止信号但**不清空消息缓冲**。被中断任务已产出的消息（含其 `ResultMessage`，subtype=`error_during_execution`）仍在流里，**必须先 `receive_response()` 排干**，才能读到新 query 的响应。否则紧接着 `interrupt()` 发新 query 只 `receive_response()` 一次，会收到旧中断任务的消息。

**TypeScript 没有 `ClaudeSDKClient` 等价物**：改用每次后续 `query()` 传 `continue: true`，SDK 自动恢复当前目录最近 session，无需 ID 跟踪。

### 10.1 continue / resume / fork 三者区别

| 操作 | 如何找 session | 用途 |
|------|--------------|------|
| **continue** | 当前目录最近一个 session（无需 ID） | 每次跑一个对话；进程重启后接上 |
| **resume** | 指定 session ID（你跟踪 ID） | 多 session（如每用户一个）、回到非最近的某个 |
| **fork** | 基于某 session 复制历史，新建独立 session | 试另一条路，原 session 不变 |

- **continue** 和 **resume** 都是接上已有 session 继续追加。区别仅在如何找到那个 session。
- **fork** 不同：创建一个以原 session 历史副本开头的新 session，**原 session 原封不动**。用于探索不同方向同时保留退路。

### 10.2 捕获 session ID

```python
from claude_agent_sdk import query, ClaudeAgentOptions, SystemMessage, ResultMessage


async def main():
    session_id = None

    # 第一次查询：拿到 session ID
    async for message in query(
        prompt="Read the authentication module",
        options=ClaudeAgentOptions(allowed_tools=["Read", "Glob"]),
    ):
        if isinstance(message, SystemMessage) and message.subtype == "init":
            session_id = message.data["session_id"]

    # 第二次查询：resume，"it" 仍然指 auth module
    async for message in query(
        prompt="Now find all places that call it",
        options=ClaudeAgentOptions(resume=session_id),
    ):
        if isinstance(message, ResultMessage):
            print(message.result)
```

### 10.3 resume 续跑 / fork 分叉

**resume**（接上指定 session）—— 常见动机：追问已完成任务、从 `error_max_turns`/`error_max_budget_usd` 恢复（提高上限再续）、进程重启后恢复对话：

```python
# 早先 session 分析了代码；现在基于该分析动手
async for message in query(
    prompt="Now implement the refactoring you suggested",
    options=ClaudeAgentOptions(
        resume=session_id,
        allowed_tools=["Read", "Edit", "Write", "Glob", "Grep"],
        max_turns=50,  # 提高上限续跑
    ),
):
    if isinstance(message, ResultMessage) and message.subtype == "success":
        print(message.result)
```

**fork**（分叉探索）—— 基于原 session 复制历史开新 session，原 session 不受影响：

```python
forked_id = None
async for message in query(
    prompt="Instead of JWT, outline how OAuth2 would work for the auth module",
    options=ClaudeAgentOptions(resume=session_id, fork_session=True, max_turns=5),
):
    if isinstance(message, ResultMessage):
        forked_id = message.session_id  # fork 的 ID，与原 session_id 不同
        if message.subtype == "success":
            print(message.result)

# 原 session 未受影响；resume 它继续 JWT 路线
async for message in query(
    prompt="Continue with the JWT approach",
    options=ClaudeAgentOptions(resume=session_id),
):
    if isinstance(message, ResultMessage) and message.subtype == "success":
        print(message.result)
```

> fork 分叉的是**对话历史**，不是文件系统。fork 出的 agent 编辑文件是真实改动，对同目录其它 session 可见。

### 10.4 resume 常见坑

若 `resume` 返回全新 session 而非预期历史，最常见原因是 **`cwd` 不匹配**。Session 存于 `~/.claude/projects/<encoded-cwd>/*.jsonl`（或 `$CLAUDE_CONFIG_DIR/projects/...`），其中 `<encoded-cwd>` 是工作目录绝对路径里每个非字母数字字符替换为 `-`（如 `/Users/me/proj` → `-Users-me-proj`）。在不同目录 resume 会找错地方。文件还须在当前机器存在。跨主机 resume 用 `SessionStore` 适配器（见下）。

### 10.5 Session 存储

默认 transcript 在 `~/.claude/projects/`。要跨主机持久化（如 K8s pod 间共享），用 `SessionStore` 适配器（S3 / Redis / Postgres）。

```python
options = ClaudeAgentOptions(
    resume=session_id,
    session_store=my_redis_store,  # 自定义实现
)
```

详见 [Session storage](https://code.claude.com/docs/en/agent-sdk/session-storage)。

---

## 11. 结构化输出与流式响应

### 11.1 结构化输出

`--output-format json` + `--json-schema` 在 CLI 模式可用。在 SDK 里，使用 `structuredContent`（见 §6.7）或 `ResultMessage.result` 自行解析。

### 11.2 流式响应

```typescript
for await (const message of query({ prompt, options })) {
  if (message.type === "stream_event" && message.event.type === "content_block_delta") {
    if (message.event.delta.type === "text_delta") {
      process.stdout.write(message.event.delta.text);
    }
  }
}
```

详见 [Streaming output](https://code.claude.com/docs/en/agent-sdk/streaming-output)。

---

## 12. Headless / CLI 模式

CLI 模式 = `claude -p "<prompt>"`，常用于脚本和 CI/CD。**所有 CLI 选项都能配合 `-p` 使用**。

### 12.1 基础用法

```bash
claude -p "What does the auth module do?"
claude -p "Find and fix the bug in auth.py" --allowedTools "Read,Edit,Bash"
```

### 12.2 Bare 模式（CI 必备）

`--bare` 跳过 hooks/skills/plugins/MCP/auto-memory/CLAUDE.md 的自动发现，确保跨机器结果一致。**未来 `-p` 的默认就是 bare 模式**。

```bash
claude --bare -p "Summarize this file" --allowedTools "Read"
```

Bare 模式下手动指定需要加载的资源：

| 加载项 | 参数 |
|--------|------|
| 系统提示附加 | `--append-system-prompt` 或 `--append-system-prompt-file` |
| 设置 | `--settings <file-or-json>` |
| MCP server | `--mcp-config <file-or-json>` |
| 自定义 agent | `--agents <json>` |
| 插件 | `--plugin-dir <path>`, `--plugin-url <url>` |

> Bare 模式跳过 OAuth 和 keychain。Anthropic 身份验证必须来自 `ANTHROPIC_API_KEY` 或 `--settings` 里的 `apiKeyHelper`。Bedrock / Vertex / Foundry 用其常规凭据。

### 12.3 结构化输出

```bash
claude -p "Extract function names from auth.py" \
  --output-format json \
  --json-schema '{"type":"object","properties":{"functions":{"type":"array","items":{"type":"string"}}},"required":["functions"]}'
```

配合 `jq` 提取：
```bash
claude -p "..." --output-format json | jq -r '.result'
claude -p "..." --output-format json --json-schema '...' | jq '.structured_output'
```

### 12.4 流式响应

```bash
claude -p "Write a poem" --output-format stream-json --verbose --include-partial-messages | \
  jq -rj 'select(.type == "stream_event" and .event.delta.type? == "text_delta") | .event.delta.text'
```

事件类型详见 headless 文档。

### 12.5 后台任务退出

`claude -p` 启动的后台 Bash 任务，会在结果返回后约 **5 秒**被终止。Background subagent 和 workflow 不受此限（默认等待上限 **10 分钟**，可用 `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS` 调整）。

---

## 13. 托管：Docker / K8s / 沙箱

### 13.1 子进程模型

```
应用 → query() → spawn claude CLI 子进程（stdio JSON-RPC）→ 写本地 JSONL → 调 Anthropic API
```

每个 session = 1 个子进程，并发 N 个 session = N 个子进程。

**3 类本地状态（重启/迁移会丢）：**

| 状态 | 默认位置 |
|------|---------|
| Session transcript | `~/.claude/projects/`（或 `CLAUDE_CONFIG_DIR`） |
| CLAUDE.md 记忆文件 | `~/.claude/CLAUDE.md` + 工作目录 |
| 工作目录产物 | session 的 cwd |

### 13.2 四种 session 模式

| 模式 | 容器生命周期 | 适用 |
|------|------------|------|
| **Ephemeral** | 每个任务一个容器 | bug 调查、收据抽取 |
| **Long-running** | 持久容器，多 session | 邮件 agent、Slack bot |
| **Hybrid** | 用 SessionStore 冷启动 hydrate | 跨多小时的研究、工单系统 |
| **Multi-agent** | 同一容器多 subagent | 多 agent 仿真 |

### 13.3 容器配置

**Runtime 依赖：** 仅 Python 3.10+ 或 Node.js 18+（SDK 捆绑对应平台的 native CLI）。

**起步资源：** 1 GiB RAM / 5 GiB disk / 1 CPU per agent。**按目标 session 长度 + 工具负载实测峰值**，不要按 idle baseline。

**网络：** 出站到 `api.anthropic.com`（或 Bedrock/Vertex 区域端点）+ MCP server 端点。**走 egress proxy**，由代理统一注入凭据、强制域名白名单、记录日志。

### 13.4 沙箱选型

| Provider | 类型 | 备注 |
|---------|------|------|
| [Modal Sandbox](https://modal.com/docs/guide/sandbox) | SaaS | 冷启动快 |
| [Cloudflare Sandboxes](https://github.com/cloudflare/sandbox-sdk) | SaaS | 边缘 |
| [Daytona](https://www.daytona.io/) | SaaS | 开发体验好 |
| [E2B](https://e2b.dev/) | SaaS | 轻量 |
| [Fly Machines](https://fly.io/docs/machines/) | IaaS | 全球边缘 |
| [Vercel Sandbox](https://vercel.com/docs/functions/sandbox) | SaaS | Vercel 生态 |
| Docker / gVisor / Firecracker | 自托管 | 完全控制 |

选择维度：谁运营沙箱、冷启动延迟、持久存储、计费模型、网络隔离能力。

### 13.5 持久化与扩缩容

```text
agents per host = (host RAM - overhead) / (per-session RAM ceiling)
```

- **Session transcript** → 配 `SessionStore`（mirror，非替换；本地磁盘仍权威）
- **CLAUDE.md 记忆** → 挂载卷或对象存储同步
- **Horizontal scaling**：长会话用 **consistent hashing on `sessionId`** 把 session 钉到同一容器
- **大型 subagent fanout** → API 速率限制会成为瓶颈，分批

详见 [Hosting the Agent SDK](https://code.claude.com/docs/en/agent-sdk/hosting)。

---

## 14. CI/CD 集成

### 14.1 GitHub Actions

详见 [Claude Code GitHub Actions](https://code.claude.com/docs/en/github-actions) —— 通过 `@anthropic-ai/claude-code-action` 在 PR、Issue、Workflow 中触发 Claude。

典型用法：
- `@claude` mention 评论 → agent 自动修 bug
- 定期审计依赖、生成 release notes
- 自动 code review

### 14.2 GitLab CI/CD

详见 [Claude Code GitLab CI/CD](https://code.claude.com/docs/en/gitlab-ci-cd)。

### 14.3 CI 中的 Bare 模式脚本

```bash
# code review 脚本
gh pr diff "$PR_URL" | claude --bare -p \
  --append-system-prompt "You are a security engineer. Review for vulnerabilities." \
  --allowedTools "Read" \
  --output-format json | jq '.result'
```

```json
// package.json scripts
{
  "scripts": {
    "lint:claude": "git diff main | claude -p \"you are a typo linter. for each typo in this diff, report filename:line on one line and the issue on the next. return nothing else.\""
  }
}
```

### 14.4 结构化输出驱动流水线

```bash
# 让 Claude 输出符合 git commit 规范的 message
claude -p "Look at my staged changes and create an appropriate commit" \
  --allowedTools "Bash(git diff *),Bash(git log *),Bash(git status *),Bash(git commit *)"
```

权限规则语法（如 `Bash(git diff *)`）：尾随 ` *` 是前缀匹配；**前面的空格不可少**（否则 `git diff*` 也会匹配 `git diff-index`）。

---

## 15. 可观测性（OpenTelemetry）

Agent SDK 继承环境里的 OTEL 配置。设一组 env var 即可把 trace/metric/log 全部导出。

```bash
# .env
CLAUDE_CODE_ENABLE_TELEMETRY=1
CLAUDE_CODE_ENHANCED_TELEMETRY_BETA=1
OTEL_TRACES_EXPORTER=otlp
OTEL_METRICS_EXPORTER=otlp
OTEL_LOGS_EXPORTER=otlp
OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf
OTEL_EXPORTER_OTLP_ENDPOINT=http://collector.example.com:4318
```

> 默认不导出 prompt 和 tool input（敏感）。开启标志见 [observability 文档](https://code.claude.com/docs/en/agent-sdk/observability)。

**成本追踪：** 详见 [Cost tracking](https://code.claude.com/docs/en/agent-sdk/cost-tracking)。

---

## 16. 多租户隔离与安全

共享容器服务多个租户时，文件系统设置和 `CLAUDE.md` 记忆可能**跨租户泄漏**。

### 16.1 SDK 层隔离（必做）

```typescript
for await (const message of query({
  prompt,
  options: {
    cwd: tenantDir,             // 每个租户独立工作目录
    settingSources: [],         // 不从 fs 加载 settings
    env: {
      ...process.env,           // 保留 PATH / ANTHROPIC_API_KEY
      CLAUDE_CONFIG_DIR: configDir,
      CLAUDE_CODE_DISABLE_AUTO_MEMORY: "1",  // 禁用 auto-memory
    },
  },
})) { ... }
```

```python
options = ClaudeAgentOptions(
    cwd=tenant_dir,
    setting_sources=[],
    env={
        "CLAUDE_CONFIG_DIR": config_dir,
        "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
    },
)
```

> `env` 在 TypeScript 是**替换**（必须 `...process.env`）；Python 是**合并**。

### 16.2 网络层隔离（强烈推荐）

- 每个租户独立出站 IP / 凭据 / 域名白名单
- 走 egress proxy，由代理注入 API key（容器内不持密钥）
- 入站鉴权放在 gateway，不要让 agent 容器自己校验用户 token

详见 [Secure deployment](https://code.claude.com/docs/en/agent-sdk/secure-deployment)。

### 16.3 已知限制

| 限制 | 应对 |
|------|------|
| 无顶层 session 超时 | 设 `maxTurns` 限制轮次 |
| 长 session 内存增长 | 定期回收 subagent / recycle subprocess |
| 大规模并行 subagent fanout | 分批避免触达 rate limit |
| 无 subagent wall-clock deadline | 在 `AgentDefinition` 设 `maxTurns`；仅 background subagent 有 `CLAUDE_ASYNC_AGENT_STALL_TIMEOUT_MS` 监视 |

---

## 17. 离线环境开发 Agent（专章）

> 本节专门讲在**无外网或受限网络**环境下开发/运行 Agent SDK 的实践：哪些步骤必须联网、如何提前缓存、断网时 agent 的能力边界、以及离线调试技巧。

### 17.1 哪些环节依赖网络

把 Agent SDK 的依赖链拆开看，网络出现在四个层面：

| 层面 | 是否需联网 | 说明 / 离线应对 |
|------|----------|----------------|
| **① 安装 SDK 本体** | ✅ 必须联网（一次性） | `pip install` / `npm install` 要访问 PyPI/npm。可提前在有网机器缓存后离线安装（见 17.2）。TS SDK 还会下载平台 native binary，缓存时务必带 `--include=optional`。 |
| **② 调用 Claude API** | ✅ 每次推理必须联网 | agent 的"大脑"在 `api.anthropic.com`（或 Bedrock/Vertex/Foundry 端点）。**这是无法绕过的**——离线环境里 agent 不能真正"思考"。 |
| **③ Claude 调用网络类内置工具** | ✅ 按需联网 | `WebSearch`、`WebFetch` 要外网；`WebFetch` 抓取的 URL 必须可达。离线时这两个工具会失败（返回错误结果给 Claude，agent loop 会继续但拿不到数据）。 |
| **④ MCP server 进程** | ⚠️ 取决于 server | stdio 本地 server（如 filesystem、自建进程内工具）可离线；HTTP/SSE 远程 server 需联网。第三方 `npx` server 首次要联网下载包。 |
| **⑤ 文件 / 命令类工具** | ❌ 纯离线 | `Read`/`Write`/`Edit`/`Bash`/`Glob`/`Grep` 全程不联网。agent 在本地文件系统工作的部分完全离线可用。 |

**关键认知**：离线环境里你能完整开发、装载、跑通 agent loop 的"骨架"与所有本地工具/自定义工具/MCP 本地 server，**唯一联网的是最终调 Claude API 那一步**。所以离线开发的工作流是：**在有网环境把依赖、示例、prompt 都准备好 → 离线环境验证除 API 调用外的全部链路 → 联网窗口期跑真实推理**。

### 17.2 离线缓存依赖（在有网机器预下载）

**Python（推荐离线 wheel 包）：**
```bash
# 在有网机器：下载 claude-agent-sdk 及其依赖的 wheel
pip download claude-agent-sdk -d ./offline-wheels/
# 或用 uv（更快，自动解析依赖树）
uv pip download claude-agent-sdk -o ./offline-wheels/

# 拷贝 ./offline-wheels/ 到离线机器后：
pip install --no-index --find-links=./offline-wheels/ claude-agent-sdk
```

**TypeScript（离线 tarball）：**
```bash
# 在有网机器：打包（含 optional 的 native binary）
npm pack @anthropic-ai/claude-agent-sdk
# 若 native binary 是单独 optional 依赖，也要 pack：
npm pack @anthropic-ai/claude-agent-sdk-<platform>   # 按目标平台

# 离线机器：从本地 tarball 安装
npm install ./anthropic-ai-claude-agent-sdk-*.tgz
# 或配本地 registry / verdaccio 私服
```

> **TS native binary 注意**：SDK 为每个平台捆绑一个 native Claude Code 二进制作为 optional dependency。缓存时务必包含目标平台那个，否则运行时报 "Claude Code not found"（`CLINotFoundError`）。也可在有网机器预装一次让 binary 落入 npm 缓存，离线机器用 `npm install --cache=./npm-cache --offline`。

**第三方 MCP server（如 `@modelcontextprotocol/server-*`）：**
```bash
# 有网机器：用 npm pack 或直接预装到全局，让包进 npm 缓存
npm install -g @modelcontextprotocol/server-filesystem
# 离线机器配 npm --offline，或把 server 代码 vendor 进项目
```

### 17.3 断网时 agent 能做什么 / 不能做什么

| 能做（纯离线） | 不能做（需联网） |
|--------------|----------------|
| 装好的 SDK 装载、import 不报错 | 真正调用 Claude 推理（任何 prompt 都会卡在 API） |
| 注册进程内自定义工具、MCP stdio server | `WebSearch` / `WebFetch` |
| `Read`/`Glob`/`Grep` 扫描代码库（作为工具被 Claude 调用时需 API） | 访问 HTTP/SSE 远程 MCP server |
| 本地 `Bash`/`Edit`/`Write`（作为工具被调用时需 API） | 首次下载未缓存的 `npx` server |

> 所以"断网验证"的本质是：**验证 SDK 能正确 spawn CLI 子进程、工具注册成功、消息流 schema 正确**——而不是验证 agent 真能完成任务（那必须联网调 API）。见 §17.5 的离线调试技巧。

### 17.4 离线友好的 agent 设计建议

1. **优先用进程内自定义工具**（`create_sdk_mcp_server`）而非远程 MCP——纯本地、无网络依赖、断网可注册。
2. **把需要联网的能力隔离到少数工具**：如把"查最新信息"收口到一个 `search_web` 工具，断网时该工具返回友好错误（`is_error: true`），agent loop 继续。
3. **`WebFetch`/`WebSearch` 慎入 `allowed_tools`**：离线环境放了也是失败。可按环境条件动态拼 `allowed_tools`。
4. **设短超时与重试上限**，避免断网时 agent 长时间挂起：
   ```python
   options = ClaudeAgentOptions(env={
       "API_TIMEOUT_MS": "30000",              # 单请求 30s（默认 600s 太长）
       "CLAUDE_CODE_MAX_RETRIES": "1",         # 重试 1 次（默认 10）
       "CLAUDE_ENABLE_STREAM_WATCHDOG": "1",   # 开流式空闲看门狗
       "CLAUDE_STREAM_IDLE_TIMEOUT_MS": "30000",
   })
   ```
5. **`max_turns` + `max_budget_usd` 双保险**：离线/不稳定网络下，设上限防止 agent 卡在重试循环里烧钱。
6. **用 `setting_sources=[]` 锁定配置**：离线机器文件系统可能不规范，显式禁用 fs 配置避免加载到意外内容。

### 17.5 离线调试技巧

- **验证 SDK 装载**（不触发 API）：写个只 import 并打印版本的小脚本，离线可跑。
- **验证工具注册**：`create_sdk_mcp_server` 后打印 `server` 对象，确认工具入列。
- **验证 CLI 子进程能 spawn**：调一次 `query()` 即使 API 失败，也能看到 `SystemMessage(init)` 是否产出——产出说明子进程起来了，失败只在 API 调用层。
- **抓 stderr 排错**：`ClaudeAgentOptions(stderr=lambda line: log.write(line))` 把 CLI 子进程 stderr 落盘，离线排查很有用。
- **mock API 测试 agent 逻辑**：用 `transport` 参数注入自定义 Transport（见附录速查），拦截发给 CLI 的请求，离线模拟消息流测试你的消息处理代码——**完全不碰真 API**。
- **本地 LLM 网关**：若离线环境有内网部署的兼容 Anthropic API 的网关（如自建推理服务），设 `ANTHROPIC_BASE_URL` 指向它，则②层也能离线。

> 配套的 `sdk/examples/offline-agent/` 提供了一个断网可验证 SDK 装载与循环骨架的最小示例（仅最终调 API 那步需网），见该目录 README。

---

## 18. 常见问题与排错

### 18.1 API key 找不到

检查 `ANTHROPIC_API_KEY` 是否在 `.env` 或 shell 环境里。

### 18.2 Opus 4.7 报错 `thinking.type.enabled` 不支持

升级到 Agent SDK ≥ v0.2.111。Opus 4.7 用 `thinking.type.adaptive` + `output_config.effort`。

### 18.3 MCP server 连接失败

```python
if isinstance(msg, SystemMessage) and msg.subtype == "init":
    for s in msg.data.get("mcp_servers", []):
        if s.get("status") == "failed":
            print(f"⚠️ {s['name']} failed: {s.get('error')}")
```

常见原因：
- 环境变量缺失
- `npx` 包未安装 / Node.js 不在 PATH
- 数据库连接串格式错
- 远端 URL 不可达 / 被防火墙拦

### 18.4 MCP 工具看不到

检查是否在 `allowedTools` 中加了 `mcp__server__*` 通配符或具体名字。**`acceptEdits` 模式不会自动批准 MCP 工具**。

### 18.5 MCP 连接超时

默认 60 秒。检查服务端启动慢的原因，或用更轻量的 server。

### 18.6 工具调用很慢 / 占满 context

- 启用 Tool Search（默认已开）
- 给单个 server 设 `alwaysLoad: true` 强制立即加载
- 把单个工具的 `_meta["anthropic/maxResultSizeChars"]` 调高
- 拆分 prompt 让 Claude 不必扫所有工具定义

---

## 附录：完整 API 参考

- [TypeScript SDK Reference](https://code.claude.com/docs/en/agent-sdk/typescript)
- [Python SDK Reference](https://code.claude.com/docs/en/agent-sdk/python)
- [变更日志 TS](https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md)
- [变更日志 Python](https://github.com/anthropics/claude-agent-sdk-python/blob/main/CHANGELOG.md)

> **离线速查**：`ClaudeAgentOptions` 全字段、消息类型对照、Hook 事件、结果 subtype 等已整理成离线速查表，见 [API 速查表](./api-cheatsheet.md)（无需联网）。

## 相关文档

- **[API 速查表](./api-cheatsheet.md)** — 离线可查的全字段表/对照表/枚举值速查
- **[离线示例工程](./examples/offline-agent/)** — 断网可验证 SDK 装载与循环骨架的最小示例
- [MCP Server 开发指南](../mcp/development-guide.md) — 协议层、stdio/HTTP transport、常见 server
- [Sub-Agent 开发指南](../sub-agents/development-guide.md) — 在 Claude Code 里直接定义 sub-agent
- [Agent 协议与多 Agent 系统（A2A）](../../topics/agent-protocols.md) — 跨框架、跨厂商的 agent 互操作
- [RAG 与知识管理架构](../../topics/rag-knowledge-architecture.md) — NotebookLM 范式、向量数据库、agent 集成