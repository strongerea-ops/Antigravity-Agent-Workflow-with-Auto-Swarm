# Capabilities & Features Guide (Easy-to-Understand Overview)

> **For:** `Antigravity Agent Workflow with Auto-Swarm` (`portable-agent-workflow` `v1.18.1`)  
> **Last Updated:** 2026-12-30  
> **Related Docs:** [AGENTS.md](../AGENTS.md) | [QUICK_GUIDE_EN.md](./QUICK_GUIDE_EN.md) | [MANUAL_EN.md](./MANUAL_EN.md)

---

## 1. Overview of Features & Capabilities (What It Can Do, How It Helps & Who It Fits)

### 1.1 What It Can Do
- **1-Shot Day-1 Setup Wizard:** On first launch, a single clickable menu (`ask_question`) lets you choose:
  1. **Language** for chat replies and saved documents (any language; internal rules stay in English to save tokens)
  2. **4 Task Profiles:** `Coding`, `Visual & Video`, `Docs & Data Analysis`, `All-in-one` — automatically deploying the right agents, least-privilege tools, and tailored skills
  3. **Optional `.diff` Saving:** Choose whether to save code-change `.diff` summaries under `artifacts/diffs/`
  4. **Toggle 5 Auto Systems:** `auto_swarm`, `auto_boost`, `auto_learn`, `auto_fix`, `auto_sibling_recheck` via **`Minimal`**, **`Balanced`** *(Recommended)*, **`Full`**, or **`Custom`** presets
- **Click Instead of Typing Commands:** Clickable menus handle language setup, plan approvals (`/approve`), switching or compacting long chats (`/handoff` vs. `/compact`), and recommended next steps.
- **Lean 5-Role AI Team (Tailored to Your Task Profile):**
  - `@lead` — **Orchestrator:** screens tasks, runs the Setup Wizard, asks for `/approve`, and summarizes results
  - `@researcher` — **Explorer (Read-Only):** searches files, docs, trends, or raw data cheaply and returns concise facts
  - `@planner` — **Strategy & Workflow Designer:** breaks goals into Input/Output checklists and blueprints (`U-IDs`); guides `/grill-me` and `/plan`
  - `@builder` — **Maker:** backs up files first and produces approved code, scripts/prompts, or Python-verified reports
  - `@verifier` — **Quality Checker (Read-Only):** runs real tests, continuity checks, or independent Python fact-checks without editing files
- **Smart 3-Tier Scaling & Configurable Swarm Pool:**
  - `Tier 0`: small fixes completed in one step
  - `Tier 1`: `1–10` file tasks with **`auto-boost`** (2-angle parallel investigation + main-chat synthesis + bounded 3-round Build/Verify loop; recommends native `/boost` if unresolved after 3 tries)
  - `Tier 2`: Auto-Swarm for `>= 11` file or multi-stream tasks honoring your chosen pool: **`gemini-first`** (default), **`claude-first`**, or **`gemini-only`** (no Claude models)
- **End-to-End Safety, Runtime 3-Tier Command Risk & Anti-Quick-Fix:** Automatic backups (kept up to `30` days with `SHA-256` verification), `rollback`, `prune`, fast `inspect --mode quick` (`< 15s`, optional `--audit-diff`), **3-Tier Command Risk (`check-command` + runtime `PreToolUse`)** with 4-part plain warnings (Red `deny` including `curl | [sudo/env] sh` & unleased `git push --force`, Amber runtime `ask`/`force_ask` confirmation via `setup --amber-policy` for risky DB/Git/infra commands, Green `allow`), **Anti-Quick-Fix Diff Gate (`audit-diff`)** blocking 5 shortcut anti-patterns, **6-stage `/bug-hunt` + structured Bug Ledger (`bug`)**, **7-Dimension Proactive Blind-Spot Advisor**, and **4-Layer Task-to-Tool Advisor (`suggest-tools`)**, plus 9-risk AI safety guardrails.
- **Continuity & Evolutionary Learning (`v1.2.0`):** Rolling `15`-step Auto Checkpoint, 4-level Context Memory bar (`🟢<45%` / `🟡≥450K|45%` / `🟠≥60%` / `🔴≥80%`) with an optional side-pane pie-chart plugin (`install-context-plugin`), `/handoff` (with `Source Conversation ID`), `>3`-day (`3–7d` / `>7d OVERDUE`) bug reminders, **`PostToolUse (run_command)` Zero-Secrets auto-capture + one-shot `PreInvocation` recall**, **Passive Offline Pre-Solve Recall (`learn recall`)** across 4 verified sources (surfacing proven fixes & `failed_approaches` silently even in `Balanced`), **`auto-learn`**, ADR indexing, and effectiveness telemetry (`stats`).
- **1-Minute Install & Safe Upgrade:** Runs on standard Python `3.10+` (zero extra libraries), works with or without Git, and supports `--upgrade` while preserving your settings and history.

