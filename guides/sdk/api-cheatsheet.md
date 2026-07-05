# Claude Agent SDK 离线 API 速查表

> 自包含速查表，离线可查。基于官方文档（2026/06）整理。配套主手册见 `development-guide.md`。

---

## 1. 入口函数 / 客户端

| 入口 | 语言 | 用途 |
|------|------|------|
| `query(prompt, options, transport?)` | Py + TS | 创建 agent loop，返回异步迭代器；默认每次新 session |
| `ClaudeSDKClient(options, transport?)` | 仅 Py | 持续对话客户端；同 session 多次 `query()`；支持 interrupt |
| `continue: true` | 仅 TS | 后续 `query()` 续当前目录最近 session |
| `tool()` / `@tool` | TS / Py | 定义进程内自定义工具 |
| `create_sdk_mcp_server()` / `createSdkMcpServer()` | Py / TS | 把自定义工具打包成进程内 MCP server |
| `list_sessions()` / `get_session_messages()` / `get_session_info()` / `rename_session()` / `tag_session()` | Py + TS | 枚举/读/改本地 session |

---

## 2. `ClaudeAgentOptions` 全字段（Python）

> TS 对应字段为 camelCase（如 `allowedTools`、`permissionMode`、`settingSources`、`maxTurns`、`maxBudgetUsd`、`includePartialMessages`、`forkSession`）。个别字段 TS 独有（见注）。

| 字段 | 类型 | 默认 | 说明 |
|------|------|------|------|
| `allowed_tools` | `list[str]` | `[]` | 预批准工具（不限制 Claude 只用这些；未列的走权限模式） |
| `disallowed_tools` | `list[str]` | `[]` | 永拒；**最先评估，覆盖一切含 bypass**。裸名移出 context，带范围仅拒匹配调用 |
| `tools` | `list[str] \| ToolsPreset \| None` | `None` | 内置工具可用性。`{"type":"preset","preset":"claude_code"}` 用默认；`[]` 移除全部内置 |
| `system_prompt` | `str \| SystemPromptPreset \| None` | `None` | 字符串=自定义；`{"type":"preset","preset":"claude_code","append":...}` 用预设可追加 |
| `mcp_servers` | `dict[str, McpServerConfig] \| str \| Path` | `{}` | MCP server 配置或配置文件路径 |
| `strict_mcp_config` | `bool` | `False` | `True` 时只用传入的 server，忽略 `.mcp.json`/用户/插件 server |
| `permission_mode` | `PermissionMode \| None` | `None` | 见 §4 |
| `can_use_tool` | `CanUseTool \| None` | `None` | 运行时权限回调（见主手册 §5.6） |
| `hooks` | `dict[HookEvent, list[HookMatcher]] \| None` | `None` | 编程式 hooks |
| `setting_sources` | `list[SettingSource] \| None` | `None`(=全部) | 文件配置源；`[]` 禁用 user/project/local |
| `skills` | `list[str] \| "all" \| None` | `None` | 启用的 skill；设了自动启用 Skill 工具 |
| `agents` | `dict[str, AgentDefinition] \| None` | `None` | 编程式 subagent |
| `plugins` | `list[SdkPluginConfig]` | `[]` | 本地插件：`{"type":"local","path":"..."}` |
| `model` | `str \| None` | `None` | 模型 ID，如 `claude-sonnet-4-6` |
| `fallback_model` | `str \| None` | `None` | 主模型失败时的备选 |
| `effort` | `EffortLevel \| None` | `None` | `low/medium/high/xhigh/max`（见主手册 §4.4） |
| `thinking` | `ThinkingConfig \| None` | `None` | `{"type":"enabled","budget_tokens":N}` / `adaptive` / `disabled` |
| `max_turns` | `int \| None` | `None` | 最大工具往返数（仅计 tool-use 轮） |
| `max_budget_usd` | `float \| None` | `None` | USD 花费上限 |
| `continue_conversation` | `bool` | `False` | 续最近 session |
| `resume` | `str \| None` | `None` | 续指定 session ID |
| `fork_session` | `bool` | `False` | resume 时分叉为新 session |
| `cwd` | `str \| Path \| None` | `None` | 工作目录（影响 CLAUDE.md/session 定位） |
| `add_dirs` | `list[str \| Path]` | `[]` | 额外可访问目录 |
| `env` | `dict[str, str]` | `{}` | 环境变量。**TS 是替换（须 `...process.env`）；Py 是合并** |
| `cli_path` | `str \| Path \| None` | `None` | 自定义 CLI 路径 |
| `settings` | `str \| None` | `None` | settings 文件路径 |
| `extra_args` | `dict[str, str \| None]` | `{}` | 透传给 CLI 的额外参数 |
| `include_partial_messages` | `bool` | `False` | 开启流式 `StreamEvent` |
| `include_hook_events` | `bool` | `False` | 消息流里包含 `HookEventMessage` |
| `sandbox` | `SandboxSettings \| None` | `None` | 沙箱配置（见主手册 §5.7） |
| `output_format` | `dict \| None` | `None` | 结构化输出 `{"type":"json_schema","schema":{...}}` |
| `betas` | `list[SdkBeta]` | `[]` | beta 特性（`context-1m-2025-08-07` 已退役） |
| `enable_file_checkpointing` | `bool` | `False` | 启用文件回滚（配合 `rewind_files`） |
| `session_store` | `SessionStore \| None` | `None` | 外部 session 存储（跨主机 resume） |
| `session_store_flush` | `"batched" \| "eager"` | `"batched"` | session 存储刷盘策略 |
| `user` | `str \| None` | `None` | 用户标识 |
| `stderr` | `Callable[[str],None] \| None` | `None` | CLI stderr 回调（排错用） |

