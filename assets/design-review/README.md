# design-review skill

一个**纯知识型**的设计方案审查 skill —— 在技术方案产出后，做影响面查漏、未决决策治理、DESIGN↔PLAN 一致性校验。

## 这个 skill 的来历

提炼自 `s-project/design/skills/s-design/` —— 一个工程完整度极高、但体量严重越界（12,000+ 行 + 40+ Python 文件 + 10 个 agent + MCTS 子系统）的"设计工厂"系统。

s-design 把"系统设计"工程化为多 Agent 流水线，方向正确但形态过重。**它最有价值的不是那套 checkpoint/evaluator/MCTS 基建，而是沉淀在其中的三件方法论资产**：

| 方法论资产 | 对抗的顽疾 | 在 s-design 中的载体 |
|-----------|-----------|---------------------|
| 9 种发散检查 | 影响面遗漏（漏改同语义枚举/调用方/配置/前端/迁移） | forensic 阶段的 P0 检查清单 |
| PENDING 决策治理 | 未验证假设混入设计主体当结论 | `PENDING` 不得进入设计主体的契约约束 |
| DESIGN↔PLAN 校验 | 设计与计划脱节、幽灵方法、契约悬空 | `validate_design.py` 的 25 条规则 |

本 skill 把这三件资产**剥离出重型基建**，降维成模型读到即用的轻量清单：

- ❌ 去掉三层 checkpoint、14 种 CP 类型、强制状态机
- ❌ 去掉 evaluator 闭环、MCTS、Python runtime
- ❌ 去掉逐决策点强制交互
- ✅ 保留三件方法论资产的核心思想，载体从"状态机闸门"变为"模型自查表"

## 为什么这样设计

`★ 设计判断 ─────────────────────────────────────`
官方 skill 哲学是 "model is the OS, skill is the app"——skill 应是轻量知识包，把判断交给模型。
s-design 用脚本和状态机把流程钉死，走向了反面。本 skill 回归正道：方法论的密度高，
执行的脚手架为零。同一个"9 种发散检查"思想，从「CP-FORENSIC 保存前的强制 gate」
降级为「模型自查清单」，价值不减，认知负担降一个数量级。
`─────────────────────────────────────────────────`

## 文件结构

```
design-review/
├── SKILL.md                              # 触发定位 + 4 步审查工作流
├── references/
│   ├── divergence-checks.md              # 9 种发散检查（影响面穷举）
│   └── design-plan-validation.md         # DESIGN↔PLAN 校验 + PENDING 治理
└── README.md                             # 本文件
```

## 与 s-design 的定位差异

| 维度 | s-design | design-review（本 skill） |
|------|----------|--------------------------|
| 定位 | 从零设计的全自动工厂 | 方案产出后的审查层 |
| 形态 | Skill 外壳 + Python runtime 内核 | 纯知识型 skill |
| 依赖 | 10 个 agent + 40+ Python 文件 + config + Wiki | 仅需代码仓库（grep/glob/read） |
| 交互 | 强制逐决策确认、三层 checkpoint | 按需裁剪，模型原地执行 |
| 适合 | 企业级、多系统、需审计 | 任何规模项目的方案自查 |

**两者不冲突**：s-design 适合需要重型流程的严肃场景；design-review 是轻量的"评审前自查筛"，可在任何方案产出后介入。甚至可以先用 design-review 的清单指导手工设计，无需启动 s-design 整条流水线。

## 使用方式

作为 skill 安装后，在产出技术方案/DESIGN/PLAN 后，触发词自然激活：
- "这个方案影响面全不全 / 有没有漏改"
- "帮我做 design review / 把把关"
- "检查一下设计和计划是否一致"
- "方案里有哪些没验证清楚的假设"

也可直接阅读 `references/` 下两份文档，作为设计评审的通用 checklist 使用。