### 1.2 How It Helps
- Keeps AI organized, step-by-step, and plain-language instead of making sudden, risky edits.
- Reduces command memorization with clickable menus and clear shortcuts.
- Enforces Reuse-First (no unnecessary new code) and prohibits reward hacking (no deleting tests or bypassing errors to fake completion).
- Saves tokens by reading only task-matched rules (`AGENTS.md` ≤ 10 KB) and enabling only the Auto systems you need.
- Preserves context and configuration seamlessly across long chats and multiple sessions.

### 1.3 Who It Is Intended For
- **Beginners & Non-Programmers:** drop it into any project folder and start working safely right away.
- **Developers & Vibe Coders:** move fast with a built-in safety net.
- **Visual & Video Creators and Docs & Data Analysts:** tailored profiles adapt roles and tools to each discipline.
- **Owners of Existing Projects:** use `scan-project` to populate metadata and `--upgrade` to update safely.

### 1.4 Types of Tasks It Is Suited For
- Software and script development (from small fixes to `>= 11`-file projects)
- Content planning, prompt scripts, and visual/video continuity checks
- Data analysis and reports that require Python-verified calculations
- Complex problems and persistent bugs (`/auto-boost`, `/debug`)
- Long-running projects needing ADRs, recurring-error lessons (`/auto-learn`), and session handoffs (`/handoff`)

### 1.5 Who Might Find It Essential
- Anyone worried about AI accidentally breaking files or wiping work (protected by `/approve`, 30-day backups, `rollback`, and Git guards)
- Users in long sessions who hit AI memory drift (Rolling 15 checkpoints + 4-color Context meter + `/handoff`)
- People juggling multiple projects across disciplines (`Coding` / `Visual & Video` / `Docs & Data`) who want one consistent 1-minute standard

---

## 2. Competencies by Job Function

| Job Function / Field | Primary Role | Key Competencies |
|---|---|---|
| **1. Project Management & Orchestration** | `@lead` | Runs Day-1 Setup Wizard, triages scope (`Tier 0–2`), enforces `/approve`, tracks persistent tasks (`task`), triggers `/handoff`, and delivers concise summaries |
| **2. Research & Discovery** | `@researcher` | Fast, read-only exploration of code, docs, trends, or raw data with minimal token cost |
| **3. Strategy, Planning & Workflow Design** | `@planner` | Breaks down fuzzy goals via `/grill-me`, turns rough plans into `/plan`, builds Input/Output checklists, blueprints (`U-IDs`), and ADRs |
| **4. Development & Creation** | `@builder` | Backs up before editing, builds code/scripts/prompts/Python-verified reports, follows Reuse-First, Minimal Diff, and `/simplify` |
| **5. QA, Testing & Quality Control** | `@verifier` | Read-only verification: runs real tests, visual/video continuity checks, Python fact-checks, 2-step optional Sibling Re-check (gated by `auto_sibling_recheck`: `Perform standard verification` OR per-run `Continue fixing until the bug count reaches 0 and the pass rate reaches 100%` with Checkpoint Pause & Scope Guardrails), and 3-failure escalation |
| **6. Security & AI Governance** | Hooks & Guardrails | Blocks destructive Git actions, prevents auto-deletion of `artifacts/`/`Ref/`, enforces `SHA-256` backups & rollbacks, and applies 9-risk AI safety guardrails |
| **7. Knowledge Ops & Continuous Learning** | Workflow Ops & `auto-learn` | Maintains Rolling 15 Checkpoints, telemetry (`stats`), User Working Profile, and drafts Rule/Skill proposals from recurring errors for `/approve` |

