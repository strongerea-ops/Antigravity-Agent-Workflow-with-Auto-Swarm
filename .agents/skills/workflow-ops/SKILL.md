---
name: workflow-ops
description: "O(1) session rehydration, Rolling 15 Checkpoints (/ck), new-window session handoff (/handoff), workflow self-audit & refactoring (/refactor-agents), rollback/prune/inspect CLI operations, turn logging, and placeholder scanning."
---

# Skill: workflow-ops

> **Purpose:** Keep session state durable, context lean, backups bounded (`<= 30` days), and workflow files verified using pure-Python stdlib automation in `.agents/scripts/`.

## 1. Tri-Tier Context Quota & New-Window Handoff (`/handoff`, `/ck`)
*(Note: `/compact` is a native Antigravity UI slash command — NOT a skill prompt trigger. Always instruct users to type `/compact` in chat and press `Enter`, then run $O(1)$ rehydration afterward.)*
1. **Tier 1 — Output Pruning:** Strip noisy raw logs and boilerplate; report unified diffs (`-U1`) and exact pass/fail summaries.
2. **Tier 2 — 4-Level Context Memory Usage Meter & Proactive `/handoff` (`450K/45%` → `60%` → `80%`):**
   - The `context-usage-meter` hook (`PreInvocation`/`PostInvocation`) reads live `input_tokens + cache_read_tokens` from `transcript.jsonl`, displays a zero-token inline 4-color bar (`🟢 <45% & <450K`, `🟡 ≥450K/45%` warning approaching orange, `🟠 ≥60%`, `🔴 ≥80%`), and pairs with the optional Context & Quota Pie-Chart side pane (`workflow_ops.py install-context-plugin` → `sidecar://context-meter/context_bar/`) or CLI (`workflow_ops.py context-usage`).
   - On crossing **🟡 Yellow (`≥450K` or `≥45%`)**, **🟠 Orange (`≥60%`)**, or **🔴 Red (`≥80%`)** (or `<CONTEXT_SUMMARY>`), confirm checkpoint $t_0$ is saved and present a clickable `ask_question` menu offering:
   - **`/handoff` (Recommended)** — run `workflow_ops.py handoff --objective "..." --conversation-id "<conversation-id>"` immediately on click to move cleanly to a **brand-new chat window** with zero stale context and a direct `source_conversation_id` reference,
   - **Native `/compact`** — stay in the **same chat window** with compacted history (tell the user plainly to type `/compact` in the chat input and press the `Enter` key, as native UI slash commands cannot be executed programmatically), OR
   - **Continue as-is** for now.
   *(Similarly, whenever proactively introducing other relevant workflow or native slash commands, offer clickable `ask_question` choices with plain-language explanations.)*
3. **Tier 3 — New-Window `/handoff` & $O(1)$ Rehydration:**
   - Opening a new window is a UI action (`New Conversation`), while `/handoff` automates everything else: run `python .agents/scripts/workflow_ops.py handoff --objective "..." --conversation-id "<conversation-id>" [--completed ...] [--settled ...] [--next ...] [--blockers ...] [--touched ...]`.
   - `workflow_ops.py handoff` writes `.agents/ck/HANDOFF.md` + a dated archive under `artifacts/handoffs/YYYY-MM-DD/YYYYMMDDTHHMMSSffffffZ_handoff.md` (auto-indexed in `artifacts/handoffs/README.md`) including the `source_conversation_id` (`conversation://<id>` + transcript pointer so the next agent looks up only that source chat without sifting through unrelated conversations), sets `status: "HANDOFF_READY"`, `active_handoff`, and `source_conversation_id` in `.agents/ck/context.json`, and prints a **Ready-to-Paste New-Window Starter Prompt**.
   - When the user opens a fresh chat window, `.agents/hooks.json` `SessionStart` automatically detects `HANDOFF_READY` and surfaces `.agents/ck/HANDOFF.md` in its injected $O(1)$ rehydration pointer. The next normal `workflow_ops.py log-turn` clears `active_handoff` automatically so stale handoffs never linger.
   - On any fresh session or after `/compact`, read `.agents/ck/HANDOFF.md` (if active), the top `3` lines of `artifacts/Conversations/README.md`, and `.agents/ck/context.json` ($t_0$).

