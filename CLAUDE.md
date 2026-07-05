# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

---

## What this repo is

A **documentation-only knowledge base** for Claude Code extension development. There is no application code, no build, no tests, no linter. The only executable artifact is `sdk/examples/offline-agent/agent.py` (a standalone demo for Claude Agent SDK's offline-mode usage).

Five top-level extension mechanisms are covered:

- `skills/`, `sub-agents/`, `output-styles/`, `sdk/`, `mcp/`
- Plus cross-cutting topics: `references/extension-overview.md`, `docs/agent-protocols.md`, `docs/rag-knowledge-architecture.md`, `docs/claude-commands.md`

`README.md` is the authoritative index. Any change to document structure or filenames must update the three places it appears: tree diagram, content index, and quick-navigation table.

## Skills vs. documentation

Each top-level `*-guide.md` is **the canonical developer guide for one mechanism**. But `skills/design-review/` is also a *working skill* — its `SKILL.md` can be installed and triggered by Claude Code itself. When working in `skills/`, distinguish between "guide about skills" (the dev doc) and "actual skill" (a `SKILL.md` package). The latter requires the directory layout `SKILL.md` + `references/` (optional) + `README.md` (optional).

## Two `docs/agents/` conventions

These docs are **for agents operating in this repo**, not for end users:

- `docs/agents/issue-tracker.md` — issues live under `.scratch/<feature>/`
- `docs/agents/triage-labels.md` — default labels: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`
- `docs/agents/domain.md` — declares a lazy-loading convention: `CONTEXT.md` at repo root and `docs/adr/` for ADRs are **created on demand** by `/grill-with-docs` when domain terms or decisions get resolved. If absent, proceed silently — do not flag, do not propose to create.

## `.scratch/` has two hidden roles

The whole `.scratch/` tree is `.gitignore`d, which hides the fact that it serves two distinct purposes:

1. **Active work-in-progress** — `.scratch/<feature>/` holds PRDs and issue markdown for the feature currently being documented (e.g. `.scratch/output-style-section/` contains the PRD and issue trail for `output-styles/development-guide.md`)
2. **Archive** — `.scratch/archive-<YYYY-MM-DD>/` accumulates files retired during a cleanup session (knowledge is moved, never deleted)

When triaging `.scratch/`, distinguish these two before deleting anything.

## The only runnable code

`sdk/examples/offline-agent/agent.py` demonstrates a three-tier offline validation pattern (Level 0: `check` / Level 1: `mock` / Level 2: `live`). Run from inside that directory; see `sdk/examples/offline-agent/README.md` for the design rationale. Required env var for Level 2: `ANTHROPIC_API_KEY` (template at `.env.example`).

Python compile artifacts (`__pycache__/`, `*.py[cod]`) are gitignored — if you see them as untracked, the `.gitignore` rule is missing; add the rule rather than `git rm`-ing individual files.

## Content conventions

- Each `*-guide.md` opens with a TOC and follows a single numbering scheme across all sections
- Code samples use fenced blocks with explicit language tags
- Cross-document references use relative paths (`../skills/development-guide.md`)
- Chinese is the primary language; technical terms and identifiers stay in English
- No "Common Development Tasks" / "Tips" / "Support" filler sections

## Things that look broken but are intentional

- No `CONTEXT.md` and no `docs/adr/` directory at the repo root → see `docs/agents/domain.md`, lazy-loaded
- `references/extension-overview.md` is short (~190 lines) while `skills/` and `sub-agents/` guides are 20-60 KB → that's by design; the overview covers only cross-mechanism concerns
- Historical files (`marketing-3x-report.md`, `extension-guide.md`) live under `.scratch/archive-2026-07-05/` rather than being deleted → preserved for traceability