---

## 3. Features by User Type

### 3.1 Beginners & Non-Technical Users
- 1-minute auto-install (`install.py`)
- Single Day-1 Setup Wizard
- **`Minimal`** preset (all Auto systems off for maximum simplicity)
- Clickable `/approve` menus and plain-language `/concept` mode
- 3-minute starter guides (`QUICK_GUIDE_EN.md` / `QUICK_GUIDE_TH.md`)

### 3.2 Developers & Vibe Coders (`Coding` Profile)
- Commands: `/vibe`, `/code`, `/simplify`, `/auto-boost`, `/debug`
- Optional `.diff` saving toggle, dependency audit & secret diff screening, DB/API migration compatibility & performance benchmark gates
- Live UI verification via `@lead` -> built-in `browser` subagent or headless `playwright` + multimodal screenshot inspection
- `scan-project` with Read-Only **Environment Preflight** to detect tools & populate existing projects automatically
- **`Balanced`** preset *(Recommended: `auto_boost` + `auto_fix`)*
- Configurable Swarm pool (`gemini-first`, `claude-first`, `gemini-only`)

### 3.3 Visual & Video Creators (`Visual & Video` Profile)
- Tailors `@planner`, `@builder`, and `@verifier` for script breakdowns, prompt workflows, **Proxy/Draft-First** & batch cost `/approve` gates, **Asset Manifest** continuity tracking, platform UI safe zones, `ffmpeg`/`ffprobe` audio loudness & sync checks, and multimodal `read_file` keyframe/audio QA
- Profile-aware placeholders (`check-placeholders --active-only`) skip coding-only blanks automatically

### 3.4 Docs & Data Analysts (`Docs & Data Analysis` Profile)
- Produces reports and summaries verified with real Python calculations + **Reproducible Audit Trail** (script, row counts, null/rounding rules) and clear **Fact / Assumption / Recommendation** separation
- Built-in **PII & Data Privacy Guardrail** (masks sensitive columns and prevents huge raw table dumps into chat) plus multimodal `read_file` (`formulas`/`visual`/`page_image`) QA on `.xlsx`/`.pdf`/`.docx`/`.png` deliverables
- Read-only `Ref/` folder for low-priority external reference documents (on-demand only) and profile-aware placeholders skipping coding-only blanks

### 3.5 Teams & Large Project Maintainers (`All-in-one` / `Full` Preset)
- Enables all 5 Auto systems (`auto_swarm`, `auto_boost`, `auto_learn`, `auto_fix`, `auto_sibling_recheck`)
- `Tier 2` Auto-Swarm protecting unsaved local changes
- ADR indexing (`workflow_ops.py adr`) and telemetry (`workflow_ops.py stats`)
- Safe **`--upgrade`** updating core files without overwriting your configuration or history

### 3.6 Heavy Chat & Risk-Conscious Users
- Live 4-color Context meter (`workflow_ops.py context-usage`)
- Side-pane Context & Quota Pie-Chart plugin (`workflow_ops.py install-context-plugin`)
- Clickable `/handoff` vs. `/compact` prompt above `450K` tokens
- `>3`-day (`3–7d` / `>7d OVERDUE`) bug reminders
- Safe `rollback`, `prune`, and `inspect` commands

---

## 4. Field-Specific Recommendations for Maximum Relevance

To get the most accurate and tailored results for your specific professional field, combine this workflow with the right tools, complementary skills, planning approaches, and best practices:

