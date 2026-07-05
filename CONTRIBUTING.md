# CONTRIBUTING

本仓库的贡献规约。所有改动 PR 都应遵守以下约定，不符合的应被打回。

---

## 一、目录边界（强约束）

仓库只允许以下几类顶层目录：

| 目录 | 用途 | 谁来看 |
|------|------|--------|
| `guides/<mechanism>/` | 五大扩展机制的开发指南 | 读者（开发者） |
| `topics/<topic-slug>.md` | 跨机制的横向主题 | 读者（开发者） |
| `references/` | 全局速查、对比、概览 | 读者（开发者） |
| `assets/<name>/` | 可安装/可分发的资产（如真实 skill） | 读者 + Claude Code |
| `.agents/` | 给 agent 自己看的工作流约定 | Agent |
| `.scratch/` | WIP 工作目录 + 历史归档 | 不入仓 |
| `.claude/` | Claude Code 本地配置（settings.local.json 等） | Claude Code |

**禁止**：

- 顶层再出现 `docs/`、`guides_tmp/`、散落的 `xxx-guide.md`
- 把横向主题塞进 `guides/`（如 A2A 协议不属于任何单一机制）
- 把元文档（agent 工作流）放在 `guides/` 或 `topics/`
- 把可安装资产（真实 skill）放在 `guides/<mechanism>/` 下——会和"讲这个机制的文档"混在一起

---

## 二、文件命名（强约束）

### 机制开发指南

```
guides/<mechanism>/development-guide.md
```

机制目录名（单数 + 连字符）：`skills` / `sub-agents` / `output-styles` / `mcp` / `sdk`。

文件名后缀只能是以下三种之一：

- `*-guide.md`：开发指南（必带后缀）
- `*-cheatsheet.md`：速查表（如 `sdk/api-cheatsheet.md`）
- `SKILL.md`：可安装 skill 资产（仅 `assets/` 下使用）

### 横向主题

```
topics/<topic-slug>.md
```

`topic-slug` 是语义化短横线串，禁止以 `claude-` / `anthropic-` / `agent-` 开头——这些都是仓库默认域名前缀，加上去纯属冗余。

### 元文档

```
.agents/<topic-slug>.md
```

同样语义化短横线串，禁止与 `topics/` 出现同名文件（角色必须互斥）。

---

## 三、内容约定（强约束）

### 文档骨架

每份机制开发指南必须满足：

1. **开头有 TOC**（`## 目录` 紧跟在 `# 标题` 之后）
2. **统一章节编号**：单层数字（`## 1.`、`## 2.`），全文共用一套
3. **代码块带语言标签**：禁止裸 ```` ``` ```` 必须 ` ```python ` / ` ```yaml ` / ` ```bash `
4. **跨文档引用用相对路径**：`./xxx.md` 或 `../skills/development-guide.md`

### 写作风格

- 解释 **why**，不要命令式强加
- 中文为主，技术术语保留英文（`Skill` / `Sub-Agent` / `MCP` / `frontmatter` 等）
- 禁止 "Common Development Tasks" / "Tips" / "Support" / "FAQ" 这类填充节——要么有具体内容，要么不写
- 表格优于长段落列表；图（Mermaid）优于文字描述

### 不写的内容

- 不写 README 风格的"这是什么项目"——README 已经覆盖
- 不在机制指南里讲"如何贡献本仓库"——本文档负责
- 不在元文档（`.agents/`）里讲扩展机制——读者和 agent 的关注点必须分离

---

## 四、链接维护（弱约束，但推荐）

README 的目录树和"快速导航表"是手工维护的两处索引。改名/移动文件时：

1. 先用 `git mv`（保留 blame）
2. 用 `grep -r '<旧路径>'` 扫所有内部引用，一次性改掉
3. 更新 README 的目录树与快速导航表
4. 最后跑 `grep -rn 'guides/.*\|topics/.*\|references/.*' README.md CONTRIBUTING.md .agents/` 自检

如果嫌麻烦：维护一份**链接白名单**在本文 §五。

---

## 五、当前已存在的链接白名单

以下链接是 README / 快速导航表引用的"硬路径"，**任何相关改动必须同步更新所有引用方**：

```
README.md
├── guides/skills/development-guide.md
├── guides/sub-agents/development-guide.md
├── guides/output-styles/development-guide.md
├── guides/sdk/development-guide.md
├── guides/sdk/api-cheatsheet.md
├── guides/mcp/development-guide.md
├── references/extension-overview.md
├── references/quick-reference-cards.md
├── topics/agent-protocols.md
├── topics/rag-knowledge-architecture.md
├── topics/slash-commands.md
├── assets/design-review/SKILL.md
├── assets/design-review/README.md
└── assets/design-review/references/*.md
```

---

## 六、归档规则

- 完成的工作目录（PRD + issues）从 `.scratch/<feature>/` 进入 `.scratch/archive-<YYYY-MM-DD>/`
- 归档目录按日期前缀命名，便于按时间线回溯
- 归档内容**永不删除**——知识仓库的价值在可追溯

---

## 七、可执行代码

仓库唯一可运行代码：`guides/sdk/examples/offline-agent/agent.py`。

- Python 编译产物（`__pycache__/`、`*.py[cod]`）必须被 `.gitignore` 忽略
- 看到这些文件以 untracked 状态出现，说明 `.gitignore` 规则缺失，**补规则而不是 `git rm`**

---

## 八、PR / Issue 流程

- PR 必须有标题，能一句话说清楚改了什么
- 文档改动 ≥ 100 行应在 PR 描述里贴"前后对比"或"链接修复记录"
- 跨章节或跨机制的影响，必须在 PR 描述里列出涉及的旧路径

---

> **TL;DR**：目录按角色分（`guides/` / `topics/` / `references/` / `assets/` / `.agents/`），文件按类型命名（`*-guide.md` / `*-cheatsheet.md` / `SKILL.md`），内容按"读者 vs agent"严格分离。任何含糊之处，先看 README 和本文档；还不清就开 issue。