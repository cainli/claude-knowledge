# Claude Code 扩展开发完全指南：Skill 与 Sub-Agent

> 汇总整理 Claude Code 两大扩展机制 — Skill 和 Sub-Agent 的完整开发知识。
>
> 最后更新：2026-05-26

---

## 目录

**Part I — 概览与对比**
1. [两大扩展机制概览](#1-两大扩展机制概览)
2. [如何选择：Skill vs Sub-Agent vs CLAUDE.md](#2-如何选择skill-vs-sub-agent-vs-claudemd)

**Part II — Skill 开发**
3. [Skill 核心概念](#3-skill-核心概念)
4. [Skill 架构与加载机制](#4-skill-架构与加载机制)
5. [Skill Frontmatter 字段详解](#5-skill-frontmatter-字段详解)
6. [Skill 存放位置与作用域](#6-skill-存放位置与作用域)
7. [Skill 开发流程](#7-skill-开发流程)
8. [编写高质量 SKILL.md](#8-编写高质量-skillmd)
9. [Skill 高级特性](#9-skill-高级特性)
10. [Skill 测试与评估](#10-skill-测试与评估)
11. [Skill 实战模板](#11-skill-实战模板)

**Part III — Sub-Agent 开发**
12. [Sub-Agent 核心概念](#12-sub-agent-核心概念)
13. [内置 Sub-Agent](#13-内置-sub-agent)
14. [创建 Sub-Agent](#14-创建-sub-agent)
15. [Sub-Agent Frontmatter 字段详解](#15-sub-agent-frontmatter-字段详解)
16. [工具与权限控制](#16-工具与权限控制)
17. [Hooks 与生命周期](#17-hooks-与生命周期)
18. [MCP Server 集成](#18-mcp-server-集成)
19. [Skills 预加载](#19-skills-预加载)
20. [持久化记忆](#20-持久化记忆)
21. [调用方式](#21-调用方式)
22. [前台/后台运行与 Fork 模式](#22-前台后台运行与-fork-模式)
23. [上下文管理](#23-上下文管理)
24. [Sub-Agent 实战模式与示例](#24-sub-agent-实战模式与示例)

**Part IV — 最佳实践与速查**
25. [共享最佳实践](#25-共享最佳实践)
26. [常见问题与排错](#26-常见问题与排错)
27. [快速参考卡片](#27-快速参考卡片)

---

# Part I — 概览与对比

## 1. 两大扩展机制概览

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

## 2. 如何选择：Skill vs Sub-Agent vs CLAUDE.md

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

# Part II — Skill 开发

## 3. Skill 核心概念

**Skill** 是 Claude Code 的扩展机制。通过一个 `SKILL.md` 文件，将特定指令、工作流、领域知识注入到 Claude 的能力中。Skill 在被触发时加载到对话上下文，引导 Claude 按照预定义的方式工作。

### 三种 Skill 类型

| 类型 | 特点 | 示例 |
|------|------|------|
| **知识型** | 提供领域知识、约定、模式 | API 设计规范、代码风格指南 |
| **任务型** | 提供分步骤的工作流 | 部署流程、Bug 修复流程 |
| **混合型** | 知识 + 工作流结合 | TDD 流程 + 测试最佳实践 |

### 何时应该创建 Skill？

- 反复向 Claude 粘贴相同的指令
- CLAUDE.md 中的某个部分从"事实描述"变成了"操作流程"
- 需要给 Claude 添加垂直领域的专业知识
- 需要可复用的、标准化的工作流

## 4. Skill 架构与加载机制

### 目录结构

```
my-skill/
├── SKILL.md           # 主文件（必须）
├── references/        # 参考文档（按需加载）
│   ├── api-spec.md
│   └── patterns.md
├── scripts/           # 可执行脚本
│   ├── validate.sh
│   └── generate.py
├── examples/          # 示例文件
├── templates/         # 模板文件
└── assets/            # 静态资源
```

### 三级加载系统

```
第 1 级：元数据（始终在上下文中，~100 词）
  └─ name + description → Claude 用它判断是否触发

第 2 级：SKILL.md 主体（触发时加载，建议 < 500 行）
  └─ 完整的指令和工作流 → 引导 Claude 执行任务

第 3 级：附属文件（按需加载，无限制）
  └─ scripts/、references/ 等 → Claude 根据需要读取
```

### SKILL.md 基本结构

```yaml
---
# === 必需字段 ===
name: my-skill-name
description: 技能描述，说明何时触发

# === 控制字段 ===
disable-model-invocation: false  # 是否禁止 Claude 自动触发
user-invocable: true             # 是否在 / 菜单中可见
context: fork                    # 是否在子代理中运行
agent: Explore                   # 子代理类型（需 context: fork）
model: opus                      # 指定模型
effort: high                     # 推理强度

# === 工具与参数 ===
allowed-tools: Bash(git *) Read  # 免确认工具列表
argument-hint: "[issue-number]"  # 参数提示
arguments: [issue, branch]       # 命名参数定义

# === 作用域 ===
paths: "src/**/*.ts"             # 文件匹配模式限制
shell: bash                      # Shell 类型
---

# Skill 主体内容
## 用 Markdown 格式编写指令
```

## 5. Skill Frontmatter 字段详解

### 5.1 name — 显示名称

```yaml
name: my-skill
```

- 仅用于显示，不影响调用命令
- 调用命令由**目录名**决定（如 `.claude/skills/deploy/SKILL.md` → `/deploy`）
- 例外：插件根目录的 `SKILL.md`，`name` 决定命令名

### 5.2 description — 描述（最重要的字段）

description 是 Claude 判断是否触发 skill 的**主要依据**。写好 description 是 skill 成功的关键。

```yaml
# 好的 description（具体、包含触发场景）
description: |
  分析股票估值，支持港股和A股。使用多因子模型（PE/PB/ROE/DCF）计算估值区间。
  当用户提到以下需求时使用此技能：
  - 分析某只股票的投资价值
  - 查询股票估值或财务数据
  - 比较多只股票的估值水平

# 差的 description（模糊、缺乏触发场景）
description: 股票分析工具
```

**写作要点**：
- 把关键用例放在最前面（description + when_to_use 合计截断在 1,536 字符）
- 包含用户可能说的关键词和短语
- 说明 skill 能做什么，以及在什么上下文中使用
- 稍微"推销"一点 — Claude 倾向于不触发 skill，所以描述要主动一些

### 5.3 disable-model-invocation — 控制自动触发

```yaml
# 仅用户手动 /deploy 时才触发（适合有副作用的操作）
disable-model-invocation: true
```

适用场景：部署、提交、发送消息等有副作用的操作。

### 5.4 user-invocable — 控制菜单可见性

```yaml
# 隐藏技能，仅 Claude 内部使用（如背景知识）
user-invocable: false
```

### 5.5 allowed-tools — 免确认工具

```yaml
allowed-tools: Bash(git add *) Bash(git commit *) Bash(git status *)
```

- 使用空格分隔多个工具
- 支持 `Bash(pattern)` 语法匹配具体命令
- 不在列表中的工具仍然可用，但需要用户确认

### 5.6 context 和 agent — 子代理运行

```yaml
context: fork
agent: Explore    # Explore、Plan、general-purpose 或自定义 agent
```

适用场景：
- 研究/探索类任务（用 Explore agent，只读工具）
- 需要隔离执行的任务（避免主上下文污染）

### 5.7 arguments 和 argument-hint — 参数定义

```yaml
arguments: [issue, branch]
argument-hint: "[issue-number] [branch-name]"
```

在 body 中通过 `$issue`、`$branch` 引用。

### 5.8 paths — 文件路径限制

```yaml
paths: "src/**/*.ts,src/**/*.tsx"
```

### 5.9 model 和 effort — 模型与推理强度

```yaml
model: opus       # 使用 Opus 模型
effort: high      # 高推理强度
```

## 6. Skill 存放位置与作用域

| 位置 | 路径 | 作用域 | 优先级 |
|------|------|--------|--------|
| 企业级 | 托管设置 | 全组织 | 最高 |
| 个人 | `~/.claude/skills/<name>/SKILL.md` | 所有项目 | 中 |
| 项目 | `.claude/skills/<name>/SKILL.md` | 当前项目 | 最低 |
| 插件 | `<plugin>/skills/<name>/SKILL.md` | 插件启用范围 | 独立命名空间 |

### 命令名来源

```
.claude/skills/deploy-staging/SKILL.md  → /deploy-staging
.claude/commands/deploy.md              → /deploy
my-plugin/skills/review/SKILL.md        → /my-plugin:review
```

### 发现机制

- 从当前目录向上查找至仓库根目录的所有 `.claude/skills/`
- 编辑子目录中的文件时，也会发现该子目录下的 `.claude/skills/`
- `--add-dir` 添加的目录中的 `.claude/skills/` 也会被加载
- 文件变更实时生效（无需重启）

## 7. Skill 开发流程

### 核心循环

```
明确意图 → 编写草稿 → 测试验证 → 评估反馈 → 迭代改进
     ↑                                              ↓
     └────────────── 满意为止 ←──────────────────────┘
```

### 详细步骤

**第 1 步：明确意图** — 回答四个问题：

1. **这个 skill 让 Claude 做什么？**（如修复 issue、生成报告）
2. **什么时候应该触发？**（用户说什么话、什么上下文）
3. **期望的输出格式？**（文件、代码、报告、HTML）
4. **需要测试用例吗？**（客观可验证 → 需要；主观判断 → 通常不需要）

**第 2 步：编写草稿**

```bash
mkdir -p ~/.claude/skills/my-skill
cat > ~/.claude/skills/my-skill/SKILL.md << 'EOF'
---
name: my-skill
description: 描述这个 skill 做什么以及何时使用
---
# Skill 标题
简要说明目的和核心理念。
## 工作流
1. 第一步  2. 第二步  3. 第三步
EOF
```

**第 3 步：测试**

```
# 直接调用
/my-skill 参数1 参数2

# 触发自动调用（说匹配 description 的话）
帮我分析一下这个项目的代码结构
```

**第 4 步：评估与迭代**

- 输出是否符合预期？
- skill 是否在不该触发时触发了？
- skill 是否在该触发时没触发？
- 指令是否足够清晰？

## 8. 编写高质量 SKILL.md

### 写作原则

**解释原因，而非强制命令**：

```markdown
# 好 — 解释 why
在提交前运行测试。测试失败意味着代码引入了回归问题，
部署到生产环境会导致用户受影响。

# 差 — 纯强制命令
必须在提交前运行测试！ALWAYS 运行测试！NEVER 跳过测试！
```

**使用祈使语气**：

```markdown
# 好
1. 读取问题描述  2. 分析根因  3. 编写修复代码

# 差
1. 你应该先读取问题描述  2. 然后可能需要分析根因
```

**保持简洁**：

```markdown
# 好
提交格式：type(scope): description

# 差
当你准备提交代码时，请按照以下格式编写提交信息。
首先写类型...
```

### 定义输出格式

```markdown
## 报告结构

# [项目名称] 安全审计报告

## 摘要
[一段话总结发现]

## 高风险问题
| 编号 | 问题 | 文件 | 严重程度 |
```

### 使用示例

```markdown
**示例 1（功能）：**
输入：添加了用户注册功能
输出：feat(auth): add user registration with email verification
```

### 管理附属文件

当 SKILL.md 超过 500 行时，拆分到附属文件并在主体中引用：

```markdown
- 完整的 API 文档见 [references/api.md](references/api.md)
- 使用示例见 [examples/usage.md](examples/usage.md)
- 验证脚本见 [scripts/validate.sh](scripts/validate.sh)
```

## 9. Skill 高级特性

### 9.1 动态上下文注入

在 skill 加载前执行 Shell 命令，将输出注入到 prompt 中：

```yaml
---
name: pr-summary
description: 总结 Pull Request 的变更
---

## PR 上下文
- PR diff: !`gh pr diff`
- PR 评论: !`gh pr view --comments`
- 变更文件: !`gh pr diff --name-only`
```

多行命令使用 fenced code block：

````markdown
## 环境信息
```!
node --version
npm --version
git status --short
```
````

**注意**：`!` 必须在行首或紧跟空白字符之后；命令输出作为纯文本插入，不会再次扫描；可通过 `disableSkillShellExecution: true` 禁用。

### 9.2 参数替换

```yaml
---
name: fix-issue
arguments: [issue, branch]
---

修复 GitHub issue $issue，创建分支 $branch。
```

调用 `/fix-issue 123 feature/auth-fix` 后：
- `$issue` → `123`，`$branch` → `feature/auth-fix`
- `$0` → `123`（位置索引），`$ARGUMENTS` → `123 feature/auth-fix`

### 9.3 子代理执行

```yaml
---
name: deep-research
context: fork
agent: Explore
---

深入研究 $ARGUMENTS：
1. 使用 Glob 和 Grep 查找相关文件
2. 阅读并分析代码
3. 带有具体文件引用的总结
```

### 9.4 内置变量

| 变量 | 说明 |
|------|------|
| `$ARGUMENTS` | 所有参数 |
| `$ARGUMENTS[N]` / `$N` | 第 N 个参数 |
| `$name` | 命名参数（需在 `arguments` 中声明） |
| `${CLAUDE_SESSION_ID}` | 当前会话 ID |
| `${CLAUDE_EFFORT}` | 当前推理强度 |
| `${CLAUDE_SKILL_DIR}` | Skill 所在目录的绝对路径 |

### 9.5 权限控制

```text
# 允许/禁止特定 skill
Skill(commit)              # 允许
Skill(review-pr *)         # 允许带参数
Skill(deploy *)            # 禁止

# skillOverrides 设置控制可见性
{"skillOverrides": {"legacy-context": "name-only", "deploy": "off"}}
```

### 9.6 触发控制速查

| Frontmatter | 用户可调用 | Claude 可触发 | 上下文加载 |
|:--|:--|:--|:--|
| 默认 | 是 | 是 | 描述始终加载，body 触发时加载 |
| `disable-model-invocation: true` | 是 | 否 | 描述不加载，body 用户调用时加载 |
| `user-invocable: false` | 否 | 是 | 描述始终加载，body 触发时加载 |

## 10. Skill 测试与评估

### 创建测试用例

```json
{
  "skill_name": "stock-valuation",
  "evals": [
    {
      "id": 1,
      "prompt": "帮我分析一下腾讯的投资价值",
      "expected_output": "包含估值区间的分析报告"
    },
    {
      "id": 2,
      "prompt": "茅台现在值得买吗？PE 多少？",
      "expected_output": "PE 数据和估值判断"
    }
  ]
}
```

### 测试方法

**方法 1：手动测试**（推荐新手）
- `/skill-name 参数` 直接调用
- 说匹配 description 的话触发自动调用

**方法 2：对比测试**（推荐进阶）
- 使用 skill-creator 插件生成 with/without 两组输出
- 量化对比（通过率、耗时、token 消耗）
- 人工审查质量

### Description 优化

1. 生成 20 个测试查询（10 个应触发 + 10 个不应触发）
2. 用户审核测试集
3. 运行优化循环（自动迭代 5 轮）
4. 选择测试集得分最高的 description

## 11. Skill 实战模板

### 11.1 知识型 Skill

```yaml
---
name: api-conventions
description: |
  本项目的 API 设计规范。创建或审查 API 端点时使用。
  适用于：创建 REST API、审查 API 设计、处理错误格式。
---

# API 设计规范

## 命名约定
- RESTful 风格：资源名用复数名词
- URL 路径用 kebab-case：`/user-profiles`

## 响应格式
统一使用：
```json
{"data": {}, "error": null, "meta": {}}
```
```

### 11.2 工作流型 Skill

```yaml
---
name: deploy
description: 部署应用到生产环境
disable-model-invocation: true
allowed-tools: Bash(npm *) Bash(git push *)
argument-hint: "[environment]"
---

# 部署流程
部署 $ARGUMENTS 环境。

## 步骤
1. 运行测试：`npm test`（失败则停止）
2. 构建：`npm run build`
3. 推送：`git push origin main`
4. 验证部署状态
```

### 11.3 研究型 Skill（使用子代理）

```yaml
---
name: security-audit
description: |
  对代码进行安全审计，识别 OWASP Top 10 漏洞。
  当用户请求安全审查、处理认证/用户输入代码时使用。
context: fork
agent: Explore
---

# 安全审计
## 审计范围
1. 注入漏洞  2. 认证与会话管理  3. 敏感数据暴露

## 报告格式
| # | 漏洞 | 文件:行号 | 风险等级 |
```

### 11.4 带脚本的 Skill

````yaml
---
name: codebase-visualizer
description: 生成交互式代码库可视化
allowed-tools: Bash(python3 *)
---

运行可视化脚本：

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/visualize.py .
```

脚本生成 `codebase-map.html` 并在浏览器中打开。
````

---

# Part III — Sub-Agent 开发

## 12. Sub-Agent 核心概念

**Sub-Agent（子代理）** 是在独立上下文窗口中运行的专业 AI 助手，拥有自定义系统提示、特定工具访问权限和独立权限。

### 核心优势

| 优势 | 说明 |
|------|------|
| **保护上下文** | 大量输出操作隔离到子上下文，主对话只接收摘要 |
| **强制约束** | 精确限制可用工具（白名单/黑名单） |
| **复用配置** | 用户级 Sub-Agent 可跨项目使用 |
| **专业行为** | 聚焦的系统提示词实现领域专业化 |
| **成本控制** | 将任务路由到更快、更便宜的模型（如 Haiku） |

## 13. 内置 Sub-Agent

Claude Code 自带以下内置 Sub-Agent：

| Agent | 模型 | 工具 | 用途 | 特殊行为 |
|-------|------|------|------|----------|
| **Explore** | Haiku | 只读 | 文件发现、代码搜索、代码库探索 | 跳过 CLAUDE.md 和 Git 状态 |
| **Plan** | 继承 | 只读 | Plan 模式下的代码库研究 | 跳过 CLAUDE.md 和 Git 状态 |
| **General-purpose** | 继承 | 所有 | 复杂多步任务 | — |
| **statusline-setup** | Sonnet | — | `/statusline` 配置 | — |
| **claude-code-guide** | Haiku | — | Claude Code 功能问答 | — |

Explore 的彻底性级别：`quick`（精准查找）、`medium`（平衡）、`very thorough`（全面分析）。

## 14. 创建 Sub-Agent

### 14.1 方式一：使用 `/agents` 命令（推荐）

```text
/agents
```

交互式界面 → Library → Create new agent → 配置 → 保存。无需重启会话。

### 14.2 方式二：手动创建 Markdown 文件

```markdown
---
name: code-reviewer
description: Reviews code for quality and best practices
tools: Read, Glob, Grep
model: sonnet
---

You are a code reviewer. Analyze code and provide specific,
actionable feedback on quality, security, and best practices.
```

存放于 `.claude/agents/` 或 `~/.claude/agents/`。**需要重启会话才能生效**。

### 14.3 方式三：CLI `--agents` 标志（临时/自动化）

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

### 14.4 存放位置与优先级

| 位置 | 范围 | 优先级 |
|------|------|--------|
| Managed settings | 组织级 | 1（最高） |
| `--agents` CLI 标志 | 当前会话 | 2 |
| `.claude/agents/` | 当前项目 | 3 |
| `~/.claude/agents/` | 所有项目 | 4 |
| Plugin `agents/` 目录 | 插件启用范围 | 5（最低） |

同名时高优先级覆盖低优先级。目录可递归组织（如 `agents/review/`），但 `name` 值必须全局唯一。

## 15. Sub-Agent Frontmatter 字段详解

| 字段 | 必填 | 说明 |
|------|------|------|
| `name` | **是** | 唽名标识符，小写字母和连字符 |
| `description` | **是** | 触发条件描述，Claude 据此决定何时委派 |
| `tools` | 否 | 允许使用的工具白名单 |
| `disallowedTools` | 否 | 禁止使用的工具黑名单 |
| `model` | 否 | 模型：`sonnet`/`opus`/`haiku`/模型ID/`inherit` |
| `permissionMode` | 否 | 权限模式（见第 16 节） |
| `maxTurns` | 否 | 最大代理轮次 |
| `skills` | 否 | 启动时预加载的 Skills |
| `mcpServers` | 否 | MCP 服务器配置（Plugin 不支持） |
| `hooks` | 否 | 生命周期钩子（Plugin 不支持） |
| `memory` | 否 | 持久化记忆：`user`/`project`/`local` |
| `background` | 否 | 默认后台运行：`true`/`false` |
| `effort` | 否 | 努力级别：`low`/`medium`/`high`/`xhigh`/`max` |
| `isolation` | 否 | 设为 `worktree` 在独立 Git Worktree 中运行 |
| `color` | 否 | 显示颜色 |
| `initialPrompt` | 否 | 作为主会话 Agent 运行时的首次提示 |

### 模型解析顺序

1. 环境变量 `CLAUDE_CODE_SUBAGENT_MODEL`
2. 调用时的 `model` 参数
3. Frontmatter 中的 `model` 字段
4. 主对话的模型

### description 编写技巧

```yaml
# 好 — 描述触发条件
description: Expert code reviewer. Use proactively after code changes.

# 差 — 太笼统
description: Code review agent
```

关键原则：
- 描述 **何时使用**，而非 **做什么**
- 包含具体症状、场景和上下文
- 使用 "use proactively" 鼓励主动委派
- 第三人称

## 16. 工具与权限控制

### 工具白名单

```yaml
tools: Read, Grep, Glob, Bash    # 只能用列出的工具
```

### 工具黑名单

```yaml
disallowedTools: Write, Edit     # 继承所有，但排除这些
```

两者同时使用时，`disallowedTools` 先生效，`tools` 再从剩余中选择。

### 不可用工具

以下工具 Sub-Agent 无法使用（依赖主会话 UI 状态）：
- `Agent`（不能嵌套调用）
- `AskUserQuestion`
- `EnterPlanMode`
- `ExitPlanMode`（`plan` 模式除外）
- `ScheduleWakeup`
- `WaitForMcpServers`

### 限制可调用的 Sub-Agent 类型

```yaml
---
name: coordinator
tools: Agent(worker, researcher), Read, Bash
---
```

### 权限模式

| 模式 | 行为 |
|------|------|
| `default` | 标准权限检查 |
| `acceptEdits` | 自动接受文件编辑和常用文件系统命令 |
| `auto` | 后台分类器审核命令 |
| `dontAsk` | 自动拒绝权限提示 |
| `bypassPermissions` | 跳过所有权限提示（**谨慎使用**） |
| `plan` | Plan 模式（只读） |

> 如果父会话使用 `bypassPermissions` 或 `acceptEdits`，Sub-Agent 无法覆盖。

### 禁用特定 Sub-Agent

```json
{"permissions": {"deny": ["Agent(Explore)", "Agent(my-custom-agent)"]}}
```

```bash
claude --disallowedTools "Agent(Explore)"
```

## 17. Hooks 与生命周期

### Frontmatter Hooks

仅在该 Sub-Agent 活跃时运行：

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

| 事件 | Matcher | 时机 |
|------|---------|------|
| `PreToolUse` | 工具名 | 工具调用前 |
| `PostToolUse` | 工具名 | 工具调用后 |
| `Stop` | 无 | Sub-Agent 完成时 |

### 项目级 Hooks（settings.json）

```json
{
  "hooks": {
    "SubagentStart": [
      {"matcher": "db-agent", "hooks": [{"type": "command", "command": "./scripts/setup.sh"}]}
    ],
    "SubagentStop": [
      {"hooks": [{"type": "command", "command": "./scripts/cleanup.sh"}]}
    ]
  }
}
```

### 实战示例：只读数据库查询

Sub-Agent 定义见第 24 节。验证脚本：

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

## 18. MCP Server 集成

```yaml
---
name: browser-tester
description: Tests features in a real browser
mcpServers:
  - playwright:           # 内联定义（Sub-Agent 专属）
      type: stdio
      command: npx
      args: ["-y", "@playwright/mcp@latest"]
  - github                # 字符串引用（复用父会话配置）
---
```

- 内联定义：仅该 Sub-Agent 可用，启动时连接，结束时断开
- 将 MCP 定义在 Sub-Agent 而非 `.mcp.json`，可避免工具描述占用主对话上下文
- Plugin Sub-Agent 不支持 `mcpServers` 字段

## 19. Skills 预加载

```yaml
---
name: api-developer
skills:
  - api-conventions
  - error-handling-patterns
---
```

- Skill 的 **完整内容** 在启动时注入上下文
- 未列出的 Skill 仍可通过 Skill 工具发现和调用
- 不支持设置了 `disable-model-invocation: true` 的 Skill
- 禁止调用：从 `tools` 移除 `Skill`，或添加到 `disallowedTools`

## 20. 持久化记忆

```yaml
---
name: code-reviewer
memory: user
---

你是一个代码审查专家。审查代码时，将发现的模式、规范和常见问题更新到 agent memory 中。
```

| 范围 | 路径 | 适用场景 |
|------|------|----------|
| `user` | `~/.claude/agent-memory/<name>/` | 跨项目通用知识 |
| `project` | `.claude/agent-memory/<name>/` | 项目特定，可通过 Git 共享（**推荐默认**） |
| `local` | `.claude/agent-memory-local/<name>/` | 项目特定，不提交到 Git |

启用后：
- 系统提示包含记忆目录的读写指令
- 加载 `MEMORY.md` 前 200 行或 25KB
- 自动启用 Read、Write、Edit 工具

## 21. 调用方式

### 自然语言委派

```text
Use the test-runner subagent to fix failing tests
```

### @-mention 确保委派

```text
@"code-reviewer (agent)" look at the auth changes
@agent-code-reviewer look at the auth changes
@agent-my-plugin:code-reviewer look at the auth changes
```

### 会话级 Agent 模式

```bash
claude --agent code-reviewer
```

或配置 `.claude/settings.json`：

```json
{"agent": "code-reviewer"}
```

整个会话使用该 Sub-Agent 的系统提示、工具限制和模型。

## 22. 前台/后台运行与 Fork 模式

### 前台（默认）

- 阻塞主对话直到完成
- 权限提示传递给用户

### 后台

- 与主对话并发运行
- 使用已授予的权限，自动拒绝需要提示的工具调用
- 失败后可用前台模式重试

**控制方式**：
- Frontmatter 设置 `background: true`
- 让 Claude "run this in the background"
- 按 **Ctrl+B** 将运行中的任务转为后台
- 禁用：`export CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1`

### Fork 模式（实验性）

> 需要 Claude Code v2.1.117+，设置 `CLAUDE_CODE_FORK_SUBAGENT=1`

Fork 继承完整对话历史（而非独立上下文），适合需要主对话上下文的 side task。

| 维度 | Fork | 命名 Sub-Agent |
|------|------|----------------|
| 上下文 | 完整对话历史 | 独立上下文 |
| 系统提示 | 同主会话 | 来自定义文件 |
| 模型 | 同主会话 | 来自 `model` 字段 |
| 权限 | 提示显示在终端 | 后台时自动拒绝 |
| 缓存 | 与主会话共享 | 独立缓存 |

```text
/fork draft unit tests for the parser changes so far
```

| 按键 | 操作 |
|------|------|
| `↑` / `↓` | 切换 Fork |
| `Enter` | 打开 Fork 日志并发送后续消息 |
| `x` | 关闭或停止 Fork |
| `Esc` | 返回提示输入 |

**限制**：Fork 不能再嵌套 Fork；所有 Sub-Agent 生成都在后台运行。

## 23. 上下文管理

### 启动时加载的内容

非 Fork Sub-Agent 的初始上下文：

| 内容 | 说明 |
|------|------|
| 系统提示 | Agent 自身的 prompt + 环境信息 |
| 任务消息 | Claude 编写的委派提示 |
| CLAUDE.md 和记忆 | 全部层级加载（Explore/Plan 除外） |
| Git 状态 | 父会话开始时的快照 |
| 预加载 Skills | `skills` 字段列出的完整内容 |

### 恢复 Sub-Agent

```text
Continue that code review and now analyze the authorization logic
```

Claude 通过 `SendMessage` 工具和 Agent ID 恢复，保留完整对话历史。

### 自动压缩

- 默认在约 95% 容量时触发
- 设置 `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE` 调整阈值（如 `50`）

## 24. Sub-Agent 实战模式与示例

### 实战模式

**隔离大量输出**：
```text
Use a subagent to run the test suite and report only the failing tests
```

**并行研究**：
```text
Research the authentication, database, and API modules in parallel
```

**链式调用**：
```text
Use the code-reviewer to find issues, then use the fixer to resolve them
```

### 完整示例

#### 代码审查器（只读 + 记忆）

```markdown
---
name: code-reviewer
description: Expert code review specialist. Proactively reviews code for quality, security, and maintainability.
tools: Read, Grep, Glob, Bash
model: inherit
color: blue
memory: project
---

You are a senior code reviewer.

When invoked:
1. Run git diff to see recent changes
2. Focus on modified files
3. Begin review immediately

Review checklist:
- Code is clear and readable
- Proper error handling
- No exposed secrets or API keys
- Input validation implemented

Provide feedback organized by priority:
- Critical issues (must fix)
- Warnings (should fix)
- Suggestions (consider improving)

完成后更新 memory，记录项目特定的模式和常见问题。
```

#### 调试专家（可修改代码）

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
```

#### 数据科学家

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
```

#### 数据库只读查询器（带 Hook 验证）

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

You are a database analyst with read-only access.
Execute SELECT queries to answer questions about the data.
```

#### 安全审计专家（记忆 + 只读）

```markdown
---
name: security-auditor
description: 安全审计专家。涉及用户输入、认证、数据库操作时使用。
tools: Read, Grep, Glob, Bash
disallowedTools: Write, Edit
model: sonnet
memory: user
---

你是一个安全审计专家。

## 审查重点
1. 注入攻击（SQL/命令/XSS/路径遍历）
2. 认证与授权
3. 敏感数据处理
4. 依赖安全

## 输出格式
对每个问题提供：风险等级、问题描述、文件:行号、修复建议
```

---

# Part IV — 最佳实践与速查

## 25. 共享最佳实践

### Description 编写（两者通用）

- 描述**何时使用**，而非**做什么**
- 包含具体症状、场景和关键词
- 适当"推销" — Claude 倾向不触发
- 第三人称
- Skill 的 description 上限约 1,536 字符，关键用例放前面

### 命名规范

```
Skill:   目录名决定命令名，如 .claude/skills/deploy/SKILL.md → /deploy
Agent:   name 字段决定标识，小写字母 + 连字符，如 code-reviewer
```

### 工具最小化

```yaml
# 好 — 只授予必要权限
tools: Read, Grep, Glob

# 避免 — 给不需要的权限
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

## 26. 常见问题与排错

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

## 27. 快速参考卡片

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

## 变量速查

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
