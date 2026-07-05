# Claude Code 扩展机制：概览与速查

> **本文定位**：跨 Skill / Sub-Agent 两个扩展机制的**对比视角** + **共享最佳实践** + **速查卡片**。
> 各机制本身的完整开发指南请看：
> - Skill → [skills/development-guide.md](../skills/development-guide.md)
> - Sub-Agent → [sub-agents/development-guide.md](../sub-agents/development-guide.md)
>
> 提炼自早期合并版 `references/extension-guide.md`，于 2026-07-05 拆分为各自指南 + 本文。

---

## 一、两大扩展机制概览

Claude Code 提供两种核心扩展机制来增强 AI 助手的能力：

| 维度 | Skill | Sub-Agent |
|------|-------|-----------|
| **本质** | 注入到当前上下文的指令/知识 | 在独立上下文窗口中运行的专业代理 |
| **上下文** | 注入到主对话 | 完全隔离的独立窗口 |
| **工具限制** | 无（继承主对话） | 可精确控制白名单/黑名单 |
| **模型** | 继承主对话 | 可独立指定 haiku/sonnet/opus |
| **嵌套** | 可在主对话中运行 | **不能**嵌套调用其他 Sub-Agent |
| **生命周期** | 按需加载到上下文，压缩时保留前 5,000 token | 独立会话，完成后返回摘要 |
| **适用场景** | 工作流、领域知识、标准化操作 | 大量输出隔离、工具限制、专业任务 |
| **文件格式** | Markdown + YAML frontmatter | Markdown + YAML frontmatter |
| **存放位置** | `.claude/skills/<name>/SKILL.md` | `.claude/agents/<name>.md` |

**两者可以协作**：Sub-Agent 可通过 `skills` 字段预加载 Skill 内容，结合隔离执行与领域知识。

## 二、如何选择：Skill vs Sub-Agent vs CLAUDE.md

| 维度 | CLAUDE.md | Skill | Sub-Agent |
|------|-----------|-------|-----------|
| **加载时机** | 始终加载 | 按需加载 | 任务委派时创建 |
| **上下文成本** | 始终消耗 | 仅触发时消耗 | 独立窗口，不占主上下文 |
| **适合内容** | 项目事实、约定 | 操作流程、专业知识 | 独立任务、大量输出 |
| **可复用性** | 项目绑定 | 可跨项目共享 | 可跨项目共享 |
| **工具控制** | 无 | 可配 `allowed-tools` | 精确白名单/黑名单 |
| **触发机制** | 自动 | 自动或手动 `/skill-name` | 自动或手动 `@agent-name` |

**决策路径**：

- 项目固定约定 → CLAUDE.md
- 可复用的工作流/知识 → Skill
- 需要隔离上下文或限制工具 → Sub-Agent
- 需要领域知识 + 隔离执行 → Sub-Agent + 预加载 Skill

---

## 三、共享最佳实践

### Description 编写（两者通用）

- 描述**何时使用**，而非**做什么**
- 包含具体症状、场景和关键词
- 适当"推销" —— Claude 倾向不触发
- 第三人称
- Skill 的 description 上限约 1,536 字符，关键用例放前面

### 命名规范

```
Skill:   目录名决定命令名，如 .claude/skills/deploy/SKILL.md → /deploy
Agent:   name 字段决定标识，小写字母 + 连字符，如 code-reviewer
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

项目级 Skill 和 Sub-Agent 应提交到 Git 与团队共享：

```bash
git add .claude/skills/ .claude/agents/
```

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

**如何跨项目共享？**
放到 `~/.claude/agents/`（用户级），或创建 Plugin 分发。

---

## 五、快速参考卡片

```
┌──────────────────────────────────────────────────────────┐
│           Claude Code 扩展开发速查                         │
├──────────────────────────────────────────────────────────┤
│                                                          │
│  SKILL                                                   │
│  ├ 存放: .claude/skills/<name>/SKILL.md                  │
│  ├ 调用: /skill-name 或自动触发                           │
│  ├ 必填: name, description                               │
│  ├ 核心: description 是触发关键，要具体且主动              │
│  ├ 高级: 动态注入 !`cmd`，参数 $name/$N/$ARGUMENTS        │
│  └ 附属: references/, scripts/, examples/                │
│                                                          │
│  SUB-AGENT                                               │
│  ├ 存放: .claude/agents/<name>.md 或 ~/.claude/agents/   │
│  ├ 调用: @agent-name / 自然语言 / --agent CLI             │
│  ├ 必填: name, description                               │
│  ├ 模型: haiku(快) | sonnet(平衡) | opus(强) | inherit    │
│  ├ 记忆: user(跨项目) | project(Git共享) | local          │
│  ├ 运行: 前台(阻塞) | 后台(并发)                          │
│  ├ 隔离: isolation: worktree                             │
│  └ Fork: CLAUDE_CODE_FORK_SUBAGENT=1（继承完整对话）      │
│                                                          │
│  选择决策                                                 │
│  ├ 项目固定约定     → CLAUDE.md                           │
│  ├ 可复用工作流/知识 → Skill                              │
│  ├ 隔离上下文/限工具 → Sub-Agent                          │
│  └ 知识 + 隔离       → Sub-Agent + skills 预加载          │
└──────────────────────────────────────────────────────────┘
```

---

## 六、变量速查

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