> TS 独有：`persistSession`（`false` 时 session 仅存内存）、`auto` 权限模式。

---

## 3. 消息类型对照

| 含义 | Python 类 | TS `type` | 关键字段 |
|------|----------|-----------|---------|
| 系统事件 | `SystemMessage` | `"system"` | `subtype`（`init`/`compact_boundary`/`api_retry` 等）、`data`（含 `session_id`） |
| 助手响应 | `AssistantMessage` | `"assistant"` | `content`（内容块列表）、`model`、`usage`、`parent_tool_use_id` |
| 用户/工具结果 | `UserMessage` | `"user"` | `content`、`tool_use_result`、`parent_tool_use_id` |
| 流式增量 | `StreamEvent` | `"stream_event"` | `event`（原始 API 流事件）；需开 `include_partial_messages` |
| 最终结果 | `ResultMessage` | `"result"` | `subtype`、`result`、`total_cost_usd`、`usage`、`session_id`、`num_turns`、`stop_reason` |
| 速率限制 | `RateLimitEvent` | `"rate_limit"` | `rate_limit_info`（`status`/`resets_at`/`utilization`） |
| 后台任务起 | `TaskStartedMessage` | — | `task_id`、`task_type`（`local_bash`/`local_agent`/`remote_agent`） |
| 后台任务进度 | `TaskProgressMessage` | — | `task_id`、`usage`、`last_tool_name` |
| 后台任务完成 | `TaskNotificationMessage` | — | `task_id`、`status`（`completed`/`failed`/`stopped`） |

**跨语言访问差异**：
- Python：内容块直接 `message.content`；判类型用 `isinstance(message, ResultMessage)`
- TS：`AssistantMessage`/`UserMessage` 把原始 API 消息包在 `.message` 里，内容块在 `message.message.content`；判类型用 `message.type === "result"`

### 内容块（ContentBlock）

| 块 | Python 类 | 关键字段 |
|----|----------|---------|
| 文本 | `TextBlock` | `text` |
| 思考 | `ThinkingBlock` | `thinking`、`signature` |
| 工具调用 | `ToolUseBlock` | `id`、`name`、`input` |
| 工具结果 | `ToolResultBlock` | `tool_use_id`、`content`、`is_error` |

---

## 4. 权限模式（`permission_mode`）

