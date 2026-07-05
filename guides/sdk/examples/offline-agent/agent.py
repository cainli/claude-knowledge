"""
离线友好型 Agent 示例。

设计目标：在断网环境也能验证 SDK 装载、agent loop 骨架、自定义工具注册、
消息流处理——唯一需要联网的是「真正调用 Claude API」那一步（见 run_live）。

三个验证层级：
  - Level 0（纯离线）: check_offline_ready()  —— 不触发任何 API
  - Level 1（离线 mock）: run_mock()           —— 用自定义 Transport 模拟消息流
  - Level 2（需联网）  : run_live()             —— 真实 query() 调 Claude

用法：
  python agent.py check     # Level 0：断网可跑
  python agent.py mock      # Level 1：断网可跑
  python agent.py live      # Level 2：需 ANTHROPIC_API_KEY + 联网
"""

from __future__ import annotations

import asyncio
import sys
from typing import Any

# Level 0 的第一步：能 import 就说明 SDK 装好了
from claude_agent_sdk import (
    query,
    ClaudeAgentOptions,
    AssistantMessage,
    ResultMessage,
    SystemMessage,
    TextBlock,
    ToolUseBlock,
    tool,
    create_sdk_mcp_server,
    ToolAnnotations,
)


# ─────────────────────────────────────────────────────────────
# 进程内自定义工具：纯本地计算，零网络依赖
# 即使断网，这些工具的「注册」也能成功；被 Claude 调用则需 API。
# ─────────────────────────────────────────────────────────────


@tool(
    "reverse_string",
    "Reverse a string. Pure local computation, no network.",
    {"text": str},
    annotations=ToolAnnotations(readOnlyHint=True),
)
async def reverse_string(args: dict[str, Any]) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": args["text"][::-1]}]}


@tool(
    "count_words",
    "Count words in a text. Pure local computation, no network.",
    {"text": str},
    annotations=ToolAnnotations(readOnlyHint=True),
)
async def count_words(args: dict[str, Any]) -> dict[str, Any]:
    n = len(args["text"].split())
    return {"content": [{"type": "text", "text": f"{n} words"}]}


def build_local_server():
    """把纯本地工具打包成进程内 MCP server。"""
    return create_sdk_mcp_server(
        name="local-utils",
        version="1.0.0",
        tools=[reverse_string, count_words],
    )


def build_options() -> ClaudeAgentOptions:
    """构造离线友好的 options。"""
    return ClaudeAgentOptions(
        mcp_servers={"local": build_local_server()},
        # 预批准本地工具，无需权限提示
        allowed_tools=[
            "mcp__local__reverse_string",
            "mcp__local__count_words",
        ],
        # 离线/不稳定网络：设短超时与低重试，避免长时间挂起
        env={
            "API_TIMEOUT_MS": "30000",
            "CLAUDE_CODE_MAX_RETRIES": "1",
        },
        max_turns=10,          # 防失控
        max_budget_usd=0.20,   # 预算上限
    )


# ─────────────────────────────────────────────────────────────
# Level 0：纯离线健康检查（不触发 API）
# ─────────────────────────────────────────────────────────────


async def check_offline_ready() -> None:
    """断网可跑：验证 SDK 装载、工具注册、options 构造。"""
    print("[Level 0] SDK 装载 ✓")
    print(f"  reverse_string 工具已注册: {reverse_string.name}")
    print(f"  count_words 工具已注册: {count_words.name}")

    server = build_local_server()
    print(f"  MCP server 构造成功: {server.get('name')}")

    opts = build_options()
    print(f"  Options 构造成功，已预批准 {len(opts.allowed_tools)} 个工具")

    # 直接调用工具 handler 验证本地逻辑（不走 Claude、不走 API）
    result = await reverse_string.handler({"text": "hello"})
    print(f"  reverse_string('hello') = {result['content'][0]['text']}")
    print("[Level 0] 全部通过。SDK 骨架在离线环境可用。")


# ─────────────────────────────────────────────────────────────
# Level 1：离线 mock（自定义 Transport 模拟消息流，不碰真 API）
# ─────────────────────────────────────────────────────────────