## 2. Rolling 15 Checkpoints & Pre-Restore Validation
- `workflow_ops.py log-turn` maintains a FIFO ring buffer of up to `15` snapshots in `.agents/ck/history/context_YYYYMMDDTHHMMSSffffffZ_NNNN.json` (RFC 3339 UTC microsecond timestamps in JSON), copies the latest to `.agents/ck/context.json` ($t_0$), and renders `.agents/ck/CONTEXT.md`.
- **Zero Secrets:** Never store API keys, tokens, passwords, or PII in checkpoints or artifacts.
- **Pre-Restore Validation:**
  - *Valid:* Treat checkpoint fields as navigation hints verified against current disk state.
  - *Stale/Drifted:* If files changed after `saved_at`, mark `Needs Revalidation` and re-read source files.
  - *Corrupt/Unsupported:* Never silently overwrite; report truthfully and rebuild context from source/artifacts.
  - *Strict Approval Boundary:* Checkpoint `status` NEVER substitutes for a fresh `/approve`.

## 3. Archival, Artifact Retention, Tooling Hygiene & 7-Test No-Slop Logging
- Primary Intake (`@lead`) owns daily conversation logging via `python .agents/scripts/workflow_ops.py log-turn --title "..." --summary "..."`.
- **Never Auto-Delete `artifacts/`:** Documents under `artifacts/` are user-managed reference materials (enforced at runtime by `PreToolUse` hook). If an artifact conflicts with current rules or operations, alert the user with concrete recommendations rather than deleting it.
- Write `artifacts/` entries in `{{CHAT_AND_ARTIFACTS_LANGUAGE}}` using relative paths only (`BOM=False`) and update `README.md` for every populated category. Record code notes in `artifacts/comments/YYYY-MM-DD/YYYYMMDD_comment_<topic>.md`, reusable local helpers in `artifacts/tools/` (indexed in `artifacts/tools/README.md`), and temporary one-off scripts in Antigravity's built-in per-session `scratch/` folder (never workspace `artifacts/scratch/`).
- Apply **7-Test No-Slop**: state concrete *Mechanism*, avoid generic *Portability*, name the *Actor*, keep *One Idea* per bullet, maximize *Density*, put the *Decision-First*, and make next actions *Reader-Actionable*.

## 4. Workflow Self-Audit & Refactoring (`/refactor-agents`)
- Audit `AGENTS.md`, `.agents/rules/*.md`, `.agents/agents/*.md`, `.agents/skills/*/SKILL.md`, `.agents/hooks.json`, and manuals for conflicts, stale model pools/thresholds, broken links, or duplicated rules without mutating application core code.
- Keep `AGENTS.md` `<= 10,000` bytes (target `4.5–9.5 KB`), every `SKILL.md` `<= 300` lines, 10-element agent YAML schemas valid, and confirm clean verification via `python .agents/scripts/workflow_ops.py inspect --mode quick` (`Exit 0`).