| 模式 | 行为 |
|------|------|
| `default` | 无自动批准；未匹配工具触发 `canUseTool` 回调 |
| `acceptEdits` | 自动批准文件编辑 + fs 命令（`mkdir`/`touch`/`rm`/`mv`/`cp`/`sed` 等）；其它走默认 |
| `plan` | 探索并出方案不改源码；文件编辑永不自动批准，走 `canUseTool` |
| `dontAsk` | 未预批准的一律拒绝（不调 `canUseTool`） |
| `bypassPermissions` | 无提示运行一切（除非显式 `ask` 规则）；⚠️ 不能在 Unix root 下用 |
| `auto`（**仅 TS**） | 模型分类器逐调用批准/拒绝 |

**评估顺序**（见主手册 §5.5）：hooks → deny 规则 → ask 规则 → 权限模式 → allow 规则 → `canUseTool`。

---

## 5. `ResultMessage.subtype`（任务终态）

| subtype | 含义 | `result` 可用 |
|---------|------|--------------|
| `success` | 正常完成 | ✅ |
| `error_max_turns` | 触达 `maxTurns` | ❌ |
| `error_max_budget_usd` | 触达 `maxBudgetUsd` | ❌ |
| `error_during_execution` | 错误打断（API 失败/取消/interrupt） | ❌ |
| `error_max_structured_output_retries` | 结构化输出校验超重试 | ❌ |

**`stop_reason`**（最后一轮为何停）：`end_turn`（正常）/ `max_tokens`（输出上限）/ `refusal`（拒绝）。

---

## 6. Hook 事件

| 事件 | 触发时机 | 常见用途 |
|------|---------|---------|
| `PreToolUse` | 工具执行前 | 校验输入、阻断危险命令 |
| `PostToolUse` | 工具返回后 | 审计输出、触发副作用 |
| `PostToolUseFailure` | 工具执行失败 | 错误处理 |
| `UserPromptSubmit` | prompt 提交时 | 注入额外上下文 |
| `Stop` | agent 结束时 | 校验结果、保存状态 |
| `SubagentStart` / `SubagentStop` | subagent 起/止 | 跟踪并行任务 |
| `PreCompact` | 压缩前 | 归档完整 transcript |
| `Notification` | 通知事件 | — |
| `PermissionRequest` | 需权限决策 | 编程式权限处理 |

> TS 额外支持：`SessionStart`、`SessionEnd`、`Setup`、`TeammateIdle`、`TaskCompleted`、`ConfigChange`、`WorktreeCreate`、`WorktreeRemove`、`PostToolBatch`。

**Hook 回调签名**（Python）：
```python
async def hook(input_data: HookInput, tool_use_id: str | None, context: HookContext) -> HookJSONOutput
```
**返回**：`{}` = 放行；`{"decision":"block","reason":"..."}` = 阻断（reason 发给 Claude）。

`HookMatcher(matcher="Bash|Edit", hooks=[fn], timeout=60)` —— `matcher` 是工具名正则。

---

## 7. `AgentDefinition`（subagent）

| 字段 | 必填 | 说明 |
|------|------|------|
| `description` | ✅ | 何时用此 agent（Claude 据此匹配） |
| `prompt` | ✅ | 该 agent 的系统提示 |
| `tools` | — | 允许的工具；省略=继承全部 |
| `disallowedTools` | — | 移除的工具 |
| `model` | — | 模型别名（`sonnet`/`opus`/`haiku`/`inherit`）或完整 ID |
| `skills` | — | 启动时预加载的 skill |
| `mcpServers` | — | 可用的 MCP server |
| `maxTurns` | — | 最大轮次 |
| `background` | — | 后台非阻塞运行 |
| `effort` | — | 推理深度 |
| `permissionMode` | — | 权限模式 |
| `memory` | — | `"user"`/`"project"`/`"local"` |
| `initialPrompt` | — | 作为主线 agent 时自动提交的首轮 |

> ⚠️ Python 的 `AgentDefinition` 字段用 **camelCase**（`disallowedTools`/`permissionMode`/`maxTurns`），与 `ClaudeAgentOptions` 的 snake_case 不同。subagent **不能**再 spawn subagent（别在 `tools` 里放 `Agent`）。

调用 subagent：主 agent 通过 `Agent` 工具（旧名 `Task`）。**把 `"Agent"` 加进 `allowedTools`** 以自动批准。

---

## 8. 自定义工具速查