class OfflineMockTransport:
    """
    模拟 Transport：不发请求给真 CLI，而是产出一组预设消息。

    用途：断网环境下测试「你的消息处理代码」是否正确解析
    SystemMessage / AssistantMessage / ResultMessage。
    完全不触发 Claude API。
    """

    def __init__(self, script: list[dict[str, Any]]):
        self._script = script

    async def connect(self) -> None:
        pass

    async def write(self, data: str) -> None:
        pass  # 忽略真实输入

    async def read_messages(self):
        for msg in self._script:
            yield msg

    async def close(self) -> None:
        pass

    def is_ready(self) -> bool:
        return True

    async def end_input(self) -> None:
        pass


def make_mock_script() -> list[dict[str, Any]]:
    """构造一组假消息，模拟 Claude 调用 reverse_string 后返回结果。"""
    return [
        {"type": "system", "subtype": "init", "data": {"session_id": "mock-session-001"}},
        {
            "type": "assistant",
            "content": [
                {"type": "text", "text": "我来反转这个字符串。"},
                {
                    "type": "tool_use",
                    "id": "toolu_mock_1",
                    "name": "mcp__local__reverse_string",
                    "input": {"text": "offline"},
                },
            ],
            "model": "mock-model",
        },
        {
            "type": "user",
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": "toolu_mock_1",
                    "content": "enilffo",
                }
            ],
        },
        {
            "type": "result",
            "subtype": "success",
            "result": "反转结果：enilffo",
            "session_id": "mock-session-001",
            "total_cost_usd": 0.0,
            "num_turns": 2,
            "is_error": False,
            "duration_ms": 0,
            "duration_api_ms": 0,
        },
    ]


async def run_mock() -> None:
    """断网可跑：用 mock Transport 验证消息处理逻辑。"""
    print("[Level 1] 用 mock Transport 模拟消息流（不碰真 API）")

    transport = OfflineMockTransport(make_mock_script())
    async for message in query(
        prompt="Reverse the word 'offline'",
        options=build_options(),
        transport=transport,  # type: ignore[arg-type]
    ):
        if isinstance(message, SystemMessage) and message.subtype == "init":
            print(f"  [init] session={message.data.get('session_id')}")
        elif isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    print(f"  [assistant] {block.text}")
                elif isinstance(block, ToolUseBlock):
                    print(f"  [tool call] {block.name}({block.input})")
        elif isinstance(message, ResultMessage):
            print(f"  [result] subtype={message.subtype}, result={message.result!r}")

    print("[Level 1] 消息处理代码在离线环境验证通过。")


# ─────────────────────────────────────────────────────────────
# Level 2：真实推理（需联网 + ANTHROPIC_API_KEY）
# ─────────────────────────────────────────────────────────────


async def run_live() -> None:
    """需联网：真实 query() 调 Claude，让 Claude 调用我们的本地工具。"""
    print("[Level 2] 真实推理（需联网 + ANTHROPIC_API_KEY）")

    async for message in query(
        prompt="用 reverse_string 工具反转字符串 'claude-agent-sdk'，并说明结果。",
        options=build_options(),
    ):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    print(f"  [assistant] {block.text}")
                elif isinstance(block, ToolUseBlock):
                    print(f"  [tool call] {block.name}({block.input})")
        elif isinstance(message, ResultMessage):
            cost = message.total_cost_usd
            print(f"  [result] subtype={message.subtype}")
            if message.subtype == "success":
                print(f"  最终结果：{message.result}")
            if cost is not None:
                print(f"  花费：${cost:.4f}")


# ─────────────────────────────────────────────────────────────
# 入口
# ─────────────────────────────────────────────────────────────


COMMANDS = {
    "check": check_offline_ready,
    "mock": run_mock,
    "live": run_live,
}


async def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd not in COMMANDS:
        print(f"未知命令：{cmd}")
        print(f"可用命令：{', '.join(COMMANDS)}")
        return 1
    await COMMANDS[cmd]()
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
