# Claude Knowledge

Claude Code 扩展开发知识库（Skill / Sub-Agent / Agent SDK / MCP Server）。

## Agent skills

### Issue tracker
Local markdown — issues live under `.scratch/<feature>/`. See `docs/agents/issue-tracker.md`.

### Triage labels
Default role names: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs
Single-context — one `CONTEXT.md` at the repo root + `docs/adr/` for ADRs. See `docs/agents/domain.md`.

> **Note**: Both files are created lazily by `/grill-with-docs` when domain terms or decisions actually get resolved. If absent, agents should proceed silently — do not flag their absence or suggest creating them upfront.
