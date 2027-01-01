---
name: workflow-ops
description: "O(1) session rehydration, Rolling 15 Checkpoints (/ck), new-window session handoff (/handoff), workflow self-audit & refactoring (/refactor-agents), rollback/prune/inspect CLI operations, turn logging, and placeholder scanning."
---

# Skill: workflow-ops

> **Purpose:** Keep session state durable, context lean, backups bounded (`<= 30` days), and workflow files verified using pure-Python stdlib automation in `.agents/scripts/`. Full `25`-command CLI reference lives in [commands-and-tools.md](../../rules/commands-and-tools.md) §2 (SSOT).

## 1. Tri-Tier Context Quota & New-Window Handoff (`/handoff`, `/ck`)
*(Note: `/compact` is a native Antigravity UI slash command — instruct users to type `/compact` + `Enter`, then run $O(1)$ rehydration.)*
1. **Tier 1 — Output Pruning:** Strip noisy raw logs; report `-U1` diffs and exact pass/fail summaries.
2. **Tier 2 — 4-Level Context Meter (`450K/45%` -> `60%` -> `80%`):**
   - `context-usage-meter` (`PreInvocation`/`PostInvocation`) displays a zero-token inline bar (`🟢 <45% & <450K`, `🟡 >=450K|45%`, `🟠 >=60%`, `🔴 >=80%`) paired with optional `sidecar://context-meter/context_bar/` (`install-context-plugin`) or CLI (`context-usage`).
   - On crossing **Yellow**, **Orange**, or **Red** (or `<CONTEXT_SUMMARY>`), confirm checkpoint $t_0$ is saved and offer a clickable `ask_question` menu: **`/handoff` *(Rec.)*** | **Native `/compact`** (type `/compact` + `Enter`) | **Continue for now**.
3. **Tier 3 — New-Window `/handoff` & $O(1)$ Rehydration:**
   - Run `python .agents/scripts/workflow_ops.py handoff --objective "..." --conversation-id "<id>" [--completed/--settled/--next/--blockers/--touched ...]`.
   - Writes `.agents/ck/HANDOFF.md` (`HANDOFF_READY` + `source_conversation_id`) and archives under `artifacts/handoffs/YYYY-MM-DD/` (indexed in `README.md`), printing a Ready-to-Paste Starter Prompt.
   - `SessionStart` surfaces `HANDOFF_READY` automatically; the next normal `log-turn` clears `active_handoff`.
   - On fresh sessions or post-`/compact`, read `.agents/ck/HANDOFF.md` (if active), top `3` lines of `artifacts/Conversations/README.md`, and `.agents/ck/context.json` ($t_0$).

## 2. Rolling 15 Checkpoints & Pre-Restore Validation
- `workflow_ops.py log-turn` maintains a FIFO ring buffer of `15` snapshots in `.agents/ck/history/` (RFC 3339 UTC microsecond timestamps), updates `.agents/ck/context.json` ($t_0$), and renders `.agents/ck/CONTEXT.md`.
- **Zero Secrets:** Never store API keys, tokens, passwords, or PII in checkpoints or artifacts.
- **Pre-Restore Validation:** Treat valid checkpoints as hints verified against disk; mark drifted files `Needs Revalidation`; never blind-load corrupt files; checkpoint `status` **never** substitutes for a fresh `/approve`.

## 3. Archival, Artifact Retention, Tooling Hygiene & 7-Test No-Slop Logging
- `@lead` logs daily turns via `workflow_ops.py log-turn --title "..." --summary "..."`.
- **Never Auto-Delete `artifacts/`:** Enforced by `PreToolUse`; alert and recommend actions on conflicting artifacts.
- Write `artifacts/` in `{{CHAT_AND_ARTIFACTS_LANGUAGE}}`, relative paths only, `BOM=False`, updating `README.md` per populated category. Store code notes in `artifacts/comments/`, reusable helpers in `artifacts/tools/` (indexed in `README.md`), and one-off scripts in session `scratch/` (never workspace `artifacts/scratch/`).
- **7-Test No-Slop:** Concrete *Mechanism*, avoid generic *Portability*, name *Actor*, *One Idea* per bullet, high *Density*, *Decision-First*, and *Reader-Actionable* next steps.

## 4. Workflow Self-Audit & Refactoring (`/refactor-agents`)
- Audit `AGENTS.md`, `.agents/rules/*.md`, `.agents/agents/*.md`, `.agents/skills/*/SKILL.md`, `.agents/hooks.json`, and manuals for conflicts, stale thresholds, broken links, or duplicated rules without mutating app core code.
- Keep `AGENTS.md` `<= 10,000` B, every `SKILL.md` `<= 300` lines, agent YAML schemas valid, and confirm `workflow_ops.py inspect --mode quick` (`Exit 0`).

## 5. CLI Reference Pointer (SSOT)
- Do **not** duplicate the CLI table here — see **[commands-and-tools.md](../../rules/commands-and-tools.md) §2** for all `25` `workflow_ops.py` subcommands (`setup`, `scan-project`, `preflight`, `set-language`, `check-placeholders`, `set-placeholders`, `version`, `backup`, `diff`, `rollback`, `prune`, `inspect`, `check-command`, `check-swarm`, `audit-diff`, `suggest-tools`, `task`, `learn`, `bug`, `adr`, `stats`, `log-turn`, `context-usage`, `install-context-plugin`, `handoff`) plus `verify_workflow.py`.
