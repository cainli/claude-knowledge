# Claude Code Output Style 开发指南

## 目录

1. [Output style 机制与当前生态](#1-output-style-机制与当前生态)
2. [自定义 output-style](#2-自定义-output-style)
3. [TODO / 未来补充](#3-todo--未来补充)

---

## 1. Output style 机制与当前生态

### 什么是 output style

Output style 是 Claude Code 的一项**输出风格**机制：把一个 markdown 文件的内容附加到 system prompt 之后，从而改变 Claude 的**沟通方式**——它影响 Claude 怎么说话，但不改变 Claude 拥有哪些工具、可以执行哪些动作。

output style 与 Skill 容易混淆，但角色不同：

| 维度 | Output Style | Skill |
|------|--------------|-------|
| 触发方式 | 通过 `/config` 主动选择 | 由 Claude 按 description 自动判断是否加载 |
| 作用范围 | 改变 system prompt 整体 | 按需加载到对话上下文 |
| 适合什么 | 持续的风格偏好（语气、详略、表达模式） | 可复用的工作流 / 知识 |
| 典型文件 | `.claude/output-styles/<name>.md` | `.claude/skills/<name>/SKILL.md` |

### 文件位置（三级作用域）

| 作用域 | 路径 | 谁能看到 |
|--------|------|----------|
| 用户级 | `~/.claude/output-styles/` | 当前用户在所有项目 |
| 项目级 | `<repo-root>/.claude/output-styles/` | 该仓库的所有协作者 |
| 托管策略 | 托管 settings 目录下的 `.claude/output-styles/` | 由组织策略下发 |

项目级与用户级同名时，**项目级优先**。

### 激活方式

1. 启动 Claude Code
2. 运行 `/config`
3. 在 "Output style" 选项中挑选一个 style
4. **重新执行 `/clear`，或等下次 session 启动后生效**

⚠️ 选择 style 后**不会立即**对当前 session 生效——这一点和 Skill 不同，Skill 是触发即加载。

### "内置" 选项的当前状态

Claude Code 的"内置 style"经历了一次迁移。如果你看到过老资料里讲 `default` / `Explanatory` / `Learning` 三种 style，**那套描述已经过时了**。当前生态是这样：

| 选项 | 状态 | 含义 |
|------|------|------|
| **Default**（不选任何 style） | 现行 | 标准的 Claude Code 软件工程助手行为 |
| **`explanatory-output-style` 插件** | 现行 | 来自官方 plugins 仓库；用 `SessionStart` hook 注入"边做边讲"的行为 |
| **`learning-output-style` 插件** | 现行 | 来自官方 plugins 仓库；交互式学习模式 |
| `settings.json` 里的 `outputStyle: "Explanatory"` / `"Learning"` | **已废弃** | 这两个字符串值不再被支持，对应行为改由上面的插件提供 |

> **Deprecation note**：老版本 Claude Code 在 `settings.json` 中提供 `"outputStyle": "Explanatory"` / `"Learning"` 两个枚举值。这套机制已被废弃——对应行为已搬到上面列出的两个插件。`outputStyle` 字段**仍然存在**，但现在只用于按 `name` 引用一个**自定义** style。

官方建议：当 style 涉及"非软件工程"的任务时，**优先用 Sub-Agent 而非 output-style**——Sub-Agent 改写的是它自己的 system prompt，比给主对话挂 style 更干净。

---

## 2. 自定义 output-style

### 文件命名

文件放在 `~/.claude/output-styles/` 或 `<repo-root>/.claude/output-styles/` 下，文件名（不含 `.md` 后缀）默认就是 style 的 `name`。

```
<dir>/.claude/output-styles/
├── concise.md            # name = "concise"
├── diagrams-first.md     # name = "diagrams-first"
└── code-reviewer.md      # name = "code-reviewer"
```

如果文件名不合适，可以在前置元数据（frontmatter）里用 `name` 显式覆盖。

### Frontmatter 字段

经当前 Claude Code 文档验证，**只有以下三个字段**——不要发明其他字段：

| 字段 | 类型 | 必填 | 默认 | 作用 |
|------|------|------|------|------|
| `name` | string | 否 | 取文件名 | 在 `/config` 列表里显示的名字 |
| `description` | string | 否 | 无 | 在 `/config` 里悬停时显示的说明 |
| `keep-coding-instructions` | boolean | 否 | `false` | 见下 |

任何超出这三项的字段都会被忽略——别写。

### `keep-coding-instructions` 的取舍

这个字段决定自定义 style 与 Claude Code **软件工程指令**的合并方式，是自定义 style 里**最容易踩坑**的开关：

| 取值 | 行为 | 适用场景 |
|------|------|----------|
| `false`（默认） | 自定义 style **整体替换**软件工程指令 | Claude 不再以"写代码"为主业时——设计评审、需求分析、纯教学 |
| `true` | 自定义 style **叠加在**软件工程指令**之上** | 改变**怎么说**（更简洁、更多图、加引用），但**写什么**保持不变 |

经验法则：

- 你在改"语气 / 详略 / 表达模式" → `true`
- 你在改"任务类型本身"（从写代码变成做设计评审） → `false`
- 不确定 → `true`（更安全，因为它至少保留了基础能力）

### 一个最小例子

下面的 style 让 Claude 写代码时**先画 Mermaid 图再说**，但仍保留所有写代码的能力——典型 `keep-coding-instructions: true` 的用法。

文件位置：`<repo-root>/.claude/output-styles/diagrams-first.md`

```markdown
---
name: Diagrams first
description: 解释代码 / 架构 / 数据流时，先用 Mermaid 图打底
keep-coding-instructions: true
---

When explaining code, architecture, or data flow, start with a
Mermaid diagram showing the structure, then explain in prose.

## Diagram conventions

- Use `flowchart TD` for control flow
- Use `sequenceDiagram` for request paths
- Keep diagrams under 15 nodes
- If a diagram needs more than 15 nodes, split it into multiple
  diagrams
```

使用步骤：

1. 把上面这段存到 `.claude/output-styles/diagrams-first.md`
2. 启动 Claude Code，运行 `/config` → Output style → 选 "Diagrams first"
3. 跑 `/clear` 让 style 生效
4. 下次让 Claude 解释一段代码，它会先画 Mermaid 图再讲

---

## 3. TODO / 未来补充

> **本节是占位区**——明确列出本文档**有意未覆盖**的话题，方便读者判断"我需要的信息是否在别处"。

以下话题暂未写进本文档，需要时再补：

- **与 Hook 的关系**：`SessionStart` hook 与 output-style 在"修改 system prompt"这一动作上重叠，二者的边界、互斥规则、是否可同时使用，文档中尚未涉及。
- **通过 Agent SDK 程序化创建 / 加载**：本文档只覆盖人写文件 + `/config` 选择的路径；编程方式（TypeScript / Python SDK）尚未涉及。
- **从旧 `outputStyle: "Explanatory"` 迁移的 cookbook**：如果你维护的项目里还有这个旧配置，本文未给出升级步骤。
- **Monorepo 下的项目级 vs 用户级 style 组织约定**：多人协作时 style 放在项目级还是用户级，目前没有约定，建议未来单独讨论。

如果你需要以上任何一项，请开一个新的 issue（按 `.scratch/<feature>/issues/NN-...md` 流程），不要直接补进本文档——本文档的范围以 PRD 为准。
