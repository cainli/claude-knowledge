# Claude Code 扩展机制：概览与对比

> **本文定位**：跨 Skill / Sub-Agent / Output Style / MCP Server / Agent SDK **五大扩展机制**的对比视角与共享最佳实践。
>
> 各机制的完整开发指南请看 `guides/<mechanism>/development-guide.md`。变量与速查卡片见 [quick-reference-cards.md](./quick-reference-cards.md)。

---

## 一、五大扩展机制概览

Claude Code 提供五种核心扩展机制来增强 AI 助手的能力：

| 维度 | Skill | Sub-Agent | Output Style | MCP Server | Agent SDK |
|------|-------|-----------|--------------|------------|-----------|
| **本质** | 注入到上下文的指令/知识 | 独立窗口运行的专业代理 | 附加到 system prompt 的风格定义 | 暴露给 Claude 的工具集 | 你的 Python/TS 程序 |
| **上下文** | 注入主对话 | 完全隔离 | 注入主对话（追加 system prompt） | 工具暴露在主对话 | 你控制的完整进程 |
| **工具限制** | 无（继承主对话） | 精确白/黑名单 | 无 | 由 server 决定 | 精确控制 |
| **模型** | 继承主对话 | 可独立指定 | 继承主对话 | 继承主对话 | 可独立指定 |
| **嵌套** | 可在主对话中运行 | **不能**嵌套其他 Sub-Agent | 可与其他机制叠加 | 可在 Skill / Agent / SDK 中加载 | 可加载任意其他机制 |
| **生命周期** | 按需加载，压缩时保留前 5,000 token | 独立会话，完成后返回摘要 | 持续生效，需 `/clear` | 长驻进程或按需拉起 | 你自己控制 |
| **适用场景** | 工作流、领域知识、标准化操作 | 大输出隔离、工具限制、专业任务 | 持续风格偏好（语气、详略、表达模式） | 外部系统接入（API、DB、工具） | 程序化 agent 自动化 |
| **文件格式** | Markdown + YAML frontmatter | Markdown + YAML frontmatter | Markdown + YAML frontmatter | JSON-RPC 协议 | 你的代码 |
| **存放位置** | `.claude/skills/<name>/SKILL.md` | `.claude/agents/<name>.md` | `.claude/output-styles/<name>.md` | 由 server 决定 | 你的仓库内 |

**协同关系**：
- Sub-Agent 可通过 `skills` 字段预加载 Skill 内容（知识 + 隔离）。
- Skill 可通过动态注入（`` !`cmd` ``）调用 MCP 提供的工具。
- Agent SDK 可加载任意其他四种机制（Skill / Agent / MCP / Output Style）。

---

## 二、如何选择

| 维度 | CLAUDE.md | Skill | Sub-Agent | Output Style | MCP | Agent SDK |
|------|-----------|-------|-----------|--------------|-----|-----------|
| **加载时机** | 始终加载 | 按需加载 | 任务委派时 | 启动 + `/config` | 启动 / 按需 | 程序启动 |
| **上下文成本** | 始终消耗 | 仅触发时消耗 | 独立窗口，不占主上下文 | 始终附加 | 工具描述按需 | 你自己管 |
| **适合内容** | 项目事实、约定 | 操作流程、专业知识 | 独立任务、大量输出 | 改变怎么说 | 外部系统对接 | 自动化流水线 |
| **可复用性** | 项目绑定 | 可跨项目 | 可跨项目 | 可跨项目 | 可跨项目 | 可跨项目 |
| **工具控制** | 无 | 可配 `allowed-tools` | 精确白/黑名单 | 无 | 由 server 决定 | 精确控制 |
| **触发机制** | 自动 | 自动或 `/skill-name` | 自动或 `@agent-name` | `/config` 选 | 工具调用 | 程序调用 |

**决策路径**：

- 项目固定约定 → `CLAUDE.md`
- 可复用的工作流 / 知识 → Skill
- 需要隔离上下文或限制工具 → Sub-Agent
- 改变持续的语气 / 表达模式 → Output Style
- 让 Claude 访问外部系统 → MCP Server
- 程序化构建自动化 agent → Agent SDK

---

## 三、共享最佳实践

### Description 编写