## 5. Essential CLI Operations
```bash
# Analyze an existing project (read-only preview + Environment Preflight; supports --profile & --exclude) and optionally populate detected placeholders (--apply creates Pre-Action Backup)
python .agents/scripts/workflow_ops.py scan-project [--apply] [--profile <id>] [--exclude <dir>] [--json]

# Standalone Read-Only Environment Preflight for active or specified profile (auto-detects .venv/venv)
python .agents/scripts/workflow_ops.py preflight [--profile <id>] [--python <path>] [--json]

# First-time Initial Setup Wizard: language + task profile + protected dirs + optional .diff + Auto systems + Tier Amber policy (supports --dry-run)
python .agents/scripts/workflow_ops.py setup --lang "<Language>" --profile coding --save-diff on --auto-preset balanced [--amber-policy ask|force_ask|off] [--protect-dir <dir>] [--dry-run]

# Legacy/standalone language update (creates backup automatically)
python .agents/scripts/workflow_ops.py set-language --lang "<Language>"

# Scan remaining {{PLACEHOLDERS}} across the workflow (--guide adds profile-tailored descriptions/examples; --active-only skips optional & profile-optional extras)
python .agents/scripts/workflow_ops.py check-placeholders [--guide] [--active-only] [--profile <id>] [--json]

# Safely fill {{PLACEHOLDER}} values across workflow files (with Pre-Action Backup) or dismiss post-upgrade notice
python .agents/scripts/workflow_ops.py set-placeholders --set KEY=VALUE [...] [--dismiss-upgrade-notice]

# Pre-Action Backup with SHA-256 manifest (auto-prunes backups older than 30 days)
python .agents/scripts/workflow_ops.py backup --topic "<topic>" <files...>

# Generate -U1 diff against latest backup (respects save_diff preference; auto-indexes artifacts/diffs/README.md; pass --force to override)
python .agents/scripts/workflow_ops.py diff --output "artifacts/diffs/YYYY-MM-DD/<topic>.diff"

# Persistent task planning & tracking (priority P0-P3, depends-on, owner, blueprint, archive)
python .agents/scripts/workflow_ops.py task <add|update|list|done|archive> [--priority P0] [--sort priority]

# Quantitative workflow telemetry (tasks, bugs, confessions, backups, context usage)
python .agents/scripts/workflow_ops.py stats [--conversation-id "<id>"] [--json]

# Preview or apply SHA-256 verified rollback from a backup manifest
python .agents/scripts/workflow_ops.py rollback --backup "<backup_dir>" [--apply]

# Preview or prune expired backups older than 30 days (backup/ only — never touches artifacts/)
python .agents/scripts/workflow_ops.py prune --keep-days 30 [--apply]

# Run unified workflow health gates (quick < 15s fast smoke tests; supports --test-filter, --audit-diff, --domain-check & reusable --tool scripts)
python .agents/scripts/workflow_ops.py inspect --mode quick [--test-filter "<pattern>"] [--audit-diff] [--domain-check]

# Recall verified prior fixes, ADRs, bugs & failed approaches offline across 4 sources
python .agents/scripts/workflow_ops.py learn recall --query "<symptom>" [--file "<path>"] [--tags "<tag>"] [--json]

# Classify shell command risk (Red/Amber/Green) with 4-part guidance (what, risk, dry-run, rollback)
python .agents/scripts/workflow_ops.py check-command "<cmd>" [--fail-on red|amber] [--json]

# Anti-Quick-Fix Diff Gate: detect swallowed errors, skipped tests, suppressions, HACK markers, test tampering
python .agents/scripts/workflow_ops.py audit-diff [--base <ref|backup>] [--json]

# Structured Bug Ledger (.agents/ck/bugs.json synced with artifacts/bug-reports/README.md; enforces root-cause + verify-cmd on close)
python .agents/scripts/workflow_ops.py bug <add|list|update|close|summary> ...

# Recommend & verify task-matched tools across 4 layers (CLI/artifacts/tools, Harness, Preflight stack, Marketplace/MCP)
python .agents/scripts/workflow_ops.py suggest-tools --task "<task description>" [--profile <id>] [--check-env] [--json]

# Inspect live 4-level Context Memory Usage bar from transcript.jsonl
python .agents/scripts/workflow_ops.py context-usage [--conversation-id "<id>"] [--json]

# Install the optional Context & Quota Pie-Chart sidecar plugin into ~/.gemini/config/plugins/context-meter
python .agents/scripts/workflow_ops.py install-context-plugin

# Generate a new-window handoff packet (.agents/ck/HANDOFF.md + artifacts/handoffs/) with source conversation ID
python .agents/scripts/workflow_ops.py handoff --objective "<next objective>" --conversation-id "<id>" --next "<step 1>"

# Audit AGENTS.md, 5 Agents, 7 Skills, hooks.json, scripts, profiles, workflows & artifacts
python .agents/scripts/verify_workflow.py
```