**定义**（Python）：
```python
@tool("name", "description", {"param": type}, annotations=ToolAnnotations(readOnlyHint=True))
async def fn(args: dict) -> dict:
    return {"content": [{"type": "text", "text": "..."}], "is_error": False}
```

**命名**：`mcp__{server_name}__{tool_name}`，列入 `allowed_tools`。

**返回块类型**：`text` / `image`（`data`+`mimeType`）/ `audio` / `resource`（`uri`+`text`/`blob`）/ `resource_link`。

**结构化数据**：TS 用 `structuredContent`；**Python `@tool` 只转发 `content`+`is_error`**，要 `structuredContent` 须用独立 MCP server。

**错误处理**：handler 抛未捕获异常 → 循环停；catch 后返回 `is_error: true` → 循环继续。

**并行**：设 `readOnlyHint: true` 才能与其它只读工具并发。

---

## 9. MCP transport 配置

| Transport | 配置 |
|-----------|------|
| stdio | `{"command":"npx","args":[...],"env":{...}}` |
| HTTP | `{"type":"http","url":"...","headers":{...}}` |
| SSE（弃用） | `{"type":"sse","url":"...","headers":{...}}` |
| SDK 进程内 | 直接传 `create_sdk_mcp_server()` 返回对象 |

---

## 10. 常用环境变量

| 变量 | 作用 | 默认 |
|------|------|------|
| `ANTHROPIC_API_KEY` | API 鉴权 | — |
| `ANTHROPIC_BASE_URL` | API 端点（可指内网网关） | 官方 |
| `CLAUDE_CONFIG_DIR` | 配置目录（替代 `~/.claude`） | `~/.claude` |
| `CLAUDE_CODE_DISABLE_AUTO_MEMORY` | 禁 auto-memory（多租户必做） | 未设 |
| `API_TIMEOUT_MS` | 单请求超时（ms） | 600000 |
| `CLAUDE_CODE_MAX_RETRIES` | API 重试次数 | 10 |
| `CLAUDE_ASYNC_AGENT_STALL_TIMEOUT_MS` | 后台 subagent 卡死看门狗（ms） | 600000 |
| `CLAUDE_ENABLE_STREAM_WATCHDOG` + `CLAUDE_STREAM_IDLE_TIMEOUT_MS` | 流式空闲看门狗 | 关 / 300000 |
| `CLAUDE_CODE_USE_BEDROCK` / `_VERTEX` / `_FOUNDRY` / `_ANTHROPIC_AWS` | 切第三方提供商 | — |
| OTEL 系列（`CLAUDE_CODE_ENABLE_TELEMETRY=1` 等） | OpenTelemetry 导出 | 关 |

---

## 11. 内置工具清单

| 类别 | 工具 |
|------|------|
| 文件 | `Read` / `Edit` / `Write` / `NotebookEdit` |
| 搜索 | `Glob` / `Grep` |
| 执行 | `Bash` / `Monitor` / `BashOutput` / `KillBash` |
| Web | `WebSearch` / `WebFetch` |
| 发现 | `ToolSearch` |
| 编排 | `Agent` / `Skill` / `AskUserQuestion` / `TaskCreate` / `TaskUpdate` / `TaskGet` / `TaskList` |
| MCP | `ListMcpResources` / `ReadMcpResource` |
| 计划 | `ExitPlanMode` |

> `TodoWrite` 自 Claude Code v2.1.142 起默认禁用，改用 `TaskCreate`/`TaskUpdate`/`TaskGet`/`TaskList`。设 `CLAUDE_CODE_ENABLE_TASKS=0` 可回退。

---

## 12. 错误类型（Python）

| 异常 | 触发 |
|------|------|
| `ClaudeSDKError` | 所有 SDK 错误的基类 |
| `CLINotFoundError` | CLI 未安装/找不到 |
| `CLIConnectionError` | 连接 CLI 失败 |
| `ProcessError` | CLI 进程失败（带 `exit_code`/`stderr`） |
| `CLIJSONDecodeError` | JSON 解析失败（带 `line`/`original_error`） |

---

*如发现与官方文档不符，以官方为准；本表为离线速查快照。*