- 描述**何时使用**，而非**做什么**
- 包含具体症状、场景和关键词
- 适当"推销"——Claude 倾向不触发
- 第三人称
- Skill 的 description 上限约 1,536 字符，关键用例放前面

### 命名规范

```
Skill:        目录名决定命令名，如 .claude/skills/deploy/SKILL.md → /deploy
Sub-Agent:    name 字段决定标识，小写字母 + 连字符，如 code-reviewer
Output Style: 文件名（不含 .md）= name，如 concise.md → "concise"
MCP Server:   配置中的 key 名（小写连字符）
```

### 工具最小化

```yaml
# 好 —— 只授予必要权限
tools: Read, Grep, Glob

# 避免 —— 给不需要的权限
tools: Read, Write, Edit, Bash, Grep, Glob, ...
```

### 写作风格

- 解释 why，而非强制命令
- 祈使语气
- 保持简洁（Skill 主体 < 500 行，详细内容放附属文件）
- 包含输入/输出示例

### 版本控制

项目级 Skill / Sub-Agent / Output Style 应提交到 Git 与团队共享：

```bash
git add .claude/skills/ .claude/agents/ .claude/output-styles/
```

---

## 四、常见问题与排错

### Skill 问题

**Skill 没有触发**：

1. 检查 description 是否包含用户自然说的关键词
2. 确认 skill 出现在可用列表中
3. 直接用 `/skill-name` 调用

**Skill 触发太频繁**：

1. 让 description 更具体
2. 添加 `disable-model-invocation: true`
3. 使用 `paths` 限制文件范围

**Description 被截断**：

- 关键用例放最前面
- 用 `skillOverrides` 将低优先级 skill 设为 `name-only`

**Skill 在压缩后失效**：重新调用一次即可恢复完整内容（压缩时保留前 5,000 token，总预算 25,000 token）。

### Sub-Agent 问题

**Sub-Agent 修改文件后主对话能看到吗？**
是。Sub-Agent 在同一工作目录操作。如需隔离，使用 `isolation: worktree`。

**Sub-Agent 可以调用其他 Sub-Agent 吗？**
不可以。需要多步委派时，在主对话中链式调用。

**编辑了 Sub-Agent 文件但不生效？**
直接修改文件后需重启会话。通过 `/agents` 创建的不需要。

**如何调试 Sub-Agent 行为？**
查看 `~/.claude/projects/{project}/{sessionId}/subagents/` 下的 JSONL 日志。

**Plugin Sub-Agent 的限制？**
不支持 `hooks`、`mcpServers`、`permissionMode`。需要时复制到 `.claude/agents/` 或 `~/.claude/agents/`。

### Output Style 问题

**选完 style 不生效？**
必须跑一次 `/clear` 或重启 session。Output Style 在启动时附加到 system prompt，不在运行时切换。

**想保留软件工程能力**：`keep-coding-instructions: true`。只在改"怎么说"时为 true；改"做什么"时为 false。

### MCP Server 问题

**server 启动失败**：

1. 检查 stdio/HTTP transport 配置
2. 验证 `.mcp.json` 文件位置
3. 用 `claude --debug` 启动看错误

**OAuth 流程卡住**：确认 redirect URI 与 `claude.ai/oauth/callback` 一致。

### Agent SDK 问题

**会话续不上**：`continue_conversation: true`（TS）或 `continue: true` 默认会续当前目录最近 session。显式 `resume: "<session-id>"` 更可靠。

**headless 跑挂**：先在交互模式确认逻辑，再切 headless。

---

## 五、与其他参考资料

| 文档 | 内容 |
|------|------|
| [quick-reference-cards.md](./quick-reference-cards.md) | ASCII 速查卡 + 变量速查表（本文 §5 旧内容，独立成文） |
| [topics/agent-protocols.md](../topics/agent-protocols.md) | A2A、MCP、Claude 集成模式（协议层视角） |
| [topics/slash-commands.md](../topics/slash-commands.md) | Slash Command 完整手册（PM 实操视角） |
| [topics/rag-knowledge-architecture.md](../topics/rag-knowledge-architecture.md) | 给 agent 接入私有知识库 |

---

> **维护提醒**：本仓库本身的命名与目录规约见 [CONTRIBUTING.md](../CONTRIBUTING.md)。给 agent 自己看的工作流约定见 [.agents/README.md](../.agents/README.md)。