# 离线友好型 Agent 示例

最小可跑示例，演示如何在**断网环境**验证 Claude Agent SDK 的装载、agent loop 骨架、自定义工具注册、消息流处理。唯一需要联网的是「真正调用 Claude API」那一步。

## 设计：三个验证层级

| 层级 | 命令 | 是否需联网 | 验证什么 |
|------|------|----------|---------|
| **Level 0** | `python agent.py check` | ❌ 纯离线 | SDK 装载、工具注册、options 构造、本地工具逻辑 |
| **Level 1** | `python agent.py mock` | ❌ 纯离线 | 用自定义 `Transport` 模拟消息流，验证你的消息处理代码 |
| **Level 2** | `python agent.py live` | ✅ 需联网 | 真实 `query()` 调 Claude，让 Claude 调用本地工具 |

> **核心思路**：把「SDK 骨架 + 本地工具 + 消息处理」与「调 Claude API」彻底分离。断网时能跑通前两者；联网窗口期才跑 Level 2。

## 自定义工具（纯本地，零网络）

示例注册了两个进程内 MCP 工具，完全不依赖任何外部服务：

- `reverse_string` —— 反转字符串
- `count_words` —— 统计单词数

即使断网，工具的**注册**也能成功；被 Claude 真正调用则需联网（因为调用决策由 Claude API 做出）。

## 离线准备步骤

### 1. 在有网机器缓存依赖

```bash
# 下载 wheel 包（连同依赖）
pip download claude-agent-sdk -d ./offline-wheels/

# 拷贝 offline-wheels/ 到离线机器
```

### 2. 离线机器安装

```bash
pip install --no-index --find-links=./offline-wheels/ claude-agent-sdk
```

### 3. 离线验证（Level 0 + 1）

```bash
python agent.py check    # 不触发 API
python agent.py mock     # 用 mock Transport 验证消息处理
```

两者通过即说明：SDK 装好了、CLI 子进程能起、工具注册成功、你的消息解析逻辑正确。

### 4. 联网窗口期跑真实推理（Level 2）

```bash
export ANTHROPIC_API_KEY=sk-ant-xxx   # 见 .env.example
python agent.py live
```

## 关于 Level 1 的 mock Transport

`OfflineMockTransport` 实现了 SDK 的 `Transport` 接口（`connect`/`write`/`read_messages`/`close`/`is_ready`/`end_input`），但不发请求给真 CLI，而是产出一组预设消息（init → assistant+tool_use → user(tool_result) → result）。

**用途**：断网下测试「你的代码如何解析 `SystemMessage` / `AssistantMessage` / `ResultMessage`、如何处理 `ToolUseBlock`」——完全不触发 Claude API。这对在离线 CI 里跑 agent 逻辑的单测特别有用。

> ⚠️ `Transport` 是底层内部 API，未来版本接口可能变。生产别依赖它做 mock，仅用于离线测试。

## 离线环境的能力边界

| 能做（离线） | 不能做（需联网） |
|------------|----------------|
| SDK 装载、import | 真正调用 Claude 推理 |
| 注册进程内工具 / stdio MCP server | `WebSearch` / `WebFetch` |
| mock Transport 测试消息处理 | 访问 HTTP/SSE 远程 MCP server |

详见上级手册 `../../development-guide.md` 的「§17 离线环境开发 Agent」专章。

## 文件

- `agent.py` —— 示例主程序（三个层级）
- `.env.example` —— 环境变量模板
- `requirements.txt` —— 依赖清单
