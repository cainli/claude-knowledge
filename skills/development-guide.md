# Claude Code Skill 完整开发指南

## 目录

1. [概述](#1-概述)
2. [Skill 架构](#2-skill-架构)
3. [Frontmatter 字段详解](#3-frontmatter-字段详解)
4. [Skill 存放位置与作用域](#4-skill-存放位置与作用域)
5. [开发流程](#5-开发流程)
6. [编写高质量 SKILL.md](#6-编写高质量-skillmd)
7. [高级特性](#7-高级特性)
8. [测试与评估](#8-测试与评估)
9. [实战模板](#9-实战模板)
10. [常见问题与最佳实践](#10-常见问题与最佳实践)

---

## 1. 概述

### 什么是 Skill？

Skill 是 Claude Code 的扩展机制。通过一个 `SKILL.md` 文件，你可以将特定的指令、工作流、领域知识注入到 Claude 的能力中。Skill 在被触发时加载到对话上下文，引导 Claude 按照预定义的方式工作。

### Skill 的三种类型

| 类型 | 特点 | 示例 |
|------|------|------|
| **知识型** | 提供领域知识、约定、模式 | API 设计规范、代码风格指南 |
| **任务型** | 提供分步骤的工作流 | 部署流程、Bug 修复流程 |
| **混合型** | 知识 + 工作流结合 | TDD 流程 + 测试最佳实践 |

### 何时应该创建 Skill？

- 你反复向 Claude 粘贴相同的指令
- CLAUDE.md 中的某个部分已经从"事实描述"变成了"操作流程"
- 需要给 Claude 添加某个垂直领域的专业知识
- 需要可复用的、标准化的工作流

---

## 2. Skill 架构

### 目录结构

```
my-skill/
├── SKILL.md           # 主文件（必须）
├── references/        # 参考文档（按需加载）
│   ├── api-spec.md    # API 详细文档
│   └── patterns.md    # 设计模式参考
├── scripts/           # 可执行脚本
│   ├── validate.sh    # 验证脚本
│   └── generate.py    # 生成脚本
├── examples/          # 示例文件
│   └── sample.md      # 输出示例
├── templates/         # 模板文件
│   └── report.md      # 报告模板
└── assets/            # 静态资源
    └── schema.json    # JSON Schema
```

### 三级加载系统

Skill 采用渐进式加载策略，控制上下文消耗：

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
name: my-skill-name              # 显示名称
description: 技能描述，说明何时触发  # 触发依据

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

---

## 3. Frontmatter 字段详解

### 3.1 name — 显示名称

```yaml
name: my-skill
```

- 仅用于显示，不影响调用命令
- 调用命令由**目录名**决定（如 `.claude/skills/deploy/SKILL.md` → `/deploy`）
- 例外：插件根目录的 `SKILL.md`，`name` 决定命令名

### 3.2 description — 描述（最重要的字段）

description 是 Claude 判断是否触发 skill 的**主要依据**。写好 description 是 skill 成功的关键。

```yaml
# 好的 description（具体、包含触发场景）
description: |
  分析股票估值，支持港股和A股。使用多因子模型（PE/PB/ROE/DCF）计算估值区间。
  当用户提到以下需求时使用此技能：
  - 分析某只股票的投资价值
  - 查询股票估值或财务数据
  - 比较多只股票的估值水平
  - 输入股票名称（如"腾讯"、"茅台"）或代码

# 差的 description（模糊、缺乏触发场景）
description: 股票分析工具
```

**写作要点：**
- 把关键用例放在最前面（description + when_to_use 合计截断在 1,536 字符）
- 包含用户可能说的关键词和短语
- 说明 skill 能做什么，以及在什么上下文中使用
- 稍微"推销"一点 — Claude 倾向于不触发 skill，所以描述要主动一些

### 3.3 disable-model-invocation — 控制自动触发

```yaml
# 仅用户手动 /deploy 时才触发（适合有副作用的操作）
disable-model-invocation: true
```

适用场景：部署、提交、发送消息等有副作用的操作。

### 3.4 user-invocable — 控制菜单可见性

```yaml
# 隐藏技能，仅 Claude 内部使用（如背景知识）
user-invocable: false
```

适用场景：遗留系统背景知识、内部约定等不需要用户直接调用的内容。

### 3.5 allowed-tools — 免确认工具

```yaml
# 允许在 skill 激活时免确认使用这些工具
allowed-tools: Bash(git add *) Bash(git commit *) Bash(git status *)
```

- 使用空格分隔多个工具
- 支持 `Bash(pattern)` 语法匹配具体命令
- 不在列表中的工具仍然可用，但需要用户确认

### 3.6 context 和 agent — 子代理运行

```yaml
# 在隔离的子代理中运行（无对话历史）
context: fork
agent: Explore    # 可选：Explore、Plan、general-purpose 或自定义 agent
```

适用场景：
- 研究/探索类任务（用 Explore agent，只读工具）
- 需要隔离执行的任务（避免主上下文污染）
- 长时间运行的分析任务

### 3.7 arguments 和 argument-hint — 参数定义

```yaml
# 定义命名参数
arguments: [issue, branch]

# 菜单中的参数提示
argument-hint: "[issue-number] [branch-name]"
```

在 body 中通过 `$issue`、`$branch` 引用。

### 3.8 paths — 文件路径限制

```yaml
# 仅在匹配这些文件模式时自动触发
paths: "src/**/*.ts,src/**/*.tsx"
```

### 3.9 model 和 effort — 模型与推理强度

```yaml
model: opus       # 使用 Opus 模型
effort: high      # 高推理强度
```

---

## 4. Skill 存放位置与作用域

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

---

## 5. 开发流程

### 5.1 核心循环

```
明确意图 → 编写草稿 → 测试验证 → 评估反馈 → 迭代改进
     ↑                                              ↓
     └────────────── 满意为止 ←──────────────────────┘
```

### 5.2 详细步骤

#### 第 1 步：明确意图

回答这四个问题：

1. **这个 skill 让 Claude 做什么？**
   - 例如：修复 GitHub issue、生成报告、调试代码

2. **什么时候应该触发？**
   - 用户说什么话时触发？
   - 在什么上下文中触发？

3. **期望的输出格式是什么？**
   - 文件？代码？报告？交互式 HTML？

4. **需要测试用例吗？**
   - 客观可验证的输出（文件转换、代码生成）→ 需要
   - 主观判断的输出（写作风格、设计）→ 通常不需要

#### 第 2 步：编写草稿

```bash
# 创建 skill 目录
mkdir -p ~/.claude/skills/my-skill

# 编写 SKILL.md
cat > ~/.claude/skills/my-skill/SKILL.md << 'EOF'
---
name: my-skill
description: 描述这个 skill 做什么以及何时使用
---

# Skill 标题

简要说明 skill 的目的和核心理念。

## 工作流

1. 第一步：做什么
2. 第二步：做什么
3. 第三步：做什么

## 输出格式

期望的输出格式和示例。
EOF
```

#### 第 3 步：测试

```bash
# 进入任意项目目录
cd ~/my-project

# 启动 Claude Code
claude

# 测试方式 1：直接调用
/my-skill 参数1 参数2

# 测试方式 2：触发自动调用（说一些匹配 description 的话）
帮我分析一下这个项目的代码结构
```

#### 第 4 步：评估与迭代

根据 Claude 的输出：
- 输出是否符合预期？
- skill 是否在不该触发时触发了？
- skill 是否在该触发时没触发？
- 指令是否足够清晰？

---

## 6. 编写高质量 SKILL.md

### 6.1 写作原则

#### 解释原因，而非强制命令

```markdown
# 好的做法 — 解释 why
在提交前运行测试。测试失败意味着代码引入了回归问题，
部署到生产环境会导致用户受影响。

# 不好的做法 — 纯强制命令
必须在提交前运行测试！ALWAYS 运行测试！NEVER 跳过测试！
```

#### 使用祈使语气

```markdown
# 好的做法
1. 读取问题描述
2. 分析根因
3. 编写修复代码

# 不好的做法
1. 你应该先读取问题描述
2. 然后可能需要分析根因
3. 最后考虑编写修复代码
```

#### 保持简洁

```markdown
# 好的做法
提交格式：type(scope): description

# 不好的做法
当你准备提交代码时，请按照以下格式编写提交信息。
首先写类型（feat/fix/refactor），然后是作用域括号，
冒号后跟简短描述...
```

### 6.2 定义输出格式

使用模板确保输出一致性：

```markdown
## 报告结构

严格使用以下模板：

# [项目名称] 安全审计报告

## 摘要
[一段话总结发现]

## 高风险问题
| 编号 | 问题 | 文件 | 严重程度 |
|------|------|------|----------|

## 建议
1. [最关键的建议]
2. [其次]
```

### 6.3 使用示例

```markdown
## 提交信息格式

**示例 1（功能）：**
输入：添加了用户注册功能
输出：feat(auth): add user registration with email verification

**示例 2（修复）：**
输入：修复了登录页面白屏问题
输出：fix(login): resolve blank screen caused by missing token check
```

### 6.4 管理附属文件

当 SKILL.md 超过 500 行时，应拆分到附属文件：

```markdown
# 在 SKILL.md 中引用

## 详细参考

- 完整的 API 文档见 [references/api.md](references/api.md)
- 使用示例见 [examples/usage.md](examples/usage.md)
- 验证脚本见 [scripts/validate.sh](scripts/validate.sh)
```

---

## 7. 高级特性

### 7.1 动态上下文注入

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

## 任务
总结以上变更...
```

多行命令使用 fenced code block：

```markdown
## 环境信息
```!
node --version
npm --version
git status --short
```
```

**注意：**
- `!` 必须在行首或紧跟空白字符之后
- 命令输出作为纯文本插入，不会再次扫描 `!` 占位符
- 可通过设置 `disableSkillShellExecution: true` 禁用

### 7.2 参数替换

```yaml
---
name: fix-issue
description: 修复 GitHub issue
arguments: [issue, branch]
---

修复 GitHub issue $issue，创建分支 $branch。

# 也可以用位置索引
# $0 = 第一个参数 = issue
# $1 = 第二个参数 = branch
# $ARGUMENTS = 所有参数的原始字符串
```

调用方式：

```
/fix-issue 123 feature/auth-fix
```

替换结果：
- `$issue` → `123`
- `$branch` → `feature/auth-fix`
- `$0` → `123`
- `$ARGUMENTS` → `123 feature/auth-fix`

### 7.3 子代理执行

```yaml
---
name: deep-research
description: 深度研究某个主题
context: fork
agent: Explore
---

深入研究 $ARGUMENTS：

1. 使用 Glob 和 Grep 查找相关文件
2. 阅读并分析代码
3. 带有具体文件引用的总结
```

工作原理：
1. 创建隔离上下文（无对话历史）
2. 子代理以 SKILL.md 内容作为 prompt
3. 使用指定的 agent 类型执行
4. 结果返回主对话

### 7.4 内置变量

| 变量 | 说明 |
|------|------|
| `$ARGUMENTS` | 所有参数 |
| `$ARGUMENTS[N]` | 第 N 个参数 |
| `$N` | `$ARGUMENTS[N]` 的简写 |
| `$name` | 命名参数（需在 `arguments` 中声明） |
| `${CLAUDE_SESSION_ID}` | 当前会话 ID |
| `${CLAUDE_EFFORT}` | 当前推理强度 |
| `${CLAUDE_SKILL_DIR}` | skill 所在目录的绝对路径 |

### 7.5 Hooks 集成

```yaml
---
name: my-skill
hooks:
  after: "echo 'Skill execution completed'"
---

Skill 内容...
```

### 7.6 权限控制

通过 `/permissions` 管理 skill 访问：

```text
# 允许特定 skill
Skill(commit)
Skill(review-pr *)

# 禁止特定 skill
Skill(deploy *)

# 禁止所有 skill
Skill
```

通过 `skillOverrides` 设置控制可见性：

```json
{
  "skillOverrides": {
    "legacy-context": "name-only",
    "deploy": "off"
  }
}
```

---

## 8. 测试与评估

### 8.1 创建测试用例

编写 2-3 个真实用户会说的测试 prompt：

```json
{
  "skill_name": "stock-valuation",
  "evals": [
    {
      "id": 1,
      "prompt": "帮我分析一下腾讯的投资价值",
      "expected_output": "包含估值区间的分析报告",
      "files": []
    },
    {
      "id": 2,
      "prompt": "茅台现在值得买吗？PE 多少？",
      "expected_output": "PE 数据和估值判断",
      "files": []
    }
  ]
}
```

### 8.2 测试方法

#### 方法 1：手动测试（推荐新手）

```
# 直接调用
/stock-valuation 腾讯

# 触发自动调用
帮我分析一下腾讯的估值
```

#### 方法 2：对比测试（推荐进阶）

使用 skill-creator 插件：
1. 生成 with-skill 和 without-skill 两组输出
2. 量化对比（通过率、耗时、token 消耗）
3. 人工审查质量

### 8.3 Description 优化

使用 `scripts.run_loop` 自动优化 description 的触发准确率：

1. 生成 20 个测试查询（10 个应触发 + 10 个不应触发）
2. 用户审核测试集
3. 运行优化循环（自动迭代 5 轮）
4. 选择测试集得分最高的 description

---

## 9. 实战模板

### 9.1 基础知识型 Skill

```yaml
---
name: api-conventions
description: |
  本项目的 API 设计规范。当编写或审查 API 端点时使用。
  适用于以下场景：
  - 创建新的 REST API 端点
  - 审查 API 设计是否符合规范
  - 处理 API 错误格式
  - 设计请求/响应结构
---

# API 设计规范

## 命名约定
- 使用 RESTful 风格：资源名用复数名词
- URL 路径用 kebab-case：`/user-profiles`
- 避免在 URL 中使用动词

## 响应格式
统一使用以下 JSON 结构：
```json
{
  "data": {},
  "error": null,
  "meta": {}
}
```

## 错误处理
所有 API 错误返回标准格式：
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "描述信息",
    "details": []
  }
}
```
```

### 9.2 工作流型 Skill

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

1. **运行测试套件**
   ```bash
   npm test
   ```
   如果测试失败，停止部署并报告失败原因。

2. **构建应用**
   ```bash
   npm run build
   ```

3. **推送代码**
   ```bash
   git push origin main
   ```

4. **验证部署**
   检查部署状态，确认服务正常启动。

## 回滚

如果部署失败，运行：
```bash
git revert HEAD
git push origin main
```
```

### 9.3 研究型 Skill（使用子代理）

```yaml
---
name: security-audit
description: |
  对代码进行安全审计，识别 OWASP Top 10 漏洞。
  当以下情况时使用：
  - 用户请求安全审查
  - 处理认证/授权相关代码
  - 处理用户输入的代码
  - SQL 查询或文件操作代码
context: fork
agent: Explore
---

# 安全审计

对当前项目进行安全审计。

## 审计范围

1. **注入漏洞**（SQL、命令、XSS）
2. **认证与会话管理**
3. **敏感数据暴露**
4. **访问控制缺陷**
5. **安全配置错误**

## 执行步骤

1. 使用 Glob 查找所有源代码文件
2. 使用 Grep 搜索危险模式：
   - `eval(`、`exec(`、`system(`
   - SQL 字符串拼接
   - 未转义的用户输入
3. 逐个文件审查
4. 生成审计报告

## 报告格式

# 安全审计报告

## 高风险
| # | 漏洞 | 文件:行号 | 类型 |
## 中风险
...
## 低风险
...
```

### 9.4 带脚本的 Skill

````yaml
---
name: codebase-visualizer
description: |
  生成交互式代码库可视化。当用户想了解项目结构、
  查看文件分布、识别大文件时使用。
allowed-tools: Bash(python3 *)
---

# 代码库可视化

运行可视化脚本：

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/visualize.py .
```

脚本会在当前目录生成 `codebase-map.html` 并在浏览器中打开。
````

在 `scripts/visualize.py` 中放置实际的 Python 脚本。

---

## 10. 常见问题与最佳实践

### 常见问题

#### Skill 没有触发

1. 检查 description 是否包含用户会自然说的关键词
2. 确认 skill 出现在可用列表中（问 Claude "有哪些 skill？"）
3. 尝试更具体地表达请求以匹配 description
4. 直接用 `/skill-name` 调用

#### Skill 触发太频繁

1. 让 description 更具体，缩小适用范围
2. 添加 `disable-model-invocation: true` 改为手动触发
3. 使用 `paths` 限制文件范围

#### Description 被截断

- description + when_to_use 合计上限 1,536 字符
- 把最关键的用例放在最前面
- 用 `skillOverrides` 将低优先级 skill 设为 `name-only`
- 调整 `skillListingBudgetFraction` 设置增加预算

### 最佳实践

#### DO（推荐）

1. **Description 要具体且"推销"** — Claude 倾向不触发，描述要主动
2. **解释 why** — 告诉模型为什么要这样做，比强制命令更有效
3. **保持简洁** — SKILL.md 控制在 500 行以内，详细内容放附属文件
4. **迭代改进** — 写完初版后测试，根据实际效果调整
5. **包含示例** — 输入/输出示例比文字描述更有效
6. **使用动态注入** — `` !`command` `` 获取实时数据，比静态文本更准确
7. **善用 `${CLAUDE_SKILL_DIR}`** — 确保脚本路径在任何安装位置都能正确解析

#### DON'T（避免）

1. **避免堆砌 MUST/NEVER** — 过多的全大写命令反而让模型困惑
2. **避免过度设计** — 三行重复代码好过一个过早的抽象
3. **避免写冗长的叙述** — Skill 内容常驻上下文，每行都是持续的 token 成本
4. **不要在 SKILL.md 中放大量参考数据** — 移到 references/ 目录
5. **不要创建只有一个场景的 skill** — 思考通用性
6. **不要忽略测试** — 即使是简单的 skill 也应该验证触发和输出

### Skill 生命周期

```
创建 → 测试 → 迭代 → 稳定 → 分享
                          ↓
                    监控触发率
                    收集反馈
                    持续优化
```

Skill 内容在对话中持久存在（直到上下文压缩）。压缩时保留每个 skill 的前 5,000 token，总预算 25,000 token。如果 skill 在压缩后似乎失效，重新调用一次即可恢复完整内容。

---

## 附录 A：触发控制速查表

| Frontmatter | 用户可调用 | Claude 可触发 | 上下文加载 |
|:--|:--|:--|:--|
| 默认 | 是 | 是 | 描述始终加载，body 触发时加载 |
| `disable-model-invocation: true` | 是 | 否 | 描述不加载，body 用户调用时加载 |
| `user-invocable: false` | 否 | 是 | 描述始终加载，body 触发时加载 |

## 附录 B：变量速查表

| 变量 | 说明 | 示例 |
|------|------|------|
| `$ARGUMENTS` | 所有参数 | `/fix 123 urgent` → `123 urgent` |
| `$0`, `$1`... | 第 N 个参数 | `/fix 123 urgent` → `$0`=123, `$1`=urgent |
| `$name` | 命名参数 | `arguments: [id]` → `$id`=123 |
| `${CLAUDE_SESSION_ID}` | 会话 ID | `abc-123-def` |
| `${CLAUDE_EFFORT}` | 推理强度 | `high` |
| `${CLAUDE_SKILL_DIR}` | Skill 目录 | `/Users/x/.claude/skills/my-skill` |

## 附录 C：Skill vs CLAUDE.md

| 维度 | CLAUDE.md | Skill |
|------|-----------|-------|
| 加载时机 | 始终加载 | 按需加载 |
| 适合内容 | 项目事实、约定 | 操作流程、专业知识 |
| 上下文成本 | 始终消耗 | 仅触发时消耗 |
| 触发机制 | 自动 | 自动或手动 |
| 可复用性 | 项目绑定 | 可跨项目共享 |
