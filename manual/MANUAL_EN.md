# System Manual & Beginner-Friendly Onboarding Guide (English Edition)

> **Quick Guide (3-Minute Beginner Version):** [QUICK_GUIDE_EN.md](./QUICK_GUIDE_EN.md) | **Capabilities & Field Guide:** [CAPABILITIES_GUIDE_EN.md](./CAPABILITIES_GUIDE_EN.md) | **Thai Edition (คู่มือฉบับภาษาไทย):** [MANUAL_TH.md](./MANUAL_TH.md)  
> **Master Rulebook:** [AGENTS.md](../AGENTS.md) | **Task-Based Rules:** [.agents/rules/rules.md](../.agents/rules/rules.md)

## Table of Contents
1. [Plain-English Overview, Mini Glossary & How the System Works](#1-plain-english-overview-mini-glossary--how-the-system-works)
2. [All Capabilities (And Clickable Menus)](#2-all-capabilities-and-clickable-menus)
3. [Commands Guide: Goal-to-Command Cheat Sheet & Full Reference](#3-commands-guide-goal-to-command-cheat-sheet--full-reference)
4. [What a Real Session Looks Like (Step-by-Step)](#4-what-a-real-session-looks-like-step-by-step)
5. [New Project Setup Guide: Needs to Have • Needs to Prepare • Needs to Do](#5-new-project-setup-guide-needs-to-have--needs-to-prepare--needs-to-do)
6. [Customizing Your Workflow: Adding Agents, Rules, Restrictions & Skills (+ Turbo Mode Tip)](#6-customizing-your-workflow-adding-agents-rules-restrictions--skills--turbo-mode-tip)
7. [Agents & Agent Skills: Functions, Operations & Domain Behavior](#7-agents--agent-skills-functions-operations--domain-behavior)
8. [Plugins: Context Memory Usage (Installation & User Guide)](#8-plugins-context-memory-usage-installation--user-guide)

---

## 1. Plain-English Overview, Mini Glossary & How the System Works

You do **not** need a programming background to use this workflow. It turns your AI assistant in Antigravity into an organized, safety-first team that explains things clearly, offers clickable menus instead of making you memorize commands, saves backups before editing, and verifies every change.

### Mini Glossary (Everyday Meanings)

| Term | Plain-English Meaning |
|---|---|
| **Agent (`@lead`, `@builder`, etc.)** | A specialized AI role with clear boundaries — e.g., the planner makes plans, the builder edits files, and the checker only reads and tests. |
| **Skill** | A step-by-step playbook opened only when needed so the AI's memory stays light and fast. |
| **Hook** | An automatic background guard that runs at key moments (opening a chat, before saving a file, after saving a file) to enforce backups and catch mistakes. |
| **Auto Checkpoint** | Automatic progress snapshots saved at the end of every completed turn (`workflow_ops.py log-turn`) into `.agents/ck/context.json` ($t_0$), `.agents/ck/CONTEXT.md`, and a Rolling `15` history ring buffer (`.agents/ck/history/`) — enabling instant $O(1)$ memory recovery on new chats via `SessionStart` without storing secrets or replacing `/approve`. |
| **Pre-Action Backup (`<= 30` days)** | A safety copy of files saved inside `backup/` before the AI edits them (backups older than `30` days are auto-pruned; `artifacts/` are never auto-deleted). |
| **`rollback` / `prune` / `inspect`** | Built-in CLI helpers in `workflow_ops.py`: `rollback` restores files with `SHA-256` checks (dry-run by default), `prune` cleans expired `backup/` folders (`> 30` days), and `inspect` runs all health gates in one command. |
| **Diff (`.diff` file)** | A clean before-and-after record showing only the lines that changed. |
| **Placeholder (`{{LIKE_THIS}}`)** | A fill-in-the-blank label where you put your own project's name, folders, or commands. |
| **`/handoff` vs. `/compact`** | Two ways to handle a long chat: **`/handoff`** packs everything neatly for a brand-new chat window; **`/compact`** is a built-in Antigravity command (type `/compact` and press `Enter`) to shrink old messages in the current window. |

### The 6 Building Blocks

| Layer | File / Folder | What It Does (In Plain Words) |
|---|---|---|
| **1. Master Rulebook** | [AGENTS.md](../AGENTS.md) | Always-loaded lean root index ($\le 10,000$ bytes): initial setup wizard, main commands, strict don'ts, 5-role team chart, and AI safety & workflow invariants. |
| **2. Task-Based Rules (`5` files)** | [.agents/rules/rules.md](../.agents/rules/rules.md) | Smart index sending the AI to only the rule file that matches the current task (`coding-and-safety.md`, `commands-and-tools.md`, `agents-and-handoff.md`, `ai-safety-guardrails.md`). |
| **3. AI Team (`5` Roles)** | `.agents/agents/*.md` | Clean role boundaries (`@lead`, `@researcher`, `@planner`, `@builder`, `@verifier`) tailored per task profile (`coding`, `visual-video`, `docs-data`, `all-in-one`). |
| **4. On-Demand Playbooks (`7` Skills)** | `.agents/skills/*/SKILL.md` | Short step-by-step guides ($\le 300$ lines each: `project-tasks`, `plan-and-build`, `verify-and-debug`, `auto-boost`, `auto-swarm`, `auto-learn`, `workflow-ops`) loaded **only** when triggered. |
| **5. Automatic Guards & Helper CLI** | [.agents/hooks.json](../.agents/hooks.json), `.agents/scripts/*.py` | Zero-install Python `3.10+` scripts that trigger the Day-1 Setup Wizard, block edits without a backup, enforce `save_diff`, check workflow health, and self-test. |
| **6. Memory, Vault, Profiles & External Refs** | `.agents/ck/`, `artifacts/`, `backup/`, `Ref/`, `.agents/workflows/`, `.agents/templates/` | Rolling `15` checkpoints, organized project archive, 30-day backups, low-priority user reference folder (`Ref/`), 4 domain profile templates, parallel scripts, and MCP example. |

### Workflow Folders & Data Guide (Purpose of Each Folder)

| Folder / File | Priority | Intended Data & Purpose | Retention / Edit Policy |
|---|---|---|---|
| **`AGENTS.md`** | 🔴 Critical *(Always Loaded)* | Core rules, essential commands, and hard constraints ($\le 10,000$ bytes). | Protected (requires `/approve` + Pre-Action Backup) |
| **`manual/`** | 🟢 Low *(User Guides)* | Bilingual manuals and guides (`README.md`, `QUICK_GUIDE_{EN,TH}.md`, `CAPABILITIES_GUIDE_{EN,TH}.md`, `MANUAL_{EN,TH}.md`). | Updated automatically on `--upgrade` |
| **`.agents/rules/`** | 🟠 High *(Task-Matched)* | Modular operational rules (system index, coding & safety, commands & hooks, agents & handoff, AI safety guardrails). | Protected (requires `/approve` + Pre-Action Backup) |
| **`.agents/agents/`** | 🟠 High | Definitions of the `5` AI roles (`@lead`, `@planner`, `@builder`, `@verifier`, `@researcher`) with least-privilege tools and model tiers. | Protected (deployed/updated by profile setup) |
| **`.agents/skills/`** | 🟠 High *(On-Demand)* | Step-by-step playbooks (`project-tasks`, `plan-and-build`, `verify-and-debug`, `auto-boost`, `auto-swarm`, `auto-learn`, `workflow-ops`) loaded only when triggered. | Protected (`project-tasks/SKILL.md` preserved on `--upgrade`) |
| **`.agents/scripts/` & `hooks.json`** | 🔴 Critical | Pure Python `3.10+` automation (`workflow_ops.py`, `workflow_hooks.py`, `workflow_learning.py`, `workflow_risk.py`, `verify_workflow.py`, unit tests) and lifecycle hook wiring. | Protected (updated on `--upgrade`; custom rules preserved) |
| **`.agents/workflows/` & `templates/`** | 🟡 Medium | Reusable parallel fan-out workflow (`project_fanout.py`), `4` domain profile presets, Context Meter plugin template, and MCP example. | Protected (updated on `--upgrade`) |
| **`.agents/ck/`** | 🟠 High *(Session State)* | Short-term durable state: active checkpoint (`context.json`), Rolling `15` timeline (`CONTEXT.md`, `history/`), active handoff (`HANDOFF.md`), persistent tasks (`tasks.json`), structured Bug Ledger (`bugs.json`), evolutionary learning memory & user working profile (`learning_memory.json`), optional `context_capacity.json`, and pending alerts (`last_alert.log`). | Auto-maintained by CLI/hooks; preserved on `--upgrade` (never store secrets) |
| **`artifacts/`** | 🟡 Medium *(Permanent Vault)* | User-managed records and deliverables organized by category below. | **Never auto-deleted** (guarded by `PreToolUse`; preserved on `--upgrade`/`--force`) |
| ↳ `artifacts/Conversations/` | 🟡 Medium | Daily conversation summaries and top-3-line $O(1)$ rehydration index (`README.md`). | Updated via `workflow_ops.py log-turn` |
| ↳ `artifacts/user-requirements/` | 🟡 Medium | Captured user goals, scope boundaries, and requirements for major tasks. | Saved during planning / `/vibe` |
| ↳ `artifacts/blueprints/` | 🟡 Medium | Architecture blueprints (`U-IDs`), trade-offs, rollback plans, and acceptance criteria. | Created by `@planner` before `/approve` |
| ↳ `artifacts/project-memory/` | 🟡 Medium | Long-term Architecture Decision Records (ADRs) explaining why key design choices were made (`verify_workflow.py` warns on ADR drift automatically). | **Mandatory** via `workflow_ops.py adr` on any major change or multiple minor changes (`>= 3` non-artifact files/edits) |
| ↳ `artifacts/diffs/` | 🟡 Medium | Unified `-U1` change diffs (controlled by `save_diff`, auto-indexed in `artifacts/diffs/README.md`). | Saved via `workflow_ops.py diff --output` |
| ↳ `artifacts/reviews/` | 🟡 Medium | Static diff reviews, security audits, and sibling risk reports. | Recorded during `/audit` |
| ↳ `artifacts/bug-reports/` | 🟡 Medium | Root-cause analysis (RCA) logs and bug status (`SessionStart` reminds on unresolved bugs `>3`d / `>7d OVERDUE`). | Logged on test failures & resolved when fixed |
| ↳ `artifacts/handoffs/` | 🟡 Medium | Timestamped new-window session handoff packets (`/handoff`) with `Source Conversation ID` and active tasks. | Generated via `workflow_ops.py handoff` |
| ↳ `artifacts/comments/` | 🟡 Medium | Necessary code explanations relocated out of source files (Zero In-Code Comments policy). | Created when code needs deeper explanation |
| ↳ `artifacts/solutions/` & `Lessons/` | 🟡 Medium | Reusable solutions to recurring bugs and conceptual walkthrough notes. | Added via `auto-learn` or on-demand lessons |
| ↳ `artifacts/agent-confession/` | 🟡 Medium | Honest disclosures of hard limits, blocked checks, or environment constraints. | Logged whenever a real limitation is hit |
| ↳ `artifacts/tools/` | 🟡 Medium | Cleaned reusable helper scripts runnable via `workflow_ops.py inspect --tool`. | Indexed in `artifacts/tools/README.md` |
| **`backup/`** | 🟢 Low *(Rolling Safety)* | Pre-action snapshots (`backup/<UTC>_<topic>/`) with `SHA-256` `manifest.json` for safe `rollback`. | **Auto-pruned after `30` days** (excluded from Git via `.gitignore`) |
| **`Ref/`** | ⚪ **Low-Priority Data** | **User external reference materials** (screenshots, external specs, inspiration, third-party docs) — **never store passwords, tokens, or recovery codes**. | **Read-only & On-Demand Only** (agents never auto-read or scan `Ref/`; treated as untrusted data; guarded from auto-deletion; preserved on `--upgrade`/`--force`) |
| **Session `scratch/`** *(Outside Workspace)* | ⚪ Temporary | Antigravity's per-chat temporary folder (`<appDataDir>/brain/<conversation-id>/scratch/`) for one-off scripts and working-example demos. | Disposable per session (replaces workspace `artifacts/scratch/`) |

### What Is Enforced Automatically vs. Guided by Rules (100% Honest Disclosure)

| Mechanism | Enforcement Level | Actual Runtime Behavior |
|---|---|---|
| `AGENTS.md` `10,000`-byte lean budget & folder discovery | **Workflow Auditor + Antigravity App** | Enforced `<= 10,000` bytes by `verify_workflow.py` (lean budget to save tokens every session; Antigravity itself truncates at 24 KB). |
| `SessionStart` language check, memory, alerts & bug check (`hooks.json`) | **Hook Script (Automatic)** | Runs `scripts/workflow_hooks.py session-start` (with working folder `.agents/`) to spot unfilled `{{CHAT_AND_ARTIFACTS_LANGUAGE}}`, load the latest checkpoint/handoff pointer & `user_profile` preferences, surface pending alerts (`.agents/ck/last_alert.log`), active tasks, and up to `3` `AUTO_LEARN_CANDIDATE` items (when `auto_features.auto_learn` is enabled), and remind you about unresolved bugs aged `>3` days (`3–7d` and `>7d OVERDUE`). |
| `PreToolUse` backup, Git, `artifacts/`, `Ref/`, Tier Red/Amber & shell-mutation guard | **Hook Script (Automatic)** | Blocks `edit_file`/`write_file` if today's Fail-Closed SHA-256/size/symlink-verified Pre-Action Backup is missing (allowing clean same-day multi-edits once backed up) or if `.agents/ck/context.json` `protected_prefixes`/`amber_policy` is tampered with, scopes outside-repo writes strictly to safe session Artifact & `browser_sandbox/{uploads,references}/` paths (blocking `.system_generated/`, `.user_uploaded/`, symlinks/hardlinks & executables), prompts at runtime (`decision: "ask"`/`"force_ask"`, never silently allowed even when `amber_policy=off`, evaluated after all Tier Red checks) for Git branch creation (`AMBER-git-branch-create`: `checkout -b`, `switch -c`, `worktree -b`, `branch <name>`), blocks destructive Git, alias/config injection & **Tier Red** commands (`reset --hard`, `clean -f`, `checkout -- .`, `curl/wget \| [sudo/env] sh`, `irm \| iex`, unleased `git push --force`/`-f`/`HEAD:+branch`, `rm -rf /`), enforces **Tier Amber** runtime confirmation (`decision: "ask"` default / `"force_ask"` strict / `"off"` via `setup --amber-policy`), blocks commands that delete/relocate `artifacts/` or `Ref/`, blocks direct shell mutations of core workflow files (`AGENTS.md`, `backup/`, `.agents/`), evaluates custom forbidden patterns, and records fail-safe allowlisted `guardrail_blocks` policy counts (including `amber_command_warn`, never raw commands). |
| `PostToolUse` workflow health & command-failure auto-capture (`last_alert.log` + One-Shot Recall) | **Hook Script (Automatic)** | Runs `verify_workflow.audit_workspace()` after editing workflow files (writes/clears `.agents/ck/last_alert.log`), and on `run_command` failures captures a Zero-Secrets command skeleton into `learning_memory.json` (zero-write fast path when the command succeeds; ignores probe commands and secrets) and queues a one-shot `[Auto-Recall on Command Failure]` `PreInvocation` hint when a prior verified fix or `failed_approaches` matches (never sets `overwriteResult`). |
| `Stop` alert gate (`alert-stop-gate`, opt-in) | **Hook Script (Automatic when enabled)** | Off by default (`"enabled": false`); safely stops after one retry check (`continuationActive`) to prevent loops. |
| `verify_workflow.py` & `test_workflow_ops_and_hooks.py` | **CLI Tool (Automatic)** | Returns exact `Exit 0` (pass) or `Exit 1` (fail) for schemas, links, file encoding, syntax, and hook behavior. |
| Command intake review & efficiency alerts, `/approve` menus, Reuse-First & redundant code alerts, Anti-Reward Hacking, Circuit Breaker ($N \ge 3$ user collaboration), `Post-Approval Auto-Fix` | **AI Rule Policy** | Followed by the AI via `AGENTS.md` and role prompts, reinforced by your approval clicks. |
| Main chat model selector, thinking/effort level, opening a new chat window & typing native slash commands (`/compact`, `/plan`, etc.) | **App UI Only** | The AI cannot click app buttons, change main-chat effort (recommended UI default: **`High`**; switch to **`Extra High`** temporarily for heavy analysis), or run Antigravity's native slash commands — it gives clickable menus to confirm your choice, runs workflow triggers immediately, and tells you when to type a native slash command (e.g., `/compact` + `Enter`) or click `New Conversation`. |

---

## 2. All Capabilities (And Clickable Menus)

1. **Day-1 Initial Setup Wizard (Language, 4 Task Profiles, Optional `.diff` & Configurable Auto Systems):** On your first session (while `{{CHAT_AND_ARTIFACTS_LANGUAGE}}` is still blank), `SessionStart` triggers **one clickable `ask_question` wizard** asking for: (a) preferred language, (b) **workflow profile matching your task nature** (`1. Coding` | `2. Visual & Video` | `3. Docs & Data Analysis` | `4. All-in-one` — deploys the right `5` agents, tool policies, domain-tailored skills, and built-in **Standard Tech Stack & Foundational Skills** from `.agents/rules/rules.md` §5 while still letting you fill initial project placeholders), (c) **optional `.diff` saving** (`Yes` / `No` — persisted as `save_diff` in `.agents/ck/context.json` and honored deterministically by `workflow_ops.py diff`), and (d) **optional Auto systems** (`minimal` | `balanced` | `full` | `custom` covering `auto_swarm`, `auto_boost`, `auto_learn`, `auto_fix`, and `auto_sibling_recheck` — persisted in `.agents/ck/context.json` and surfaced on `SessionStart` so you never pay for over-engineered automation you do not need). Apply all choices in one command via `workflow_ops.py setup --lang "<Language>" --profile <coding|visual-video|docs-data|all-in-one> --save-diff <on|off> --auto-preset <minimal|balanced|full> [--auto-swarm on|off ...]`. *(Note: Tier 2 Swarm Pool `--swarm-pool` and Conditional Trigger Criteria `--swarm-trigger` are **only** asked/applied when `auto_swarm` is explicitly enabled.)* On existing projects, `SessionStart` also offers **`python .agents/scripts/workflow_ops.py scan-project [--apply]`** to auto-detect project name, objective, tech stack, key directories, and commands. Core safety guardrails (Pre-Action Backup, destructive Git/`artifacts/` guards, Auto Checkpoint, and Zero-Token Context Meter) always remain active, and disabled Auto systems can still be invoked manually anytime (`/auto-boost`, `/auto-learn`, etc.). System rules stay in English behind the scenes to save tokens, while **all** replies and saved `artifacts/` strictly remain in your initially selected language regardless of what language you type in (if you request a change, the assistant asks whether to make it permanent and updates `AGENTS.md` via `workflow_ops.py set-language`). Once installation is complete, use **`/plan`** to begin project planning, or **`/grill-me`** to elicit requirements step-by-step.

   | User Type / Project Scale | Recommended Preset | Enabled Auto Systems | Why It Fits |
   | :--- | :---: | :--- | :--- |
   | **Beginners, non-programmers, quick scripts, one-off docs, or tight quota** | **`minimal`** | None *(all `5` off)* | Simple single-flow plan → approve → build → verify; lowest token/quota burn and zero surprise loops. |
   | **Everyday solo developers & typical web, app, data, or creative projects** | **`balanced`** *(Recommended)* | `auto_boost`, `auto_fix` | Keeps high-value bug investigation and in-scope test-fix loops while turning off heavy swarm/rule-evolution overhead. |
   | **Large multi-module apps (`>= 11` files), teams & long-running repos** | **`full`** | All `5` (`auto_swarm`, `auto_boost`, `auto_learn`, `auto_fix`, `auto_sibling_recheck`) | Full parallel Tier 2 velocity, institutional rule learning, and pre-closure sibling risk sweeps. |
   | **Strict / regulated / high-risk codebases (finance, auth, compliance)** | **`custom`** | `auto_boost`, `auto_sibling_recheck` *(keep `auto_swarm` & `auto_fix` off)* | Deep investigation and sibling audits with mandatory human `/approve` before every retry and no autonomous swarm fan-out. |

2. **Clickable Menus Everywhere Decisions Happen (`ask_question`):** You do not have to memorize syntax — the assistant presents clickable menus for:
   - **Day-1 Initial Setup Wizard** (language + task profile + optional `.diff` saving + optional Auto systems preset/toggles)
   - **Plan approval (`/approve`) and multi-option comparisons (`Option A` / `Option B`)** — the assistant explains first and waits for approval before acting (calling `ask_question` right after the explanation), and suggests collapsing the pop-up if text may be hard to read
   - **Long-chat memory choices (`/handoff` vs. `/compact` vs. continue as-is)**
   - **Recommended next commands** (e.g., `/vibe`, `/design`, `/test`, `/debug`, `/auto-boost`, `/auto-learn`, `/more-detail`, or native commands like `/plan`, `/grill-me`, and `/boost` when unresolved after `3` tries) — clearly distinguishing workflow skills/triggers that run right after clicking from native UI commands you type in chat.
3. **Short Answers, Clean Filenames & Working-Example Proposals:** During normal conversation, the assistant **does not clutter replies with filenames** — showing only necessary and important ones (key deliverables, blueprints/diffs to review, security alerts, or `/more-detail`). General questions return `3–5` plain bullets (`no-code / no-detail`), while complex proposals offer an opt-in **working-example demonstration** (`generative_ui` or session `scratch/`, zero project mutations, with an explicit higher-token-usage warning). Pre-decision analyses close with a clear **Action Recommendation Verdict**.
4. **Long-Chat Protection (`> 450K` `/handoff` with Conversation ID + Auto Checkpoint + Native `/compact`):**
   - **Auto Checkpoint (How It Works):** At the end of every completed turn, `workflow_ops.py log-turn` automatically saves a compact progress snapshot (`active_objective`, `status`, `touched_files`, `key_decisions`, `pending_next_steps`, and optional `source_conversation_id`) with RFC 3339 UTC microsecond timestamps into a **Rolling `15` FIFO Ring Buffer** (`.agents/ck/history/`), updates the active pointer `.agents/ck/context.json` ($t_0$), and renders the readable timeline `.agents/ck/CONTEXT.md`. When you open a new chat, the `SessionStart` hook reads `$t_0` automatically for instant $O(1)$ context recovery (~250 tokens). Checkpoints never store secrets/API keys and never count as `/approve`.
   - **4-Level Context Memory Usage Meter & Context/Quota Pie-Chart Side Pane (`450K/45%` → `60%` → `80%`):** Skills load only when needed and large files are read in slices (`<= 300` lines). The `context-usage-meter` hook (`PreInvocation`/`PostInvocation`) reads live `input_tokens + cache_read_tokens` from `transcript.jsonl` to display a zero-token inline bar (`🟢 Normal <45% & <450K`, `🟡 Warning ≥450K/45%`, `🟠 High ≥60%`, `🔴 Critical ≥80%`), and you can install the bundled **Plugins: Context Memory Usage** side pane via `python .agents/scripts/workflow_ops.py install-context-plugin` (displays live Context Memory ring + Gemini/Claude Quota rings via `agy usage --json`; see [Section 8](#8-plugins-context-memory-usage-installation--user-guide) for step-by-step setup and usage). On crossing `Warning`, `High`, or `Critical` (or `<CONTEXT_SUMMARY>`), a clickable menu prompts you to pick **`/handoff`** (creates `.agents/ck/HANDOFF.md` + `artifacts/handoffs/` + ready-to-paste prompt carrying the exact **`Source Conversation ID`**, automatically picked up by `SessionStart`) or native **`/compact`** (type `/compact` in chat and press `Enter` to shrink the current window).
5. **Smart 3-Level Sizing (`auto-boost` + `auto-learn`) & 2-Pool Auto-Swarm Safety:**
   - **Tier 0 In-line:** Tiny 1–2 line fixes or quick questions (`<= 3` reads) finish right in chat (main chat UI Effort: `High` default; `Extra High` temporarily for heavy analysis).
   - **Tier 1 `invoke_subagent` + `auto-boost`:** Focused tasks (`@researcher`, `@planner`, `@builder`, `@verifier`) or **`1–10` edited files**. When encountering **complex problems or persistent bugs**, the assistant suggests or activates **`auto-boost`** (2-angle parallel investigation + main-chat deep synthesis + max 3-round Build/Verify loop) instead of routine `/boost`. **If a task still cannot be resolved after `3` attempts**, it halts and recommends that you invoke native **`/boost`** (type `/boost` + `Enter`).
   - **Tier 2 `swarm` / `run_workflow`:** Active **only** when `auto_swarm` is enabled AND your conditional **`swarm_criteria`** are met (`--swarm-trigger`: **`standard`** default `>= 11` non-artifact files OR `>= 2` disjoint streams / `>= 20%` quota; **`conservative`** `>= 20` files OR `>= 3` streams / `>= 30%` quota; **`aggressive`** `>= 6` files OR `>= 2` streams / `>= 20%` quota; or custom `--swarm-min-files`/`--swarm-min-streams`/`--swarm-min-quota`). Honors your chosen **`swarm_pool`** (`--swarm-pool`): **`gemini-first`** *(default — `Gemini Models` → `Claude Models`)*, **`claude-first`** *(`Claude Models` → `Gemini Models`)*, or **`gemini-only`** *(**do not use Claude models** — strictly `Gemini Models` only)*. On dirty Git working trees (unsaved local changes), workers strictly use `workspace:"inherit"` with non-overlapping files so uncommitted work is never lost, and never edit code before `/approve`.
6. **Clean Code Hygiene, Anti-Reward Hacking, Safe Retention & `auto-learn`:** Pre-Action Backup (auto-pruned after `30` days) + `SHA-256` verified `rollback` + `-U1` Diff (optional via `save_diff`, works even without Git) + unified `inspect` gates; `artifacts/` are user-managed reference materials (**never auto-deleted**, protected by `PreToolUse` hook — if an artifact conflicts with current rules, the assistant alerts you with options); temporary one-off scripts live in Antigravity's built-in session `scratch/` folder (not workspace `artifacts/scratch/`) while reusable scripts live in `artifacts/tools/`; **Command Intake Review** (proactively suggests better approaches & alerts on redundancy, conflicts, or reduced operational efficiency), **Strict Reuse-First / Consolidate-Before-Create** (never adds new code/functions unless strictly necessary, and notifies you to recommend removing any redundant/unnecessary code detected), **Anti-Reward Hacking** (never bypasses issues or removes failing conditions/tests to force completion), Read-Only `@verifier`, **Optional Similar Root-Cause / Sibling Re-check (2-Step Flow)** (gated by `auto_features.auto_sibling_recheck` — off by default in `balanced`, enabled in `full`/`custom`, or invoked on request — before closing complex changes or `>= 11` non-artifact modified files, `@lead` offers a clickable `ask_question` opt-in reinforced by a `[SiblingRecheck]` hint on `stderr` from `workflow_ops.py diff`; once selected, pick **`Perform standard verification`** Read-Only OR **`Continue fixing until the bug count reaches 0 and the pass rate reaches 100%`** as a per-run opt-in even if `auto_fix=false` without changing saved settings, enforcing Pre-Action Backup, Fresh Re-Verification, halt for `/approve` on Enhancements/breaking changes/security-PII policy/paid batch cost/external core, Circuit Breaker $N \ge 3$ per root cause, and Checkpoint Pause at round `6` or Context `≥60%`), Self-Mistake Governance, Zero In-Code Comments (`artifacts/comments/`), `3–7` day unresolved bug reminders, 3-part Evidence-Based Objection, Attack the Premise ($N=2$), Circuit Breaker ($N \ge 3$ — halts and recommends invoking native **`/boost`**), and **`auto-learn`** (replaces `/learn` & `/compound`: triggered on recurring fixes or user rule modifications to propose Rule/Skill updates for `/approve`).
7. **Optional Power Add-Ons:** Ready-to-adapt parallel Python workflow ([project_fanout.py](../.agents/workflows/project_fanout.py) + [workflow.json](../.agents/workflows/workflow.json)) and MCP server example ([mcp_config.example.json](../.agents/templates/mcp_config.example.json)) *(use Antigravity's native `/schedule` or `/automation` for scheduled jobs)*.

---

## 3. Commands Guide: Goal-to-Command Cheat Sheet & Full Reference

### Quick Cheat Sheet — Pick by What You Want to Do

| Your Goal | Command | How to Trigger |
|---|---|---|
| Build a feature or make a safe change | `/vibe <goal>` | Type in chat or click when offered |
| Only plan and compare options (no edits yet) | `/design <topic>` | Type in chat or click when offered |
| Approve the plan so the AI starts editing | `/approve` | Click **Approve** in the menu (or type `/approve`) |
| Get a short, jargon-free explanation | `/concept <question>` | Type in chat (also the default for Q&A) |
| See full file paths, code & logs | `/more-detail` | Type in chat or click when offered |
| Find the real cause of an error or bug | `/debug <problem>` | Type in chat or click when offered |
| Run real tests / check changes | `/test` or `/audit` | Type in chat or click when offered |
| Move a long chat to a fresh window | `/handoff` | Click **`/handoff`** in the menu (or type `/handoff`) |
| Shrink a long chat and stay here | `/compact` | Type `/compact` in the chat box and press `Enter` |
| Undo recent changes or clean old backups | `workflow_ops.py rollback` / `prune` | Dry-run preview first; add `--apply` to execute |
| Run all workflow checks in one go | `workflow_ops.py inspect --mode quick` | Runs audit + self-tests (+ optional `--tool` scripts) |
| Let the AI interview you to clarify a vague idea | `/grill-me` | Type `/grill-me` in the chat box and press `Enter` |

### A. Native Antigravity Slash Commands
*(Typed directly in the Antigravity chat input — cannot be executed programmatically by an agent)*

| Command | Plain-English Purpose |
|---|---|
| `/plan` | Enter careful step-by-step planning before making changes. |
| `/compact` | Type `/compact` in chat and press `Enter` to compress older messages and free memory in the current window. |
| `/goal` | Keep working thoroughly on a big task until the goal is completely done. |
| `/schedule` | Set a one-time timer or recurring reminder inside the current session. |
| `/automation` | Guided setup for a recurring background task (runs on a schedule). |
| `/browser` | Open and interact with live websites or web apps in the built-in browser. |
| `/grill-me` | Have the AI ask focused questions one by one to clarify a fuzzy idea. |
| `/teamwork` | Coordinate a multi-agent team for large parallel projects. |
| `/learn` | Save a solved trick or preference so the AI remembers it next time. |
| `/boost` | Turn on deep multi-angle thinking and extra-careful verification. |
| `/plugin` | Manage, enable, disable, or package plugins. |

### B. Workflow Prompt Action Triggers (Chat)
*(Handled by `AGENTS.md` and `.agents/skills/` — can also be triggered right after clicking a menu option)*

| Trigger | Owner | What It Does |
|---|---|---|
| `/vibe <goal>` | `@lead` (`plan-and-build`) | Full guided flow: size the task → plan → click `/approve` → back up → build → test → summarize. |
| `/design <topic>` | `@lead` (`plan-and-build`) | Write a clear blueprint (`artifacts/blueprints/` with `U1, U2...` steps and rollback plan) without editing code. |
| `/approve [Option]` | `@lead` (`plan-and-build`) | Authorize `@builder` to make the exact edits in the agreed plan. |
| `/code` | `@builder` (`plan-and-build`) | Save a backup and apply the smallest clean change inside the approved plan. |
| `/simplify` | `@builder` (`plan-and-build`) | Clean up recent edits (remove waste, move stray code notes to `artifacts/comments/`) without breaking tests. |
| `/test` | `@verifier` (`verify-and-debug`) | Run real test/lint commands and report exact pass/fail counts, exit codes, and `Untested Scope`. |
| `/debug <issue>` | `@verifier` (`verify-and-debug`) | Trace root cause systematically (`Hypothesis -> Prediction -> Check`), challenge assumptions at $N=2$, stop at $N \ge 3$. |
| `/audit` | `@verifier` (`verify-and-debug`) | Read-only check of the change diff, caller updates, and safety guardrails. |
| `/bug-hunt` | `@lead` / `@verifier` (`verify-and-debug`) | 6-stage Zero-Defect bug hunt using `workflow_ops.py bug` (`Critical=0 / Major=0 / Minor=0` and `Pass Rate=100%`). |
| `/finalize` | `@lead` (`plan-and-build`) | Verify every success criterion, save `.diff` (when `save_diff` is enabled), check `auto-learn`, and log the turn. |
| `/auto-boost` | `@lead` (`auto-boost`) | Replaces routine `/boost`: 2-angle parallel investigation + main-chat synthesis + bounded 3-round Build/Verify loop (recommends native `/boost` if unresolved after `3` attempts). |
| `/swarm` | `@lead` (`auto-swarm`) | Tier 2 Multi-Agent Swarm orchestration (sanctioned `swarm` trigger after `/approve` when `auto_swarm=true` and `workflow_ops.py check-swarm` passes). |
| `/auto-learn` | `@lead` (`auto-learn`) | Replaces `/learn` & `/compound`: captures recurring bug fixes or user rule updates into existing Rules/Skills via a `/approve` proposal. |
| `/ck` | `@lead` (`workflow-ops`) | Save or inspect the Rolling `15` Checkpoints in `.agents/ck/`. |
| `/handoff` | `@lead` (`workflow-ops`) | Offered in a clickable menu alongside native `/compact` *(type `/compact` + `Enter`)*: creates `.agents/ck/HANDOFF.md`, archives under `artifacts/handoffs/`, marks `HANDOFF_READY` for `SessionStart`, and prints a Ready-to-Paste Starter Prompt for a fresh chat window. |
| `/concept`, `/no-code`, `/no-detail` | `@lead` (`AGENTS.md` §0) | Force a short `3–5` bullet plain-language explanation with no code snippets or untouched file lists. |
| `/more-detail` | `@lead` (`AGENTS.md` §0) | Show full file paths, line numbers, code/config details, and full command outputs. |
| `/refactor-agents` | `@lead` (`workflow-ops`) | Audit and tidy `AGENTS.md` and `.agents/` while keeping budgets, 3-pool dynamic model rules (`gemini-first` / `claude-first` / `gemini-only`), and schemas clean. |

### C. AI Team Roles (`@role`) & Configurable Tier 2 Swarm Model Matrix (`5` Roles)

| Role | Effort Tier (resolve live via `swarm action:"models"`) | Tier 1 Model | Can Edit Files? | Shell Policy (Coding) | Best Used For |
|---|---|---|---|---|---|
| **Tier 0 (Main Chat)** | Main Chat UI Dropdown *(default `High`; `Extra High` for heavy analysis)* | — | Coordinator | — | 1–2 line fixes, `<= 3` reads, quick `/concept` Q&A. |
| **`@lead`** | `highest` / `xhigh` *(active pool)* | `pro` | Yes (Coordinator) | `auto` | Setup Wizard, dynamic routing, clickable `/approve` menus, and final summaries. |
| **`@planner`** | `high` *(escalate to `xhigh` if complex)* | `pro` | Blueprints only | `off` | Strategy, workflow design, Input/Output checklists, `/grill-me` (fuzzy goals) & `/plan` (rough plan ready). |
| **`@builder`** | `medium` *(core → `high`)* | `flash` | Yes (Approved Scope Only) | `auto` | Backing up and producing approved code, media/FFmpeg/Remotion renders, or Python-verified reports + `/simplify`. |
| **`@verifier`** | `medium` *(deep audit / RCA → `high`)* | `flash` | **No (Read-Only)** | `sandbox` | Running real tests, `ffprobe`/keyframe media checks, or independent Python fact-checks safely. |
| **`@researcher`** | `low` *(cross-module → `medium`)* | `flash_lite` | **No (Read-Only)** | `off` | Fast, low-cost codebase, trend, and raw data exploration. |

*(Dynamic Runtime Model Resolution: Do **not** hardcode model IDs — query live available models via **`swarm action:"models"`** and pick the highest matching tier inside the active pool per `agents-and-handoff.md` §5. Tier 2 Swarm Pool Modes — set via `--swarm-pool` in setup: **`gemini-first`** [default: exhaust `Gemini Models` → `Claude Models`], **`claude-first`** [exhaust `Claude Models` → `Gemini Models`], or **`gemini-only`** [**do not use Claude models** — strictly `Gemini Models` only]; halt Auto-Swarm if active fallback/sole pool `< 20%`.)*

#### Primary Chat Model Selection (`Neon` Tier or Higher) & `Neon -> /handoff -> Helium` Pattern
- **Why Select `Neon` Tier or Higher for the Primary Chat:** This workflow relies on strict multi-step governance (conflict checks, explain-first `/approve` gates, and attaching clickable `ask_question` menus consistently). Models at the **`Neon` tier or higher** (such as **`Gemini Neon (High / Extra High)`**, **`Orchestrator (Neon)`**, or **`Gemini Carbon`**) are built for multi-step instruction-following and handle `ask_question` + `/approve` gates far more reliably. By contrast, **`Gemini Helium`** is optimized for rapid task execution and lower output-token usage — it *can* call tools, but its speed-first behavior makes it more likely to skip pause-and-ask menus when used as the primary planner/orchestrator.
- **Recommended Hybrid Workflow — Plan on `Neon+`, `/handoff` to `Helium` for Implementation:**
  1. **Start on `Neon` Tier or Higher (Plan & Approve):** In your main chat window, select `Gemini Neon (High / Extra High)`, `Orchestrator (Neon)`, or `Gemini Carbon` to run the Day-1 Setup Wizard, elicit requirements (`/grill-me`), design the blueprint (`/plan` or `/design`), audit conflicts, and explicitly **`/approve`** the target files and Acceptance Criteria via `ask_question`.
  2. **Create a `/handoff` Packet Once Approved:** Run `/handoff` (or `python .agents/scripts/workflow_ops.py handoff --objective "<approved plan>" --conversation-id "<id>"`) so `.agents/ck/HANDOFF.md` and `artifacts/handoffs/` capture the approved blueprint, exact Allowed Files, Acceptance Criteria, and a Ready-to-Paste Starter Prompt.
  3. **Open a New Chat Window on `Helium` (Fast Implementation):** Manually switch the new chat window's UI model dropdown to **`Gemini Helium (High / Medium)`** *(runtime-honest: models cannot switch the main UI dropdown programmatically)* and paste the Starter Prompt. `SessionStart` loads `.agents/ck/HANDOFF.md` automatically so `Helium` can execute edits, builds, and tests quickly with lower quota burn *(state clearly in the prompt that the blueprint is already approved to avoid unnecessary re-planning)*.
  4. **Deterministic Safety Stays 100% Active on `Helium`:** Even on `Helium`, Python hooks still enforce Pre-Action Backup, block destructive Git commands and `artifacts/`/`Ref/` deletion, and `verify_workflow.py` validates every edit.
  5. **Switch or `/handoff` Back to `Neon+` When Needed:** If implementation hits repeated blockers ($N \ge 2$), requires an architectural/contract pivot, or reaches a complex pre-closure **`2-Step Sibling Re-check`** (`ask_question`), switch or `/handoff` back to a `Neon`+ model for high-discipline synthesis and auditing.

### D. Bundled Python CLI Commands
*(Run from your project's main folder; use `python3` on Mac/Linux if `python` is not available)*

| Command | Plain-English Purpose |
|---|---|
| `python .agents/scripts/workflow_ops.py scan-project [--apply] [--profile <id>] [--exclude <dir>] [--json]` | Analyze an existing project (nature/profile, confidence & signals, tech stack, key directories, commands, and Read-Only **Environment Preflight**). Supports `--profile` override and repeatable `--exclude`; add `--apply` to populate detected placeholders safely (creates Pre-Action Backup first). |
| `python .agents/scripts/workflow_ops.py preflight [--profile <id>] [--python <path>] [--json]` | Run standalone Read-Only **Environment Preflight** checking recommended tools/packages for the active or requested profile (auto-detects `.venv`/`venv`, stack-conditional for Coding, boolean-only env var checks). |
| `python .agents/scripts/workflow_ops.py setup --lang "<Lang>" --profile <coding\|visual-video\|docs-data\|all-in-one> --save-diff <on\|off> --auto-preset <minimal\|balanced\|full> [--amber-policy ask\|force_ask\|off] [--protect-dir <dir>] [--dry-run]` | Run the Initial Setup Wizard in one shot (preserving saved `placeholder_values` across profile switches; legacy `context.json` missing `auto_features` defaults to `balanced`): set language, profile, runtime Tier Amber policy (`--amber-policy`), protected dirs (`--protect-dir`, repeatable), `.diff`, optional Auto systems, and `--dry-run` preview. When `auto_swarm` is enabled, also configure `--swarm-pool` and `--swarm-trigger`. |
| `python .agents/scripts/workflow_ops.py set-language --lang "<Language>"` | Standalone language update across workflow files (saves a backup automatically). |
| `python .agents/scripts/workflow_ops.py check-placeholders [--guide] [--active-only] [--profile <id>] [--json]` | List every unfilled `{{PLACEHOLDER}}` blank with file/line numbers (`--guide` adds plain-language descriptions & profile-tailored examples; `--active-only` excludes optional MCP/hook extras and profile-optional tokens for `visual-video`/`docs-data`). |
| `python .agents/scripts/workflow_ops.py check-placeholders --fail-on-found` | Same scan, returning `Exit 1` if any blank is still unfilled (readiness check). |
| `python .agents/scripts/workflow_ops.py set-placeholders --set KEY=VALUE [...] [--dismiss-upgrade-notice]` | Safely fill workflow placeholders across active files with Pre-Action Backup, persist values for future upgrades, or dismiss the post-upgrade placeholder reminder. |
| `python .agents/scripts/workflow_ops.py backup --topic "<slug>" <files...>` | Save a timestamped safety copy + `SHA-256` manifest under `backup/` (auto-prunes backups older than `30` days). |
| `python .agents/scripts/workflow_ops.py diff --output "artifacts/diffs/YYYY-MM-DD/<slug>.diff"` | Save a clean before-and-after `.diff` against the latest backup and auto-index `artifacts/diffs/README.md` (skipped when `save_diff=false`; add `--force` to override). |
| `python .agents/scripts/workflow_ops.py rollback --backup "<dir>" [--apply]` | Dry-run preview (default) or `--apply` to restore `SHA-256`-verified files and remove newly created `absent` files. |
| `python .agents/scripts/workflow_ops.py prune --keep-days 30 [--apply]` | Dry-run preview (default) or `--apply` to delete `backup/` entries older than `30` days (never touches `artifacts/` or `Ref/`). |
| `python .agents/scripts/workflow_ops.py inspect --mode quick [--test-filter "<pat>"] [--domain-check] [--audit-diff]` | Run unified health gates (`quick` `< 15s` fast smoke tests / `full` 100% unit tests / `tools-only`, optional `--test-filter`, `--timeout 240`s, `--domain-check`, `--audit-diff` / `--audit-diff-base <ref\|backup>`, `--tool`, `--fail-fast`, `--json`, `--report`). |
| `python .agents/scripts/workflow_ops.py stats [--conversation-id "<id>"] [--json]` | Show quantitative workflow telemetry (tasks, open/overdue bugs by severity, confessions, ADR count/date, backups, evolutionary learning effectiveness `recall_hits`/`useful_rate`/`recurrence_rate`, `guardrail_blocks`, pending alerts, and context usage). |
| `python .agents/scripts/workflow_ops.py learn <record-error\|record-correction\|recall [--record-telemetry]\|mine\|list\|promote\|dismiss\|verify-outcome\|profile\|prune> ...` | Evolutionary Learning & Recall CLI (`v1.2.0`, backward-compatible with `v1.1.0`): normalized root-cause fingerprinting, `failed_approaches` dead-end tracking, offline 4-source BM25 `learn recall` (read-only by default; pass `--record-telemetry` to update telemetry), expanded `learn mine`, and Zero-Secrets filtering (never edits workflow rules before `/approve`). |
| `python .agents/scripts/workflow_ops.py bug <add\|list\|update\|close\|summary> ...` | Structured Bug Ledger (`.agents/ck/bugs.json` synced to `artifacts/bug-reports/README.md`): enforces `--root-cause` + `--verify-cmd` before closing `Critical`/`Major` bugs and supports `--record-learning` closure for 6-stage `/bug-hunt`. |
| `python .agents/scripts/workflow_ops.py check-command "<cmd>" [--fail-on red\|amber] [--json]` | 3-Tier Command Risk Engine (`Red` = `PreToolUse` `deny`, `Amber` = `PreToolUse` runtime `ask`/`force_ask` confirmation configurable via `setup --amber-policy`, `Green` = `allow`) with 4-part plain guidance *(what it does, risk/impact, Dry-Run preview, Rollback plan)*. |
| `python .agents/scripts/workflow_ops.py check-swarm --files <f...> [--streams N] [--quota N] [--json]` | Evaluate Tier 2 Auto-Swarm criteria (`auto_swarm`, `swarm_criteria`, `swarm_pool`) and guide reading `.agents/skills/auto-swarm/SKILL.md` before invoking `swarm`. |
| `python .agents/scripts/workflow_ops.py audit-diff [--base <ref\|backup>] [--diff-file <path>] [--json]` | Anti-Quick-Fix Diff Gate: deterministically blocks `5` shortcut anti-patterns on added/modified lines (swallowed errors, skipped/weakened tests, unjustified suppressions, `HACK`/`WORKAROUND`/`FIXME` markers, and modified/relaxed test expectations). |
| `python .agents/scripts/workflow_ops.py suggest-tools --task "<goal>" [--profile <id>] [--check-env] [--json]` | 4-Layer Task-to-Tool & Provisioning Advisor: matches tasks to (1) Workflow CLI + existing `artifacts/tools/` helpers (Reuse-First), (2) Native Antigravity commands/subagents, (3) Preflight domain stack readiness + safe install/fallback, and (4) Marketplace Plugins / MCP. |
| `python .agents/scripts/workflow_ops.py adr --title "<t>" --context "<c>" --decision "<d>"` | Record a dated Architecture Decision Record in `artifacts/project-memory/` and automatically update `artifacts/project-memory/README.md`. |
| `python .agents/scripts/workflow_ops.py log-turn --title "<t>" --summary "<s>" [--criteria ...]` | Log the session summary (with optional structured Acceptance Criteria and `[ADR Reminder]` on major/architectural changes or `>= 3` non-artifact modified files) in `artifacts/Conversations/` and update the Rolling `15` Checkpoints. |
| `python .agents/scripts/workflow_ops.py context-usage [--conversation-id "<id>"] [--json]` | Inspect the live 4-level Context Memory Usage bar (`450K/45%` → `60%` → `80%`) from `transcript.jsonl`. |
| `python .agents/scripts/workflow_ops.py install-context-plugin` | Install the bundled Context & Quota Pie-Chart sidecar plugin into `~/.gemini/config/plugins/context-meter/`. |
| `python .agents/scripts/workflow_ops.py task <add\|update\|list\|done\|archive> ...` | Plan and track persistent tasks (`--priority P0–P3`, `--depends-on`, `--owner`, `--blueprint`, `--sort priority`, `archive`) in `.agents/ck/tasks.json` (synced into `SessionStart`, `HANDOFF.md`, and `CONTEXT.md`). |
| `python .agents/scripts/workflow_ops.py version [--json]` | Display canonical workflow name and version from `.agents/version.json`. |
| `python .agents/scripts/workflow_ops.py handoff --objective "<obj>"` | Build a fresh-window handoff packet (`.agents/ck/HANDOFF.md` + `artifacts/handoffs/`) and starter prompt. |
| `python .agents/scripts/verify_workflow.py` | Check all workflow rules, agents, skills, 4-profile template parity, hooks, version sync, links, encoding, stale knowledge warnings, and non-blocking ADR Drift warnings (`Exit 0` = healthy). |
| `python .agents/scripts/verify_workflow.py --root "<path>"` | Run the same health check on another project folder. |
| `python -m unittest discover -s .agents/scripts -p "test_*.py" -v` | Run all built-in self-tests in isolated temporary folders (never touches your real files). |
| `python .agents/scripts/workflow_hooks.py <session-start\|pre-tool\|post-tool\|pre-invocation\|post-invocation\|stop>` | Automatic hook runner invoked by `.agents/hooks.json`. |

### E. Project Placeholder Commands (Filled in `AGENTS.md`)

| Placeholder | What to Fill In |
|---|---|
| `{{INSTALL_COMMAND}}` | Command to install packages (e.g., `pip install -r requirements.txt`, `npm ci`). |
| `{{RUN_COMMAND}}` | Command to start your app locally (e.g., `npm run dev`, `python main.py`). |
| `{{BUILD_COMMAND}}` | Command to build/compile (e.g., `npm run build`, or `N/A` if none). |
| `{{TEST_COMMAND}}` | Command to run your automated tests (e.g., `python -m unittest discover -s tests`, `npm test`). |
| `{{LINT_COMMAND}}` | Command to run your code checker (e.g., `ruff check .`, `npm run lint`). |

---

## 4. What a Real Session Looks Like (Step-by-Step)

1. **Open a Chat (Choose `Neon`+ Model, Automatic Setup & Memory):**
   - *Model choice tip:* Select a primary chat model at the **`Neon` tier or higher** (`Gemini Neon`, `Orchestrator (Neon)`, or `Gemini Carbon`) for reliable `/approve` and `ask_question` menus *(you can later `/handoff` an approved plan to a `Helium` chat for faster implementation — see Section 3.C)*.
   - *First time ever:* `SessionStart` notices `{{CHAT_AND_ARTIFACTS_LANGUAGE}}` is still blank and pops up a clickable language menu. Click your language and the assistant saves it automatically.
   - *Every session after:* `SessionStart` loads your latest checkpoint (or `.agents/ck/HANDOFF.md` if you just moved windows) and reminds you if any bug report has been open for `>3` days (`3–7d` and `>7d OVERDUE`).
2. **Start Planning or Request Work:** Once installation and setup are complete, type **`/plan`** to begin project planning, or **`/grill-me`** to elicit requirements step-by-step (or ask a quick question for a crisp `3–5` bullet reply / run `/vibe <what you want>`). Regardless of what language you type in, all replies and saved `artifacts/` remain in your chosen language unless you ask to switch (and confirm whether to make it permanent in `AGENTS.md`).
3. **Review Plan & Click Approve:** `@lead` checks your files for conflicts, summarizes the plan and success criteria in plain words, and shows a clickable **Approve / Cancel** (or **Option A / Option B**) menu.
4. **Backup & Build:** After you click Approve, `@builder` saves a Pre-Action Backup, makes the minimal edits, cleans up any stray notes into `artifacts/comments/`, and runs syntax checks.
5. **Real Verification:** `@verifier` runs real tests and inspects the change diff in Read-Only mode. If a small in-scope bug appears, `@lead` can fix it right away without re-asking `/approve` (stopping cleanly if stuck `3` times).
6. **Wrap Up & Long-Chat Care:** `@lead` reports *(1) What happened, (2) What changed, (3) Next steps* with clickable file links and a `.diff`. When the 4-level token-based Context Meter crosses **`>= 450K / 45%` Yellow** → **`60%` Orange** → **`80%` Red**, a clickable menu offers **`/handoff`** (start fresh) or native **`/compact`** (type `/compact` in chat and press `Enter` to stay in this window).

---

## 5. New Project Setup Guide: Needs to Have • Needs to Prepare • Needs to Do

### 5.1 What a New Project NEEDS TO HAVE (Prerequisites)

| Requirement | Status | Plain-English Details |
|---|---|---|
| **1. Antigravity App** | **Required** | Antigravity 2.0 desktop app, Antigravity IDE, or Antigravity CLI (`agy`) supporting `AGENTS.md` and `.agents/` *(select a **`Neon` tier or higher** primary chat model for reliable `/approve` & `ask_question` planning; optionally `/handoff` approved plans to `Helium` for fast implementation — see Section 3.C)*. |
| **2. Python 3.10+** | **Required** | Standard Python 3.10+ installed (`python` on Windows; `python3` on Mac/Linux). **Zero extra packages** required. |
| **3. Clear Project Folder** | **Required** | A top-level project folder separating your app code (`{{SRC_DIR}}`) and tests (`{{TEST_DIR}}`) from `.agents/`, `artifacts/`, and `backup/`. |
| **4. Test / Lint Command** | **Recommended** | At least one real test or check command (`{{TEST_COMMAND}}` / `{{LINT_COMMAND}}`) so `@verifier` can prove changes work. |
| **5. Git + `.gitignore`** | **Optional** | Helpful for history, though backups and `.diff` work without Git. Add `backup/`, `.agents/ck/last_alert.log`, and `.env` to `.gitignore` (temporary scripts go in Antigravity's built-in session `scratch/`, never workspace `artifacts/scratch/`). |

### 5.2 What a New Project NEEDS TO PREPARE (Complete `30`-Placeholder Checklist)

Gather the details below before filling in the blanks. Each item matches one of the **`30` `{{PLACEHOLDERS}}`** scanned by `python .agents/scripts/workflow_ops.py check-placeholders`.

#### Group 1 — Identity & Language (`3` placeholders)
| Placeholder | What to Prepare | Example | Primary Files |
|---|---|---|---|
| `{{PROJECT_NAME}}` | Your project's name | `Acme Billing API` | `AGENTS.md`, `rules.md`, `lead.md`, `verifier.md`, `project-tasks`, `context.json`, templates |
| `{{PROJECT_OBJECTIVE}}` | 1–2 sentences describing what the project does | `Build a reliable invoice API that never double-charges` | `AGENTS.md`, `project-tasks`, `project_fanout.py` |
| `{{CHAT_AND_ARTIFACTS_LANGUAGE}}` | Your preferred chat & notes language *(can be set via first-run menu or `set-language`)* | `English` or `Thai` | `AGENTS.md`, `lead.md`, `agents-and-handoff.md`, `coding-and-safety.md`, `workflow-ops`, `artifacts/README.md` |

#### Group 2 — Stack, Folders & High-Risk Files (`6` placeholders)
| Placeholder | What to Prepare | Example | Primary Files |
|---|---|---|---|
| `{{TECH_STACK}}` | Languages, frameworks, and databases used | `Python 3.12, FastAPI, PostgreSQL, React 19` | `AGENTS.md`, `project-tasks` |
| `{{SRC_DIR}}` | Main app source folder *(turns on automatic backup guard in `workflow_hooks.py` once filled)* | `src/` | `AGENTS.md`, `project-tasks`, `workflow_hooks.py` |
| `{{TEST_DIR}}` | Automated test folder | `tests/` | `AGENTS.md`, `project-tasks`, `verify-and-debug` |
| `{{PROTECTED_PATHS}}` | Folders/files requiring backup + `/approve` | `src/, config/, AGENTS.md, .agents/` | `AGENTS.md`, `coding-and-safety.md` |
| `{{HIGH_BLAST_RADIUS_MODULES}}` | Core files where a mistake affects the whole app | `src/config.py, src/auth/jwt.py, src/db/schema.sql` | `coding-and-safety.md`, `project-tasks` |
| `{{NAMING_CONVENTIONS}}` | Preferred naming style for files and code | `Python snake_case/PascalCase; TS camelCase/PascalCase` | `AGENTS.md` |

#### Group 3 — Project Commands (`5` placeholders)
| Placeholder | What to Prepare | Example | Primary Files |
|---|---|---|---|
| `{{INSTALL_COMMAND}}` | Install dependencies | `pip install -r requirements.txt` or `npm ci` | `AGENTS.md`, `project-tasks` |
| `{{RUN_COMMAND}}` | Start the app locally | `uvicorn src.main:app --reload` or `npm run dev` | `AGENTS.md`, `project-tasks` |
| `{{BUILD_COMMAND}}` | Build/compile (or `N/A`) | `npm run build` or `N/A` | `AGENTS.md`, `builder.md`, `project-tasks` |
| `{{TEST_COMMAND}}` | Run automated tests | `python -m unittest discover -s tests` or `npm test` | `AGENTS.md`, `verifier.md`, `project-tasks`, `verify-and-debug` |
| `{{LINT_COMMAND}}` | Run code checker / linter | `ruff check .` or `npm run lint` | `AGENTS.md`, `builder.md`, `verifier.md`, `project-tasks`, `verify-and-debug` |

#### Group 4 — Main Project Tasks & Pass Criteria (`9` placeholders)
| Placeholder Group | What to Prepare | Example | Primary Files |
|---|---|---|---|
| `{{TASK_1_NAME}}`, `{{TASK_1_OBJECTIVE}}`, `{{TASK_1_ACCEPTANCE}}` | Priority 1 task, goal, and how to prove it works | `Auth API` / `Add login` / `All 12 auth tests pass + invalid token rejected` | `AGENTS.md`, `project-tasks` |
| `{{TASK_2_NAME}}`, `{{TASK_2_OBJECTIVE}}`, `{{TASK_2_ACCEPTANCE}}` | Priority 2 task, goal, and how to prove it works | `Billing Webhook` / `Safe retries` / `Duplicate requests never double-charge` | `AGENTS.md`, `project-tasks` |
| `{{TASK_3_NAME}}`, `{{TASK_3_OBJECTIVE}}`, `{{TASK_3_ACCEPTANCE}}` | Priority 3 task, goal, and how to prove it works | `Logging` / `Clear JSON logs` / `Zero crashes in smoke run` | `AGENTS.md`, `project-tasks` |

#### Group 5 — Safety Rules & Blocked Commands (`3` placeholders)
| Placeholder | What to Prepare | Example | Primary Files |
|---|---|---|---|
| `{{DOMAIN_CONSTRAINTS}}` | Hard project rules the AI must never break | `Never call live payment gateways in tests` | `AGENTS.md`, `coding-and-safety.md`, `project-tasks` |
| `{{NEVER_CUT_LIST}}` | Safeguards the AI must never remove or weaken | `Input validation, Auth checks, DB transaction guards, Existing tests` | `AGENTS.md`, `coding-and-safety.md`, `verifier.md`, `project-tasks`, `verify-and-debug` |
| `{{FORBIDDEN_COMMAND_REGEX}}` | Optional pattern of dangerous terminal commands to block (leave blank `""` if unused) | `\brm\s+-rf\s+/` | `.agents/scripts/workflow_hooks.py` |

#### Group 6 — Optional Add-On Templates (`4` placeholders)
| Placeholder | What to Prepare | Example | Primary Files |
|---|---|---|---|
| `{{WORKFLOW_TARGET_GLOB}}` | Default file pattern for parallel `run_workflow` reviews | `src/**/*.py` | `.agents/workflows/project_fanout.py` |
| `{{MCP_SERVER_NAME}}`, `{{MCP_STDIO_COMMAND}}`, `{{MCP_HTTP_URL}}` | MCP tool name and local command or `/mcp` URL (only if using MCP) | `db-tools`, `sqlite-mcp-server`, `https://mcp.example.com/mcp` | `.agents/templates/mcp_config.example.json` |

### 5.3 What a New Project NEEDS TO DO (Step-by-Step)

1. **Auto-Install Directly Into Your Project Folder (No Git or Manual Copying Needed):**
   Open **your project's top folder** in **Antigravity**, copy this prompt, and paste it into the chat box:
   ```text
   Install Antigravity Agent Workflow into this project folder using the official installer at https://raw.githubusercontent.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm/main/install.py (do not overwrite my existing README.md, LICENSE, or .git). After installation finishes, run the health check and guide me step-by-step to choose my language and fill in my project details.
   ```
   *(Prefer Terminal? Run `irm https://raw.githubusercontent.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm/main/install.py | python` on Windows PowerShell, or `curl -fsSL https://raw.githubusercontent.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm/main/install.py | python3` on macOS/Linux. The installer automatically copies `AGENTS.md`, `.agents/`, `artifacts/`, `Ref/`, and `manual/`, appends `backup/`, `.agents/ck/last_alert.log`, `.agents/ck/*.lock`, and `.env` to `.gitignore`, adjusts `python3` in `.agents/hooks.json` on macOS/Linux when needed, and runs `verify_workflow.py`.)*
   - **Upgrading an Existing Installation Safely (`--upgrade`):** Run `irm https://raw.githubusercontent.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm/main/install.py | python - --upgrade` (Windows PowerShell) or `curl -fsSL https://raw.githubusercontent.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm/main/install.py | python3 - --upgrade` (macOS/Linux). `--upgrade` validates the archive and paths first, saves a `rollback`-compatible SHA-256 backup to `backup/<timestamp>_workflow_upgrade/` (with automatic rollback on mid-upgrade errors), updates core scripts/rules/hooks/templates/`manual/` (cleaning legacy root manual copies safely into backup), preserves `.agents/ck/`, `artifacts/`, `Ref/`, your customized `AGENTS.md` (syncing only its `vX.Y.Z` version badge), customized `.agents/skills/project-tasks/SKILL.md`, custom rules/agents/skills, `alert-stop-gate`, and custom `FORBIDDEN_COMMAND_PATTERNS` / `CUSTOM_PROTECTED_PREFIXES` in `workflow_hooks.py`, and automatically re-applies your saved language, profile, and `placeholder_values` from `.agents/ck/context.json`. If any active `{{PLACEHOLDER}}` blanks still remain after upgrading, it sets `post_upgrade_placeholders_pending` so Antigravity's `SessionStart` hook opens a clickable guidance menu (`ask_question`) to help you enter the required values (via `scan-project --apply`, guided `set-placeholders`, manual review, or skip/dismiss). *(Use `--force` only when you intentionally want a clean overwrite of `AGENTS.md`, `.agents/`, and `manual/`.)*
2. **Check Python (Only if Running Manually):** Run `python --version` (`3.10+`). If you copied files manually on Mac/Linux where only `python3` exists, change `python` to `python3` in [.agents/hooks.json](../.agents/hooks.json), keeping `scripts/workflow_hooks.py` relative to `.agents/`.
3. **Run the Initial Setup Wizard (Language, Task Profile, Optional `.diff` & Auto Systems) & Fill Blanks:**
   ```bash
   python .agents/scripts/workflow_ops.py scan-project [--apply]   # on existing projects: analyze & auto-populate project metadata
   python .agents/scripts/workflow_ops.py setup --lang "English" --profile coding --save-diff on --auto-preset balanced   # add --swarm-pool & --swarm-trigger only when auto_swarm is enabled
   python .agents/scripts/workflow_ops.py check-placeholders
   ```
   Fill in [AGENTS.md](../AGENTS.md), `.agents/rules/*.md`, [.agents/skills/project-tasks/SKILL.md](../.agents/skills/project-tasks/SKILL.md), the agent/skill command references, [.agents/scripts/workflow_hooks.py](../.agents/scripts/workflow_hooks.py), [.agents/ck/context.json](../.agents/ck/context.json), and [artifacts/README.md](../artifacts/README.md). *(Never delete `.agents/templates/profiles/` or `.agents/templates/plugins/` — they power `setup --profile` and `install-context-plugin`; optional MCP blanks live only in `.agents/templates/mcp_config.example.json` and are already excluded by `check-placeholders --active-only`.)*
4. **Run the Unified Health Check & Self-Tests (All Should Pass With `Exit 0`):**
   ```bash
   python .agents/scripts/workflow_ops.py check-placeholders --fail-on-found
   python .agents/scripts/workflow_ops.py inspect --mode quick
   ```
   *(You can also run `verify_workflow.py` and `python -m unittest discover -s .agents/scripts -p "test_*.py" -v` individually.)*
5. **Optional Strict Stop Guard:** To block ending a turn while `.agents/ck/last_alert.log` still has an alert, change `"enabled": false` to `true` on `"alert-stop-gate"` inside [.agents/hooks.json](../.agents/hooks.json).
6. **Try a Quick First Session:**
   - Open your project in Antigravity and verify startup completes cleanly.
   - Once installation is complete, use **`/plan`** to begin project planning, or **`/grill-me`** to elicit requirements step-by-step.
   - Ask *"Explain how this project is organized"* to confirm clear, jargon-free `3–5` bullet answers strictly in your initially selected language (even if you type in another language).
   - Run one small task through `/vibe` → click Approve → `/finalize`, confirming backup, tests, `.diff`, and saved history.
7. **Grow the Team Only When Needed (Keep It Lean):** Start with the `5` built-in roles (`lead`, `researcher`, `planner`, `builder`, `verifier`) tailored to your task profile (`coding`, `visual-video`, `docs-data`, or `all-in-one`), and add specialists only when your project truly needs them:
   - Split **`@verifier`** into **`@tester`** (`flash` / `medium` tier in the active `swarm_pool` resolved via `swarm action:"models"`) and **`@reviewer`** (`flash` / `high` tier in the active `swarm_pool`, escalating to `highest` / `xhigh` on critical/core diffs, owning both static diff and empirical proof checks without duplicating a separate skeptic role).
   - Add **`@risk-guardian`** (`pro`, Read-Only Veto / `highest` or `xhigh` tier in the active `swarm_pool` resolved via `swarm action:"models"`) for finance, security, or life-safety apps, and optionally **`@formatter`** / **`@docs-specialist`** only if you repeatedly publish to external systems (e.g., Notion/Slack/JSON pipelines).
   - After adding any `.agents/agents/<name>.md`, update the Swarm Model Matrix and agent count in `.agents/rules/agents-and-handoff.md` / `.agents/rules/rules.md` and run `python .agents/scripts/workflow_ops.py inspect --mode quick` (`Exit 0`).

---

## 6. Customizing Your Workflow: Adding Agents, Rules, Restrictions & Skills (+ Turbo Mode Tip)

### 6.1 Optional Setting: "Turbo Mode" (Scope & Safety Boundaries)

- **Trade-off to Understand First:** Turning on **Turbo Mode** reduces repetitive command-approval popups for routine backup, test, and inspection commands after you approve a plan via `/approve`. However, **`PreToolUse` backup guards cover `edit_file` and `write_file` only** — they do **not** intercept arbitrary file writes via `run_command` (e.g., shell redirections, `sed`, `python -c`) or non-listed external MCP write tools, and command regex checks are defense-in-depth rather than a security boundary.
- **When It Is Appropriate:** Keep Turbo Mode **off** by default for sensitive workspaces. Enable it only when paired with a Git-tracked repository or an OS/host-enforced sandbox, keep `.agents/hooks.json` (`PreToolUse`) enabled, and always review `/approve` plans carefully before clicking Approve.

### 6.2 How to Add a New Agent (`.agents/agents/<name>.md`)

- **Easiest Way (Chat):** Simply tell Antigravity: *"Add a new `@<name>` agent for `<purpose>` following our 10-element schema, update `AGENTS.md`, and run `inspect --mode quick`."*
- **Manual Checklist (Must Pass `verify_workflow.py`):**
  1. Create `.agents/agents/<name>.md` (`UTF-8` without BOM, relative paths only) with all **`10` required elements**:
     - YAML frontmatter: `name`, `description`, `tools` *(non-empty list of valid registry tools; **never** put `swarm` in `tools:`)*, `subagent: true`, `mainAgent: true/false`, `model` *(only `inherit`, `flash_lite`, `flash`, or `pro`)*, `commandExecutionPolicy` *(`auto`, `sandbox`, or `off`)*, and `skills` *(non-empty list of existing skill folder names)*.
     - Markdown sections: `# System Prompt` and `# Review Guidelines`.
  2. Add the new role to the agent index in [.agents/rules/rules.md](../.agents/rules/rules.md) §2 (updating the declared agent count, e.g., `5` → `6` Agents) and the Swarm Matrix in [.agents/rules/agents-and-handoff.md](../.agents/rules/agents-and-handoff.md) §5.
  3. Run `python .agents/scripts/workflow_ops.py inspect --mode quick` and confirm `Exit 0`.

### 6.3 How to Add a New Rule

Follow **Progressive Disclosure** (write each rule once in the right place — never duplicate paragraphs across files):
- **Universal rule needed on every turn:** Add `1` concise bullet to [AGENTS.md](../AGENTS.md) (§2 or §3) while keeping `AGENTS.md` `<= 10,000` bytes (or put detailed rules in `.agents/rules/*.md`, including [ai-safety-guardrails.md](../.agents/rules/ai-safety-guardrails.md)).
- **Task-specific detailed rule:** Add it to the matching file under `.agents/rules/`:
  - [coding-and-safety.md](../.agents/rules/coding-and-safety.md) — code hygiene, blast radius, backup/rollback.
  - [commands-and-tools.md](../.agents/rules/commands-and-tools.md) — CLI tools, hooks, `artifacts/` & `backup/` hygiene.
  - [agents-and-handoff.md](../.agents/rules/agents-and-handoff.md) — approvals, clickable menus, `/handoff`, agent authoring.
- **Brand-new rule category:** Create `.agents/rules/<topic>.md` and add a row linking to it in [.agents/rules/rules.md](../.agents/rules/rules.md).
- Run `python .agents/scripts/workflow_ops.py inspect --mode quick` (`Exit 0`) to confirm `BOM=False` and zero broken links.

### 6.4 How to Add New Restrictions (Soft Rules vs. Hard Hook Blocks)

Choose the enforcement level that matches the risk:
1. **Prompt-Level Restrictions (Behavioral Rules):**
   - Add domain rules or protected invariants to [AGENTS.md](../AGENTS.md) §2 (`Hard Constraints`), [.agents/rules/coding-and-safety.md](../.agents/rules/coding-and-safety.md), and [.agents/skills/project-tasks/SKILL.md](../.agents/skills/project-tasks/SKILL.md) §3 (`Domain Constraints` / `Never Cut List`).
2. **Automatic Hook Guardrails (`PreToolUse` — Defense-in-Depth for `edit_file`/`write_file` & `run_command`):**
   - **Block dangerous terminal commands automatically:** Add a regex tuple to `FORBIDDEN_COMMAND_PATTERNS` inside [.agents/scripts/workflow_hooks.py](../.agents/scripts/workflow_hooks.py).
   - **Require Pre-Action Backup on extra critical files/folders:** Add their relative paths to `CUSTOM_PROTECTED_PREFIXES` in [.agents/scripts/workflow_hooks.py](../.agents/scripts/workflow_hooks.py) (or pass `--protect-dir <dir>` to `workflow_ops.py setup`).
   - **Verify with a Unit Test:** Add a test case in [.agents/scripts/test_workflow_ops_and_hooks.py](../.agents/scripts/test_workflow_ops_and_hooks.py) confirming the blocked command returns `decision == "deny"`, then run `python .agents/scripts/workflow_ops.py inspect --mode quick` (`Exit 0`).

### 6.5 How to Add a New Skill (`.agents/skills/<skill-name>/SKILL.md`)

1. **Check Against Built-In Harness Commands First:** Do **not** create a skill that duplicates built-in Antigravity commands (`/plan`, `/grill-me`, `/compact`, `/learn`, `/boost`, `/teamwork`, `/schedule`, `/automation`).
2. **Create the Skill File:** Add `.agents/skills/<skill-name>/SKILL.md` (`<= 300` lines, `BOM=False`, relative paths only) with YAML frontmatter:
   ```yaml
   ---
   name: <skill-name>
   description: "Concise one-line trigger description of when to load this skill."
   ---
   ```
3. **Wire Cross-References (100% Required by `verify_workflow.py`):**
   - Add `<skill-name>` under `skills:` in at least one `.agents/agents/*.md` file (prevents orphan-skill errors).
   - Add a link to `.agents/skills/<skill-name>/SKILL.md` in [.agents/rules/rules.md](../.agents/rules/rules.md) §3 and update the declared skill count (e.g., `7` → `8` Skills).
4. **Verify:** Run `python .agents/scripts/workflow_ops.py inspect --mode quick` and confirm `Exit 0`.

---

## 7. Agents & Agent Skills: Functions, Operations & Domain Behavior

Understanding how **Agents** (who does the work) and **Agent Skills** (how each task is executed) fit together helps you get faster, safer, and more predictable results without wasting chat memory.

### 7.1 How the `5` Agents Work Together (Dynamic Pipeline)

Agents are specialized AI roles stored in `.agents/agents/*.md` with strict boundaries so no single role silently breaks your project:

```text
[User] -> @lead (Intake, Triage & /approve)
            ├─> @researcher (Read-Only discovery — skipped when facts are already known)
            ├─> @planner    (Strategy, checklists & U-ID blueprints — skipped on small clear tasks)
            ├─> @builder    (Backup + approved edits/builds — dispatched ONLY by @lead)
            └─> @verifier   (Read-Only tests, diff/media/data audit -> reports back to @lead)
```

| Agent | Core Function | How It Operates | Strict Boundaries |
|---|---|---|---|
| **👑 `@lead`** | Primary Intake, Orchestrator & Closure | Runs Day-1 Setup Wizard, triages complexity (`Tier 0–2`), checks conflicts, presents clickable `/approve` menus, dispatches work, and logs turns. | Only role allowed to dispatch `@builder`; explains first and waits for approval (never acts first and asks later), calls `ask_question` immediately after whenever an option is suggested, and suggests collapsing the pop-up if text may be hard to read; halts at `3` failed attempts and recommends `/boost`. |
| **🔎 `@researcher`** | Fast Discovery & Fact Gathering | Scans files, docs, trends, or raw datasets in compact slices (`<= 300` lines) and returns structured findings to `@lead`. | Strictly **Read-Only** (`commandExecutionPolicy: off`); never edits files or proposes final code changes directly. |
| **🧭 `@planner`** | Strategy, Workflows & Blueprints | Breaks fuzzy goals down (guiding `/grill-me` or `/plan`) and writes ordered `U-ID` blueprints, storyboards, or data methodology outlines under `artifacts/blueprints/`. | Writes blueprints only (`commandExecutionPolicy: off`); never edits production code or dispatches `@builder`. |
| **🏗️ `@builder`** | Precision Execution & Rendering | Runs Pre-Action Backup (`backup/`), applies Minimal Diff `-U1` edits, generates media/renders (`FFmpeg`/`Remotion`/Python), or exports verified data reports, then runs `/simplify`. | Strictly inside `/approve`d scope; never invents unrequested features, never truncates code, and keeps explanatory notes in `artifacts/comments/`. |
| **🧪 `@verifier`** | Independent QA & Audit Gate | Runs real tests (`pytest`/`vitest`/linters), `ffprobe` & keyframe checks, or independent Python recalculations + Static Diff audits, returning exact commands, exit codes, and `Untested Scope`. | Strictly **Read-Only** (`commandExecutionPolicy: sandbox`); never edits source files, never mocks owned code, and never dispatches `@builder`. |

- **Dynamic Routing (Quota Saver):** For small, clear, or repetitive tasks, `@lead` skips `@researcher` and `@planner` and routes directly to `@builder -> @verifier` (or handles `1–2` line edits inline in Tier 0).
- **Domain Adaptation (`4` Profiles):** Running `workflow_ops.py setup --profile <coding|visual-video|docs-data|all-in-one>` swaps `.agents/agents/*.md` and domain skills from `.agents/templates/profiles/` while keeping your `30` initial-setup placeholders intact.

### 7.2 How the `7` Agent Skills Work (Progressive Disclosure)

**Agent Skills** (`.agents/skills/*/SKILL.md`, each `<= 300` lines) are modular step-by-step playbooks. Instead of stuffing every rule into every chat message, Antigravity loads a skill **only when its trigger matches your task** — keeping context light and fast.

| Skill | Trigger / When It Loads | Primary Users | Function & Operational Output |
|---|---|---|---|
| **[project-tasks](../.agents/skills/project-tasks/SKILL.md)** | Project-specific work & commands | All `5` Agents | Holds your project's `{{TECH_STACK}}`, paths, recurring tasks (`TASK_1–3`), Never Cut List, and build/test/lint commands. |
| **[plan-and-build](../.agents/skills/plan-and-build/SKILL.md)** | `/vibe`, `/design`, `/approve`, `/code`, `/simplify`, `/finalize` | `@lead`, `@planner`, `@builder` | Governs the end-to-end delivery lifecycle: planning (`U-IDs`), clickable `/approve`, Pre-Action Backup, Minimal Diff, `/simplify` (`Behavior > Performance > Size`, no fake config/DSL logic, hidden-coupling check before deleting dead code), and Evidence Closure (tailored per domain profile). |
| **[verify-and-debug](../.agents/skills/verify-and-debug/SKILL.md)** | `/test`, `/debug`, `/audit`, `/bug-hunt` | `@lead`, `@verifier` | Enforces real command/test execution (`Never Inherit a Pass Across Changes`, timeouts/truncated outputs count as `FAIL`), Causal-Chain RCA (`Attack the Premise` at $N=2$, Circuit Breaker at $N \ge 3$), Static Diff audits with fresh post-edit evidence, Optional 2-Step Similar Root-Cause / Sibling Re-check (gated by `auto_sibling_recheck` when work is complex or `>= 11` non-artifact files changed; once selected, pick `Perform standard verification` OR per-run `Continue fixing until the bug count reaches 0 and the pass rate reaches 100%` even if `auto_fix=false` with Checkpoint Pause & Scope Guardrails), and Anti-Reward Hacking. |
| **[auto-boost](../.agents/skills/auto-boost/SKILL.md)** | `/auto-boost` or complex bugs / multi-file designs | `@lead` (+ subagents) | Automated 3-stage pipeline: `2` parallel `invoke_subagent` investigation angles -> main-chat deep synthesis -> bounded `3`-round Build/Verify loop (recommends native `/boost` only if unresolved after `3` rounds). |
| **[auto-swarm](../.agents/skills/auto-swarm/SKILL.md)** | `/swarm` or approved Tier 2 tasks (`auto_swarm=true` + `check-swarm` PASS) | `@lead` | Sanctioned Tier 2 Multi-Agent Swarm playbook: explicitly invokes `swarm` post-`/approve` with Pre-Action Backup, Dirty-Tree `workspace:"inherit"`, and configurable `swarm_pool` (`gemini-first`/`claude-first`/`gemini-only`). |
| **[auto-learn](../.agents/skills/auto-learn/SKILL.md)** | `/auto-learn`, recurring fixes, agent mistakes, rule updates, or repeatable procedures | `@lead` | Distills lessons into `Test/Lint`, `Rule Draft`, or `New Skill Scaffold` (including Agent YAML registration), checks existing files/Harness to avoid duplicates, and presents a clickable `/approve` proposal. |
| **Task Following & AI Safety (`9` Risks)** | `workflow_ops.py task` / [ai-safety-guardrails.md](../.agents/rules/ai-safety-guardrails.md) | `@lead` / Hooks | Tracks persistent tasks in `.agents/ck/tasks.json` (surfaced on `SessionStart`, paired with Harness `update_steps`) and enforces `9`-risk AI safety guardrails (anti-hallucination, bias, data leakage, prompt injection, data poisoning, drift, over-reliance, excessive agency, resource overuse). |
| **[workflow-ops](../.agents/skills/workflow-ops/SKILL.md)** | `/ck`, `/handoff`, `/refactor-agents`, logging & backups | All `5` Agents | Governs `workflow_ops.py` lifecycle operations: Rolling `15` Checkpoints, `> 450K` `/handoff` packets, `30`-day backup retention, `artifacts/` indexing, and `verify_workflow.py` audits. |

### 7.3 Foundational Capabilities by Domain (`rules.md` §5)

Alongside your custom `{{TECH_STACK}}` entries, each domain activates built-in default stacks and operational checks (leveraging Antigravity's native multimodal `read_file` for images, video/audio, PDFs/DOCX, and spreadsheets):
- **Coding:** `terminal_execution`, `file_system_ops`, `code_verification` (`ruff`/`eslint`, `pytest`/`vitest`, type-check, dependency audit & secret diff screening), DB/API migration compatibility & before/after performance benchmark gates, and `@lead` -> built-in `browser` subagent or headless `playwright` (frontend console & UI checks).
- **Visual & Video:** **Proxy/Draft-First** & batch paid media cost `/approve`, **Asset Manifest**, `api_media_generation` (`assets/ > 0KB` check), `audio_duration_sync` & loudness/clipping (`ffprobe`/`ffmpeg`), platform UI safe zones, `video_rendering` (`Remotion` / `FFmpeg` -> `.mp4`), and multimodal `read_file` inspection on images, keyframes, video, and audio.
- **Docs & Data Analysis:** `code_interpreter_math` (Python-only calculations + **Reproducible Audit Trail**, zero mental math), `schema_profiling` & **PII masking** (no huge raw table dumps into chat), **Fact / Assumption / Recommendation** Executive Summary split, `chart_generation` (`.png`), `doc_formatting` (`.xlsx`, `.pdf`, `.docx`, `.md` in `output/`), and multimodal `read_file` (`formulas`/`visual`/`page_image`) QA.

---

## 8. Plugins: Context Memory Usage (Installation & User Guide)

The **Plugins: Context Memory Usage** (`context-meter`) add-on gives you a live visual dashboard in the Antigravity side pane so you can track both **how full your current chat's Context Memory is** and **how much Model Quota remains** — with **zero model tokens consumed**.

### 8.1 How the 3-Part Hybrid Meter Works (Zero-Token)

1. **Side Pane Plugin (`Context Memory Usage` — Sidecar UI):** Runs a local Node.js sidecar ([plugin.json](../.agents/templates/plugins/context-meter/plugin.json)) displaying:
   - **Context Memory Pie Chart (`1` ring):** Reads `input_tokens + cache_read_tokens` from the active conversation's `transcript.jsonl` (read-only, bounded tail-read `256 KB` → `4 MB` max so large chats stay fast), polling every `1.5s` (`15s` when hidden) with threshold tick marks at `45%`, `60%`, and `80%`.
   - **Quota Usage Pie Charts:** Calls the official `agy usage --json` CLI every `60s` (or immediately via the `↻` button) to show remaining quota rings per model group (e.g., `5h` and `Weekly` windows) plus reset countdowns.
2. **Inline Hook (`context-usage-meter` in [.agents/hooks.json](../.agents/hooks.json)):** Runs automatically on `PreInvocation` / `PostInvocation` to render a compact 4-color status bar in chat and show debounced alerts when crossing Yellow, Orange, or Red thresholds.
3. **CLI Inspector (`workflow_ops.py context-usage`):** Lets you check exact token counts or machine-readable JSON from the terminal at any time.

### 8.2 Prerequisites

| Requirement | Status | Details |
|---|---|---|
| **Antigravity App** | **Required** | Loads global plugins from `~/.gemini/config/plugins/`. |
| **Node.js** | **Required** | Runs the sidecar web UI (`node main.mjs`). Verify with `node --version`. |
| **`agy` CLI (Signed In)** | **Optional (for Quota)** | Required for the **Quota Usage** section (`agy usage --json`). Without `agy`, the Context Memory ring still works normally and Quota displays `Unavailable`. |

### 8.3 Installation & Opening the Side Pane (Step-by-Step)

1. **Install the bundled plugin globally** from your project's root folder:
   ```bash
   python .agents/scripts/workflow_ops.py install-context-plugin
   ```
   *(On macOS/Linux, use `python3` if `python` is unavailable. The installer copies `.agents/templates/plugins/context-meter/` safely into `~/.gemini/config/plugins/context-meter/` and refuses to overwrite symlinks or unrelated non-empty folders.)*
2. **Restart Antigravity once** so the app discovers the global plugin and starts the `Context Memory Usage` sidecar.
3. **Open the plugin panel:**
   - Open the **`Context Memory Usage`** tab in Antigravity's **Side Pane** (Auxiliary Pane).
   - You can also verify, enable, or disable it anytime via **Plugins Manager** (or Antigravity's native `/plugin` command).
4. **Start or continue a chat:** Once the model completes at least one turn in the open conversation, the ring updates automatically.

### 8.4 Reading the Dashboard & Controls

- **Top-Right Controls:**
  - **Ring Mode Toggle (`Ring: Type` / `Ring: Level`):** Switch the Context Memory ring between 5-category usage colors (*Conversation*, *Tools*, *Subagents*, *AI Thinking*, *System & Rules*) and 4-level alert colors; UI labels automatically follow your chosen setup language (Thai/English via `ui_config.json`, or `--language th|en` on `install-context-plugin`).
  - **Capacity Selector (`Auto` / `1M` / `200K` / `2M`):** In `Auto` mode, capacity is inferred from `.agents/ck/context_capacity.json`, `CONTEXT_METER_CAPACITY_MAP`, `CONTEXT_METER_CAPACITY`, or the model name (`claude` or `200k` → `200K`, `2m` → `2M`, general/Gemini models → `1M`). Switch manually anytime to test against a different limit.
  - **Refresh Quota (`↻`):** Forces an immediate refresh from `agy usage --json` without waiting for the `60s` timer.
- **Context Memory Card:**
  - Shows **Status Badge** at the top-right (colored dot + status label: `Normal`, `Warning`, `High`, `Critical`; hover for guidance), **Used / Capacity tokens** (filtering `PLANNER_RESPONSE` records accurately), **Token Breakdown** (`In`, `Cache`, `Out`), **Active Model**, the **Pie Chart Ring** (`% used`) with tick marks at `45%`, `60%`, and `80%`, and a **5-category segmented breakdown bar + legend**.
- **Quota Usage Card:**
  - Compact side-pane layout (`~245px` tall so cards + footer fit cleanly without vertical overflow) grouping model pools (e.g., Gemini / Claude and GPT) with `Weekly` / `5h` labels above each `48px` remaining `%` ring and color-coded reset countdowns (`<25%` / `Full` green, `25–50%` orange, `>50%` red).
- **Footer:** Displays the shortened active `Conv:` ID and live poll status (`Live • HH:MM`).

### 8.5 Color Thresholds Reference

#### Context Memory (Used % / Tokens)

| Color | Threshold | Meaning & Recommended Action |
|---|---|---|
| 🟢 **Green (`Normal`)** | `< 45%` **and** `< 450K` tokens | Normal working range — continue normally. |
| 🟡 **Yellow (`Warning`)** | `≥ 450K` tokens **or** `≥ 45%` | Warning — approaching High (`60%`); finish the current step and start planning `/handoff`. |
| 🟠 **Orange (`High`)** | `≥ 60%` | High context usage — run **`/handoff`** (fresh chat window) or type **`/compact`** + `Enter` (compress current chat). |
| 🔴 **Red (`Critical`)** | `≥ 80%` | Critical — pause new large tasks and run **`/handoff`** immediately. |

#### Quota Usage (Remaining %)

| Color | Remaining Quota | Meaning |
|---|---|---|
| 🟢 **Green** | `> 40%` | Healthy quota remaining. |
| 🟡 **Yellow** | `21% – 40%` | Moderate — keep an eye on heavy multi-agent runs. |
| 🟠 **Orange** | `11% – 20%` | Low — aligns with the Auto-Swarm fallback pause threshold (`< 20%`). |
| 🔴 **Red** | `≤ 10%` | Nearly exhausted — wait for the shown reset countdown or switch pools. |

### 8.6 Updating, Uninstalling & Troubleshooting

- **Update after upgrading the workflow:** Re-run `python .agents/scripts/workflow_ops.py install-context-plugin` and restart the plugin or Antigravity once so the sidecar loads the latest code.
- **Uninstall:** Disable `Context Memory Usage` in **Plugins Manager**, or delete `~/.gemini/config/plugins/context-meter/` and restart Antigravity.
- **Inspect via Terminal (CLI):**
  ```bash
  python .agents/scripts/workflow_ops.py context-usage
  python .agents/scripts/workflow_ops.py context-usage --json --conversation-id "<conversation-id>"
  ```
- **Quick Troubleshooting:**
  - *Panel does not appear in Side Pane:* Confirm the files exist under `~/.gemini/config/plugins/context-meter/` (global plugin folder, not only inside the project), confirm `node --version` works, and restart Antigravity once.
  - *Context Memory stays `Waiting...` / `Idle`:* Open a conversation and complete at least one model reply so `transcript.jsonl` is created.
  - *Quota Usage shows `Unavailable`:* Confirm the `agy` CLI is installed and signed in by running `agy usage --json` in a terminal, then click `↻` in the panel.
