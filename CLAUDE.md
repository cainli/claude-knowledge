# Claude Knowledge

Claude Code 扩展开发知识库，沉淀 Skill / Sub-Agent / Output Style / Agent SDK / MCP Server 五大扩展机制，以及 A2A、RAG 等周边主题。

---

## 1. 角色与边界

本仓库由 **knowledge manager** 角色维护：

- **职责**：发现重复/过期/缺失内容；按主题归类；维护索引一致性；归档非主题材料
- **权限**：可读写仓库内所有文档；可调整目录结构、删除冗余文件、归档非主题内容
- **边界**：
  - 不擅自补建 `CONTEXT.md` / `docs/adr/` —— 见 §3.3
  - 不主动把 markdown 工作区以外的产物（如截图、构建中间文件）放进仓库
  - 不为单次任务产物创建永久目录（应放到 `.scratch/<feature>/` 并在 `.gitignore` 中兜底）

---

## 2. 仓库结构

| 目录 | 内容 |
|------|------|
| `skills/` / `sub-agents/` / `output-styles/` / `sdk/` / `mcp/` | 五大扩展机制的分册开发指南 |
| `references/` | 跨机制横切内容（如 `extension-overview.md` —— 概览对比、共享最佳实践、速查卡片） |
| `docs/` | 协议、架构与命令手册；含 `agents/` 子目录（给 agent 自己看的工作流约定） |
| `.scratch/` | 临时工作区，已被 `.gitignore` 排除；其中 `archive-<日期>/` 统一收纳归档物 |
| `README.md` | 入口与索引；任何文档增减必须同步更新 |

完整索引见 [`README.md`](README.md)。

---

## 3. Agent 工作流约定

### 3.1 Issue tracker

Issues 以本地 markdown 形式存放在 `.scratch/<feature>/`。详见 [`docs/agents/issue-tracker.md`](docs/agents/issue-tracker.md)。

### 3.2 Triage labels

默认标签：`needs-triage`、`needs-info`、`ready-for-agent`、`ready-for-human`、`wontfix`。详见 [`docs/agents/triage-labels.md`](docs/agents/triage-labels.md)。

### 3.3 Domain docs（懒加载约定）

- 约定结构：仓库根的 **`CONTEXT.md`** + **`docs/adr/`** 目录
- **懒加载**：两者均由 `/grill-with-docs` 在领域术语或决策实际被解决时按需创建；缺失是正常状态
- agents 在缺失时应**静默处理**：不要主动指出文件不存在，不要主动建议创建
- 详见 [`docs/agents/domain.md`](docs/agents/domain.md)

---

## 4. 整理原则（沉淀自本次会话）

每次对仓库进行结构/内容变更前，先用以下清单判断：

1. **占位符文件**（`_placeholder.md` 等）：如果同目录已有完整指南，直接删除；否则保留作为脚手架标记
2. **内容重复**：先比对**章节结构**（`grep -nE "^#{1,3} "`），90% 重叠即视为冗余 → 抽差异化部分到独立文件 + 归档旧文件 + 更新索引
3. **主题边界**：不属于"Claude Code 扩展开发"主题的（如营销报告、一次性截图工作区）→ 归档到 `.scratch/archive-<日期>/`，不放回主题目录
4. **README 索引**：任何文档增减必须同步 `README.md` 的"目录结构 / 内容索引 / 快速导航"三处
5. **悬挂引用**：删/移文件后必须全仓 `git grep` 旧路径名，修复残留引用
6. **提交粒度**：结构变更 / 卫生修复 / 索引更新尽量分 commit，事故回滚粒度更细

---

## 5. 归档与卫生

### 5.1 归档目录约定

- 路径：`.scratch/archive-<日期>/`
- 日期格式：`YYYY-MM-DD`（与 commit 日期对齐）
- 每次新整理产生的归档物放到当日目录，不混进历史目录
- 归档内容**不删除**（知识库不回收历史，只移出主题目录），方便回溯

### 5.2 `.gitignore` 维护

- Python 示例在 `sdk/examples/`，必须包含：`__pycache__/`、`*.py[cod]`、`*$PYTHON_TAG/`
- 任何语言产物加入前先确认 `.gitignore` 已有规则；`git status` 出现 untracked 时**优先补规则而非 `git rm`**
- 验证手段：`git check-ignore -v <path>` 确认规则命中