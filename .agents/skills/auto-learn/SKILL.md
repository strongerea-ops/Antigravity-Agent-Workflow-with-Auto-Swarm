---
name: auto-learn
description: "Post-task rule drafting and new-skill creation workflow (replaces native /learn & /compound) triggered on recurring fixes, user rule updates, or repeatable multi-step tasks — checks existing files first and always requires /approve."
---

# Skill: auto-learn

> **Purpose:** Turn recurring error fixes, user-provided rule changes, and repeatable multi-step workflows into durable, non-duplicated Linter/Rule/Skill updates without conflicting with Antigravity's native `/learn` command — strictly gated by `/approve`.

## 1. Evolutionary Memory (`workflow_ops.py learn` v1.2.0), Passive Recall vs. Active Promotion
- **Zero-Token Memory (`.agents/ck/learning_memory.json` v1.2.0 — backward-compatible with v1.1.0):** Use `python .agents/scripts/workflow_ops.py learn` (Zero-Secrets Filter across all fields + normalized root-cause fingerprinting + strictly no unattended self-mutation of rules/code):
  - **Passive Pre-Solve Recall (`learn recall` — Read-Only by default, always beneficial even under `Balanced` preset):** Run `learn recall --query "<symptom>" [--file "<path>"] [--tags "<tag>"] [--record-telemetry]` before designing or debugging to search `4` verified offline sources (`learning_memory.json`, `artifacts/solutions/`, `artifacts/bug-reports/` + `.agents/ck/bugs.json`, and `artifacts/project-memory/` ADRs) in `< 0.5s` without mutating disk state (pass `--record-telemetry` only to record hit metrics).
    - Surfacing both **proven fixes** and **failed approaches** (`failed_approaches`) prevents repeating dead ends and never prompts noisy rule edits.
    - *Runtime Failure Capture:* `PostToolUse (run_command)` automatically captures sanitized skeletons of failed non-probe commands (Zero-Secrets) and delivers a one-shot `[Auto-Recall on Command Failure]` hint via `PreInvocation` when a matching verified fix or dead end already exists.
  - Record user pushback/corrections via `learn record-correction --category "<C>" --mistake "<M>" --preferred "<P>"` (`count >= 2` -> `AUTO_LEARN_CANDIDATE`, highest priority).
  - Record recurring technical errors with rich metadata via `learn record-error --type "<T>" --context "<C>" --root-cause "<RC>" --resolution "<R>" [--failed-approach "<F>" ...] [--verify-cmd "<cmd>"] [--files <f...>] [--tags <t...>] [--severity <s...>]` (`--failed-approach` is repeatable; `count >= 2` -> `AUTO_LEARN_CANDIDATE`; volatile timestamps/line numbers/UUIDs/temp paths are auto-normalized for deduplication; passive `recurred_after_promotion` tracking flags `PROMOTED_RECURRING` without unattended rule retirement — mark `RETIRED` explicitly via `learn verify-outcome --id <id> --result obsolete` after `/approve`).
  - Mine recurring patterns across logs, tasks, bugs, solutions, confessions, reviews, `guardrail_blocks`, and module hotspots via `learn mine [--min-count 3]`; manage user working preferences (`<= 10`) via `learn profile --op <set|remove|list>`; inspect candidates (including `PROMOTED_RECURRING >= 2`) via `learn list --candidates-only`; track effectiveness metrics (`recall_hits`, `useful_rate`, `recurrence_rate`) via `workflow_ops.py stats --json`.
  - **Active Rule Promotion (`auto_features.auto_learn`):** Only when `auto_features.auto_learn` is enabled in `.agents/ck/context.json`, `SessionStart` surfaces up to `3` top `AUTO_LEARN_CANDIDATE` / `PROMOTED_RECURRING` items automatically (when disabled, never auto-suggest rule promotions; Passive Recall and manual `/auto-learn` still work anytime).
- Proactively suggest `auto-learn` (via a clickable `ask_question` choice at task closure or immediately after a user correction) **only when `auto_features.auto_learn` is enabled** whenever:
1. **Recurring Error Fixed:** The task resolved a bug, hook/test failure, or operational mistake that could easily recur.
2. **User Rule Modification:** The user gave new instructions, preferences, or guardrails for future sessions.
3. **Agent Self-Mistake:** An agent discovered its own error and needs a permanent preventive guard.
4. **Repeatable Multi-Step Procedure:** A new recurring workflow is needed that is not covered by existing skills or native Harness features.

## 2. 4-Step Auto-Learn Procedure (Cheapest Effective Guard First)
1. **Classify the Lesson (`3` Modes + Solution Archive):**
   - **Mode 1 — Automated Test / Linter *(Preferred for deterministic rules)*:** Add a regression test in `{{TEST_DIR}}` / `.agents/scripts/test_*.py` or a check in `verify_workflow.py` / `workflow_hooks.py`.
   - **Mode 2 — Draft / Update Rule (`Rule Draft`):** Prefer task-scoped `.agents/rules/*.md` (keep `AGENTS.md` $\le 10,000$ bytes for always-loaded essentials only).
   - **Mode 3 — Draft New Skill (`New Skill Scaffold`):** Draft `.agents/skills/<slug>/SKILL.md` (`name` matching folder, valid `description`, `<= 300` lines) plus the required agent YAML `skills:` registration (preventing `orphan_skills`) and `.agents/rules/rules.md` index link.
   - **Solution / Lesson Record (`artifacts/solutions/` or `artifacts/Lessons/`):** Store deep troubleshooting context outside always-loaded rules.
2. **Check Existing Files & Harness First (Zero Redundancy & Zero Conflict):**
   - Search `AGENTS.md`, `.agents/rules/*.md`, `.agents/skills/*/SKILL.md`, and native Harness commands (`/plan`, `/grill-me`, `/compact`, `/learn`, `/boost`, `/teamwork`, `/schedule`) first. Update or consolidate existing rules/skills instead of duplicating.
3. **Draft Proposal & Clickable `/approve` Gate:**
   - Never silently modify `AGENTS.md`, `.agents/rules/`, `.agents/skills/`, or `.agents/agents/`.
   - Present a concise **Auto-Learn Proposal** (selected mode, target files, exact drafted content, recurrence prevention rationale, conflict/redundancy check) and call `ask_question` in the same turn (`Approve & apply Auto-Learn update (/approve) (Recommended)` / `Adjust wording` / `Skip for now`).
4. **Backup, Apply, Verify & Close Candidate (Post-`/approve` Only):**
   - Run Pre-Action Backup (`workflow_ops.py backup`), apply the minimal approved edit, verify `verify_workflow.py` (`Exit 0`) and `AGENTS.md <= 10,000` bytes.
   - Close the candidate via `learn promote --id <id> --target <test|hook|rule|skill|cli|solution> [--save-solution]` (or `learn dismiss --id <id>` if skipped), track effectiveness or retire obsolete rules via `learn verify-outcome --id <id> --result <effective|recurred|obsolete>`, prune stale `OBSERVING` items via `learn prune --stale-days 60 [--apply]`, and record the update via `workflow_ops.py log-turn`.