### 4.1 Software Development (`Coding` Profile)
- **Recommended Tools to Install:** Language runtime/package manager, linters & formatters (e.g., `ruff`, `eslint`), test runners (e.g., `pytest`, `vitest`), and Git/GitHub CLI (`gh`) for PR and CI checks.
- **Additional Skills to Acquire / Enable:** Test-case design, static analysis, systematic debugging, and domain-specific skills (framework, cloud, database, or API documentation).
- **Strategic Planning Approach:**
  - Use `/grill-me` to lock down scope and edge cases before coding.
  - Break large features into small milestones with `U-IDs` and verifiable acceptance criteria.
  - Use the **`Balanced`** preset (`auto_boost` + `auto_fix`) and keep `.diff` saving on for easy review.
- **Best Practices:**
  - Separate minimal bug fixes from large refactors.
  - Configure real test/lint commands in `AGENTS.md` so `@verifier` runs genuine Zero-Mock checks.
  - Record an ADR with `workflow_ops.py adr` whenever making a major change or multiple minor changes (`>= 3` non-artifact files/edits).

### 4.2 Visual & Video Production (`Visual & Video` Profile)
- **Recommended Tools to Install:** Media processing tools (e.g., `ffmpeg` for trimming/encoding), image/video generation APIs or plugins, and an organized `Ref/` folder containing moodboards, style guides, and character sheets.
- **Additional Skills to Acquire / Enable:** Visual/video prompt engineering, storytelling & pacing, continuity checking, and brand/tone consistency.
- **Strategic Planning Approach:**
  - Have `@planner` break scripts and scenes into an Input/Output checklist before generating final assets.
  - Lock style, aspect ratio, color palette, and duration as explicit project constraints.
- **Best Practices:**
  - Keep active scripts, scenes, and Asset Manifests in `scenes/` and `assets/` (protected via `--protect-dir`), and store optional external moodboards/style references in read-only `Ref/` (on-demand only) so AI maintains continuity across scenes.
  - Use `@verifier` for continuity, platform safe-zone, audio loudness, and multimodal keyframe checks (plus `workflow_ops.py inspect --domain-check`) before finalizing.

### 4.3 Docs & Data Analysis (`Docs & Data Analysis` Profile)
- **Recommended Tools to Install:** Data and document libraries (e.g., `pandas`, `openpyxl`, `python-docx`, `pypdf`, `matplotlib`) plus charting/table tools for visual verification.
- **Additional Skills to Acquire / Enable:** Data cleaning, statistical validation, executive summary writing, and data visualization.
- **Strategic Planning Approach:**
  - Define data sources, formulas, PII masking rules, assumptions, and deliverable formats (tables, charts, executive brief) during `/plan`.
  - Keep raw input datasets in `data/` (protected via `--protect-dir`), export final deliverables (`.xlsx`, `.pdf`, `.md`, `.png`) to `output/`, keep planning/audit notes in `artifacts/`, and place optional external specs in read-only `Ref/` (on-demand only).
- **Best Practices:**
  - Never rely on mental math from the AI — require `@builder` and `@verifier` to compute and double-check numbers using real Python scripts with a **Reproducible Audit Trail** (and run `workflow_ops.py inspect --domain-check` to catch PII leaks or Excel `#REF!`/`#VALUE!` errors).
  - Explicitly separate **Facts / Assumptions / Recommendations** and document data limits (missing values, sample size) in every report.

### 4.4 Teams & Multi-Disciplinary Projects (`All-in-one` / `Full` Preset)
- **Recommended Tools to Install:** The side-pane Context & Quota Pie-Chart plugin (`workflow_ops.py install-context-plugin`) to monitor token usage live, plus external issue/task trackers if collaborating across a team.
- **Additional Skills to Acquire / Enable:** Cross-domain coordination, risk & change management, and **`auto-learn`** to turn recurring lessons into shared team rules.
- **Strategic Planning Approach:**
  - Trigger `Tier 2` Auto-Swarm only for clearly independent workstreams (`>= 11` files) with non-overlapping file ownership.
  - Use `/handoff` once context reaches the `🟡` warning level (`≥450K` / `45%`) to keep decision quality sharp.
- **Best Practices:**
  - Periodically run `workflow_ops.py inspect --mode quick` and review telemetry (`stats`).
  - Clear `>3`-day pending bugs promptly and use `--upgrade` to keep everyone aligned on the latest workflow version.
