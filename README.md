# Antigravity Agent Workflow with Auto-Swarm

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/F6V72AZBUH)

> **Language / เลือกภาษา:** [English](#english) | [ภาษาไทย](#ภาษาไทย) | [Changelog / ประวัติการเปลี่ยนแปลง](./CHANGELOG.md) | [Sponsor / สนับสนุนโปรเจกต์](#support-this-project)  
> **Quick Guides (3-Min Start) / คู่มือฉบับย่อ (เริ่มใน 3 นาที):** [QUICK_GUIDE_EN.md](./manual/QUICK_GUIDE_EN.md) (English) | [QUICK_GUIDE_TH.md](./manual/QUICK_GUIDE_TH.md) (ภาษาไทย)  
> **Capabilities & Field Guides / คู่มือความสามารถแยกตามสายงาน:** [CAPABILITIES_GUIDE_EN.md](./manual/CAPABILITIES_GUIDE_EN.md) (English) | [CAPABILITIES_GUIDE_TH.md](./manual/CAPABILITIES_GUIDE_TH.md) (ภาษาไทย)  
> **Complete Manuals / คู่มือฉบับสมบูรณ์:** [MANUAL_EN.md](./manual/MANUAL_EN.md) (English) | [MANUAL_TH.md](./manual/MANUAL_TH.md) (ภาษาไทย) | [Manual Index / สารบัญคู่มือ](./manual/README.md)  
> **Installation / วิธีติดตั้ง:** [1-Minute Auto-Install (English)](#1-minute-auto-install-no-technical-background-needed) | [ติดตั้งอัตโนมัติใน 1 นาที (ภาษาไทย)](#ติดตั้งอัตโนมัติใน-1-นาที-ไม่ต้องมีพื้นฐานเทคนิค)  
> **Upgrade / วิธีอัปเกรด:** [Safe 1-Minute Upgrade (English)](#safe-1-minute-upgrade-existing-projects) | [อัปเกรดอย่างปลอดภัยใน 1 นาที (ภาษาไทย)](#อัปเกรดเวอร์ชันอย่างปลอดภัยใน-1-นาที-สำหรับโปรเจกต์ที่ติดตั้งไว้แล้ว)

---

## English

### What Is This?

Think of this kit as an **instruction manual, team structure, and safety net** for your AI assistant in **Antigravity**.  
Even if you are **not a programmer**, you can drop these files into any project folder so your AI assistant works in an organized, safe, and easy-to-follow way instead of making sudden, risky changes.

![End-to-End Process Flowchart — Antigravity Agent Workflow](./.github/assets/workflow-flowchart-en.jpg)

### What It Does for You

- **Day-1 Initial Setup Wizard (Language, 4 Task Profiles, Optional `.diff` & Configurable Auto Systems):** On first launch, the assistant presents **one clickable `ask_question` wizard** to pick: (1) your preferred language (`English`, `Thai`, `Japanese`, `Chinese`, or any language), (2) your **workflow profile matching the nature of the task** (`1. Coding` | `2. Visual & Video` | `3. Docs & Data Analysis` | `4. All-in-one` — automatically deploying the right agents, least-privilege tools, and tailored skills), (3) **optional `.diff` saving** (choose whether to save code-editing `.diff` documents under `artifacts/diffs/`), and (4) **which optional "Auto" systems to enable** (`auto_swarm`, `auto_boost`, `auto_learn`, `auto_fix`, `auto_sibling_recheck`) so everyday projects stay lean without over-engineering — pick **`Minimal`** (all off: beginners/small scripts/tight quota), **`Balanced`** *(Recommended: `auto_boost` + `auto_fix` only for typical solo projects)*, **`Full`** (all 5 on: large `>= 11`-file/team repos), or **`Custom`** (e.g., strict/regulated repos keeping `auto_fix`/`auto_swarm` off). Internal rules stay in English to save tokens while replies use plain, everyday words.
- **Click Instead of Typing Commands:** You get clickable menus (`ask_question`) when choosing your language, approving a plan (`/approve`), switching or compacting a long chat (`/handoff` vs. `/compact`), and choosing from recommended next commands.
- **Always Plans, Reviews Commands, Backs Up, Protects & Rolls Back Safely:** On receiving any command, the assistant suggests better approaches if available and alerts you if a request would cause redundancy, conflicts, or lower efficiency. Before touching important files, it explains the plan in simple terms, asks for your click-to-approve, and saves a **Backup copy** first (kept up to **30 days** automatically, with Fail-Closed same-day integrity checks allowing clean multi-edits without overwriting your baseline). Built-in safety hooks also require runtime confirmation (`ask`) for new Git branches, block destructive Git resets, alias/config injections, and automatic deletion of your `artifacts/` reference notes, and scope outside-repo writes strictly to safe session Artifact/Browser Sandbox paths, while `rollback`, `prune`, and `inspect` commands let you preview and recover cleanly.
- **Strict Reuse-First, Anti-Reward Hacking, 2-Step Optional Sibling Re-check & >3 Failures Escalation:** The assistant will not add new code or functions unless strictly necessary (adapting or consolidating existing code instead, and notifying you to recommend removing any redundant code detected). It is strictly prohibited from bypassing issues or removing failing tests/conditions to fake completion ("reward hacking"), offers a **2-step clickable Optional Similar Root-Cause / Sibling Re-check** when `auto_features.auto_sibling_recheck` is enabled (off by default in `balanced`, enabled in `full`/`custom`, or invoked on request) before closing complex work or `>= 11` non-artifact modified files (once selected, choose **`Perform standard verification`** Read-Only OR **`Continue fixing until the bug count reaches 0 and the pass rate reaches 100%`** as a per-run opt-in even if `auto_fix=false` — with Pre-Action Backup, Fresh Re-Verification, halt for `/approve` on Enhancements/breaking changes/security-PII policy/paid batch cost/external core, Circuit Breaker $N \ge 3$ per root cause, and Checkpoint Pause at round `6` or Context `≥60%`), and stops to collaborate with you if a task fails `3` consecutive times.
- **A Lean, Organized 5-Role AI Team (Tailored to Your Task Profile):**
  - `@lead` — **Orchestrator / Lead:** screens tasks, runs the Setup Wizard, asks for approval, and summarizes results.
  - `@researcher` — **Explorer (Read-Only):** searches files, docs, trends, or raw data cheaply and returns concise facts.
  - `@planner` — **Strategy & Workflow Designer:** breaks requirements into step-by-step Input/Output checklists and blueprints; guides `/grill-me` (step-by-step requirement interview) or `/plan` (when you already have a rough plan).
  - `@builder` — **Maker:** produces approved code, scripts/prompts, or Python-verified reports cleanly after saving a backup.
  - `@verifier` — **Quality Checker (Read-Only):** runs real tests, continuity checks, or independent Python fact-checks without editing your files.
- **Smart 3-Tier Scaling (`auto-boost` + `auto-learn` + Configurable Tier 2 Swarm Pool), Auto Checkpoint & `> 450K` Handoff:** Simple fixes happen in one step (`Tier 0`). Normal `1–10` file tasks use `Tier 1` — and when encountering **complex problems or persistent bugs**, the assistant suggests/activates the **`auto-boost`** skill (2-angle parallel investigation + main-chat deep synthesis + bounded 3-round Build/Verify loop), reserving native **`/boost`** recommendation for when a task remains unresolved after `3` attempts. When fixing recurring errors or modifying rules, it suggests **`auto-learn`** (proposing Rule/Skill updates for `/approve` instead of native `/learn`). Big `>= 11` file or multi-stream tasks split across `Tier 2` Auto-Swarm honoring your chosen **`--swarm-pool`** (**`gemini-first`** default: `Gemini Models` → `Claude Models`; **`claude-first`**: `Claude Models` → `Gemini Models`; or **`gemini-only`**: **do not use Claude models**) while protecting unsaved local changes. **Auto Checkpoint** saves a Rolling `15` progress snapshot after every turn (preserving your language, profile, `.diff`, Auto toggles, and Swarm pool choice), and when **Context Memory exceeds `450K`** (or `10–12` turns), a clickable menu prompts **`/handoff`** (with **`Source Conversation ID`**) or native `/compact` (type `/compact` + `Enter`).
- **Works With or Without Git, Zero Extra Installs:** Built-in safety checks, backups, change summaries (`.diff`), and reminder checks for `>3` day (`3–7d` / `>7d OVERDUE`) unresolved bugs run on standard Python `3.10+` with **zero extra libraries** to install.

### What Do You Want to Do? (Quick Cheat Sheet)

| What you want | Command to type (or click when offered) | What happens |
|---|---|---|
| Build or change something safely | `/vibe <describe your goal>` | Plans first → asks you to click Approve → backs up → builds → tests |
| See a plan only (do not edit files yet) | `/design <topic>` or `@planner` | Creates a clear blueprint (`U-IDs`) without changing code; use `/grill-me` (break down fuzzy goals) or `/plan` (rough plan ready) |
| Ask for a simple, no-jargon answer | `/concept <question>` | Explains only the key ideas in `3–5` plain bullets (default for Q&A) |
| See full technical details | `/more-detail` | Shows exact files, line numbers, and full command outputs |
| Tackle complex problems or persistent bugs | `/auto-boost` *(or native `/boost` after 3 failed tries)* | Runs 2-angle parallel investigation + main-chat synthesis + max 3-round Build/Verify loop; recommends `/boost` if unresolved after 3 tries |
| Save recurring bug fixes or rule changes permanently | `/auto-learn` | Analyzes Rule vs. Skill, checks existing files to avoid duplicates, and proposes updates for `/approve` |
| Chat is getting long — start a fresh window | `/handoff` *(clickable menu)* | Creates a handover note + ready-to-paste prompt for a brand-new chat |
| Chat is getting long — stay in this window | `/compact` *(type & press `Enter`)* | Compresses old messages in Antigravity so you can keep going here |
| Monitor live 4-color Context Memory & Quota Pie Charts | `workflow_ops.py context-usage` / `install-context-plugin` | Reads real `transcript.jsonl` tokens (`🟢<45%`, `🟡≥450K/45%`, `🟠≥60%`, `🔴≥80%`) and installs the live Context & Quota Pie-Chart side pane |
| Undo recent changes or clean backups >30d | `workflow_ops.py rollback` / `prune` | Safe preview first (`dry-run`); add `--apply` to restore (`SHA-256`) or prune old backups |
| Record & recall lessons, ADRs, bugs & telemetry | `workflow_ops.py learn recall` / `bug` / `adr` / `stats` | Evolutionary learning (`v1.2.0` offline 4-source recall + failed approaches), structured Bug Ledger, ADR & effectiveness telemetry |
| Check command risk & anti-quick-fix diffs | `workflow_ops.py check-command` / `audit-diff` | 3-Tier Command Risk (Red/Amber/Green 4-part guidance) & deterministic 5-pattern Anti-Quick-Fix diff gate |
| Recommend & verify best-fit tools for your task | `workflow_ops.py suggest-tools --task "<goal>" [--check-env]` | 4-layer tool advisor (Workflow CLI + `artifacts/tools/`, Native Harness, Preflight stack readiness + safe install, Marketplace/MCP) |
| Run all health checks in one command | `workflow_ops.py inspect --mode quick [--test-filter "<pat>"] [--audit-diff]` | Fast `< 15s` workflow audit + smoke self-tests (`--mode full` runs 100% tests; supports `--audit-diff` & `--tool`) |

*(Note: Clicking a workflow command like `/handoff` or `/vibe` runs it immediately. Built-in Antigravity commands like `/compact` or `/plan` must be typed directly into the chat box followed by pressing `Enter`.)*

<p align="center">
  <img src="./.github/assets/memory-context-usage.jpg" alt="Context Memory Usage & Quota Pie Charts" width="280" /><br/>
  <sub><b>Live Context Memory Usage &amp; Quota Monitor</b> — zero-token side pane plugin (5-category breakdown, bilingual TH/EN UI, 4-level alerts &amp; balanced 50/50 Quota rings)</sub>
</p>

### 1-Minute Auto-Install (No Technical Background Needed!)

*(Already installed an older version? Jump to [Safe 1-Minute Upgrade](#safe-1-minute-upgrade-existing-projects).)*

> **Easiest Way:** Open **your own project folder** in **Antigravity**, copy the message below, and paste it into the Antigravity chat box — Antigravity will automatically download and install the workflow directly into your project folder (without touching your existing `README.md`, `LICENSE`, or `.git`), update `.gitignore`, run the health check, and guide you step-by-step:

```text
Install Antigravity Agent Workflow into this project folder using the official installer at https://raw.githubusercontent.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm/main/install.py (do not overwrite my existing README.md, LICENSE, or .git). After installation finishes, run the health check and guide me step-by-step to choose my language and fill in my project details.
```

<details>
<summary>Alternative: 1-Line Terminal Auto-Install (Windows / macOS / Linux — No Git Required)</summary>

Open a terminal inside **your project's main folder** and run one line:

- **Windows (PowerShell):**
  ```powershell
  irm https://raw.githubusercontent.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm/main/install.py | python
  ```
- **macOS / Linux:**
  ```bash
  curl -fsSL https://raw.githubusercontent.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm/main/install.py | python3
  ```
- **Next steps after terminal install:**
  1. *(Existing project?)* Preview & populate metadata automatically: `python .agents/scripts/workflow_ops.py scan-project` (add `--apply` after reviewing)
  2. Run initial setup: `python .agents/scripts/workflow_ops.py setup --lang "English" --profile coding --save-diff on --auto-preset balanced` *(or click the Day-1 wizard; add `--swarm-pool <gemini-first|claude-first|gemini-only> --swarm-trigger <standard|conservative|aggressive>` only when `auto_swarm` is enabled)*
  3. View your guided blanks (`30` total; `--active-only` skips coding-only blanks on `visual-video`/`docs-data`): `python .agents/scripts/workflow_ops.py check-placeholders --guide --active-only`
  4. Verify health (`0` errors): `python .agents/scripts/workflow_ops.py inspect --mode quick`

</details>

### Safe 1-Minute Upgrade (Existing Projects)

Already installed an older version? Use **`--upgrade`** to update core scripts, rules, templates, plugins, and manuals **without losing** your project details (`AGENTS.md`), checkpoints & saved settings (`.agents/ck/`), notes (`artifacts/`), project tasks (`.agents/skills/project-tasks/SKILL.md`), custom rules/agents/skills, `alert-stop-gate`, or custom `workflow_hooks.py` forbidden-command rules — a `workflow_ops.py rollback`-compatible SHA-256 backup is saved automatically under `backup/<timestamp>_workflow_upgrade/`:

> **Easiest Way (Antigravity Chat):** Open your project folder in **Antigravity** and paste this message:

```text
Safely upgrade Antigravity Agent Workflow in this project folder by running https://raw.githubusercontent.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm/main/install.py with --upgrade (keep my existing AGENTS.md settings, .agents/ck/, artifacts/, project-tasks/SKILL.md, and custom agents/skills). After upgrading, run workflow_ops.py inspect --mode quick, check for any remaining placeholders (workflow_ops.py check-placeholders --guide --active-only) and show a clickable menu guiding me to enter any required values, and refresh the Context Memory Usage plugin if installed.
```

<details>
<summary>Alternative: 1-Line Terminal Safe Upgrade (Windows / macOS / Linux)</summary>

Run one line inside **your project's main folder** *(note the `-` before `--upgrade` when piping into Python)*:

- **Windows (PowerShell):**
  ```powershell
  irm https://raw.githubusercontent.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm/main/install.py | python - --upgrade
  ```
- **macOS / Linux:**
  ```bash
  curl -fsSL https://raw.githubusercontent.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm/main/install.py | python3 - --upgrade
  ```
- **What `--upgrade` does automatically:**
  1. Validates the archive & target paths first, then saves a SHA-256 `rollback`-compatible backup to `backup/<timestamp>_workflow_upgrade/` (with automatic rollback if an error occurs mid-upgrade).
  2. Updates `.agents/` scripts, rules, hooks, templates, `version.json`, and `manual/` (migrating/cleaning legacy root manuals safely into backup) while preserving `.agents/ck/`, `artifacts/`, `Ref/`, `AGENTS.md` *(syncs only the version badge)*, customized `project-tasks/SKILL.md`, custom rules/agents/skills, `alert-stop-gate`, and custom `FORBIDDEN_COMMAND_PATTERNS` / `CUSTOM_PROTECTED_PREFIXES` in `workflow_hooks.py` (and automatically adds `.agents/ck/*.lock` to `.gitignore`).
  3. Automatically re-applies your saved language (including legacy pre-`v1.11.0` installs), workflow profile, and previously saved `placeholder_values` from `.agents/ck/context.json`, flags any remaining active placeholders so Antigravity opens a clickable guidance menu on your next chat (or via `workflow_ops.py check-placeholders --guide` / `set-placeholders`), and runs `verify_workflow.py`.
  4. *(If using the side pane plugin)* Refresh it once with `python .agents/scripts/workflow_ops.py install-context-plugin` and restart Antigravity.
- **Need a full clean reset instead?** Pass `--force` instead of `--upgrade` *(overwrites `AGENTS.md` and `.agents/`; still preserves `artifacts/`)*.

</details>

> **Optional Setting — "Turbo Mode" (Defense-in-Depth Note):** `PreToolUse` backup guards cover `edit_file` and `write_file` only (and `run_command` regex checks are best-effort defense-in-depth — they do **not** guard arbitrary shell redirections or external MCP write tools, and are **not** a security boundary). Enable **Turbo Mode** only if you are working inside a Git-backed or OS/host-sandboxed project and still review `/approve` plans carefully.  
> **Start chatting in Antigravity:** Once installation is complete, use **`/plan`** to begin project planning, or **`/grill-me`** to elicit requirements step-by-step (and `/vibe <task>` once ready to build). All responses and saved `artifacts/` stay in your initially selected language regardless of the language you type in — if you ask to switch languages, the assistant will ask whether to make it permanent and update `AGENTS.md` automatically. Full beginner guides are in [manual/MANUAL_EN.md](./manual/MANUAL_EN.md) and [manual/MANUAL_TH.md](./manual/MANUAL_TH.md).

### Documentation Hub

| Document | Language | What's Inside |
|---|---|---|
| [manual/README.md](./manual/README.md) | **English & Thai** | Central manual index linking all English and Thai guides inside `manual/` |
| [manual/QUICK_GUIDE_EN.md](./manual/QUICK_GUIDE_EN.md) | **English** | 3-minute jargon-free starter guide for general audiences (3 steps, 7 shortcuts, 4-color traffic light & FAQ) |
| [manual/QUICK_GUIDE_TH.md](./manual/QUICK_GUIDE_TH.md) | **Thai** | คู่มือฉบับย่อ 3 นาทีสำหรับคนทั่วไป ไร้ศัพท์เทคนิค (เริ่มใน 3 ขั้น, 7 คำสั่งลัด, ไฟจราจรความจำ & FAQ) |
| [manual/CAPABILITIES_GUIDE_EN.md](./manual/CAPABILITIES_GUIDE_EN.md) | **English** | Easy-to-understand overview of capabilities by job function, user type & field recommendations |
| [manual/CAPABILITIES_GUIDE_TH.md](./manual/CAPABILITIES_GUIDE_TH.md) | **Thai** | คู่มือความสามารถและฟีเจอร์แยกตามสายงาน ประเภทผู้ใช้ และคำแนะนำเฉพาะทาง |
| [manual/MANUAL_EN.md](./manual/MANUAL_EN.md) | **English** | Beginner-friendly complete guide: plain-English glossary, all features, every command, and step-by-step setup |
| [manual/MANUAL_TH.md](./manual/MANUAL_TH.md) | **Thai** | คู่มือฉบับภาษาไทยอ่านง่าย: คำศัพท์พื้นฐาน, ความสามารถทั้งหมด, คำสั่งทุกตัว, และวิธีเริ่มต้นทีละขั้น |
| [CHANGELOG.md](./CHANGELOG.md) | **English & Thai** | Complete release history and notable changes in both English and Thai |
| [AGENTS.md](./AGENTS.md) | English | Master rulebook loaded automatically by Antigravity |
| [.agents/rules/rules.md](./.agents/rules/rules.md) | English | Task-based rule index (safety, tooling, approvals, onboarding) |
| [CONTRIBUTING.md](./CONTRIBUTING.md) | English & Thai | How to contribute improvements and run verification before a Pull Request |

### Repository Structure

```text
Antigravity-Agent-Workflow-with-Auto-Swarm/
├── README.md                              # Plain-language overview & quick start (English & Thai)
├── CHANGELOG.md                           # Bilingual release history & notable changes (English & Thai)
├── manual/                                # User manuals & guides (English & Thai)
│   ├── README.md                          # Bilingual manual hub & directory index
│   ├── QUICK_GUIDE_EN.md                  # 3-minute jargon-free quick guide (English)
│   ├── QUICK_GUIDE_TH.md                  # 3-minute jargon-free quick guide (Thai)
│   ├── CAPABILITIES_GUIDE_EN.md           # Capabilities & field guide (English)
│   ├── CAPABILITIES_GUIDE_TH.md           # Capabilities & field guide (Thai)
│   ├── MANUAL_EN.md                       # Complete beginner-friendly manual (English)
│   └── MANUAL_TH.md                       # Complete beginner-friendly manual (Thai)
├── AGENTS.md                              # Master rulebook loaded automatically (<= 10 KB lean budget)
├── install.py                             # Zero-dependency auto-installer into any project folder (no Git needed)
├── CONTRIBUTING.md                        # Contribution guidelines (English & Thai)
├── LICENSE                                # GNU General Public License v3.0 (GPL-3.0)
├── .gitignore                             # Keeps local backups, lock files, scratch files & secrets out of Git
├── .github/
│   ├── FUNDING.yml                        # GitHub Sponsor button (Ko-fi)
│   ├── assets/                            # GitHub-only images (flowchart, context meter screenshot & sponsor QR codes)
│   ├── workflows/                         # Automated CI (ci.yml) & Release checksums (release.yml)
│   ├── ISSUE_TEMPLATE/                    # Bug report & feature request templates
│   └── PULL_REQUEST_TEMPLATE.md           # PR verification checklist
├── .agents/
│   ├── rules/                             # Task-based rules (5 focused files — read only what's needed)
│   │   ├── rules.md                       # Task index & dirty-tree swarm safety rule
│   │   ├── coding-and-safety.md           # Critical files, clean code notes, 30d backup & SHA-256 rollback
│   │   ├── commands-and-tools.md          # Hook guards, rollback/prune/inspect/adr CLI, artifacts retention & tools
│   │   ├── agents-and-handoff.md          # First-time language setup, clickable menus, /handoff, >3d/overdue bug reminders
│   │   └── ai-safety-guardrails.md        # 9-risk AI safety & untrusted data boundaries (prompt-injection & secret hygiene)
│   ├── agents/                            # 5-role AI team (10-element schema; tailored per task profile)
│   │   ├── lead.md                        # Orchestrator: setup wizard, dynamic routing, clickable /approve, summaries
│   │   ├── researcher.md                  # Explorer (Read-Only): searches code, docs, trends, or raw data cheaply
│   │   ├── planner.md                     # Strategist: checklists, blueprints (U-IDs), /grill-me & /plan guidance
│   │   ├── builder.md                     # Maker: backs up and produces approved code, prompts, or verified reports
│   │   └── verifier.md                    # Quality checker (Read-Only): tests, continuity checks, or Python fact-checks
│   ├── skills/                            # 7 on-demand playbooks (tailored automatically by setup --profile)
│   │   ├── project-tasks/SKILL.md         # Your project's goals, tasks & pass criteria
│   │   ├── plan-and-build/SKILL.md        # /vibe, /design, /approve, /code, /simplify, /finalize
│   │   ├── verify-and-debug/SKILL.md      # /test, /debug, /audit, safety breaker (recommend /boost > 3 tries)
│   │   ├── auto-boost/SKILL.md            # Replaces routine /boost: 3-stage parallel investigation + 3-round loop
│   │   ├── auto-swarm/SKILL.md            # Tier 2 Multi-Agent Swarm orchestration (sanctioned swarm trigger after /approve)
│   │   ├── auto-learn/SKILL.md            # Replaces /learn: recurring error & rule-change proposals for /approve
│   │   └── workflow-ops/SKILL.md          # Fast startup memory, 15 checkpoints, /handoff, setup/rollback/prune/inspect
│   ├── hooks.json                         # Automatic safety & telemetry hooks (startup wizard, pre-edit/cmd, post-edit/cmd auto-capture, 4-level context meter, opt-in stop)
│   ├── version.json                       # Canonical workflow name & release version metadata (v1.18.1)
│   ├── scripts/                           # Zero-dependency Python 3.10+ helper scripts
│   │   ├── workflow_hooks.py              # Startup wizard, User Profile, PreToolUse Red/Amber guards, PostToolUse auto-capture + one-shot recall & 4-level Context Meter
│   │   ├── workflow_ops.py                # Unified CLI: setup, scan-project, preflight, suggest-tools, backup, diff, rollback, prune, inspect, task, learn, bug, check-command, check-swarm, audit-diff, adr, stats, handoff
│   │   ├── workflow_learning.py           # Evolutionary learning v1.2.0, offline 4-source BM25 recall, stale checks & Bug Ledger (.agents/ck/bugs.json)
│   │   ├── workflow_risk.py               # 3-Tier Command Risk Engine (Red/Amber/Green) & 5-pattern Anti-Quick-Fix diff gate
│   │   ├── verify_workflow.py             # Automated health checker, 4-profile parity gate & zero-drift version audit
│   │   └── test_workflow_ops_and_hooks.py # Built-in self-test suite
│   ├── workflows/                         # Optional parallel multi-file analysis script (run_workflow)
│   ├── templates/                         # MCP server example, 4 domain profiles & Context/Quota Pie-Chart sidecar plugin (`plugins/context-meter/`)
│   └── ck/                                # Rolling 15 snapshots & durable state (context.json, CONTEXT.md, tasks.json, bugs.json, learning_memory.json, history/)
├── Ref/                                   # Low-priority user external reference folder (read-only, on-demand only; Ref/README.md)
└── artifacts/                             # User-managed reference records (never auto-deleted: Conversations, blueprints, project-memory, diffs, reviews, comments, tools)
```

### Contributing

Improvements, ideas, and bug fixes are warmly welcome! Please check [CONTRIBUTING.md](./CONTRIBUTING.md) and confirm both checks pass before opening a Pull Request:

```bash
python .agents/scripts/verify_workflow.py
python -m unittest discover -s .agents/scripts -p "test_*.py" -v
```

### Support This Project

If this workflow saves you time or helps your team ship faster, you can support ongoing development via **Ko-fi** or **PromptPay**:

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/F6V72AZBUH)

| Ko-fi QR Code | PromptPay QR Code (Thailand) |
| :---: | :---: |
| <img src="./.github/assets/qr-kofi.png" alt="Ko-fi QR Code" width="200" /> | <img src="./.github/assets/qr-promptpay.jpg" alt="PromptPay QR Code" width="200" /> |
| [ko-fi.com/F6V72AZBUH](https://ko-fi.com/F6V72AZBUH) | Scan with any Thai banking app |

### License

This project is licensed under the **GNU General Public License v3.0 (GPL-3.0)** — see [LICENSE](./LICENSE) for full terms.

---

## ภาษาไทย

### ระบบนี้คืออะไร? (อธิบายแบบเข้าใจง่าย)

ลองนึกภาพชุดไฟล์นี้เป็น **“คู่มือการทำงาน + ทีมผู้ช่วย + ระบบกันพลาด”** สำหรับ AI ในแอป **Antigravity**  
แม้คุณจะ **ไม่เคยเขียนโปรแกรมมาก่อน** ก็นำชุดนี้ไปวางในโฟลเดอร์โปรเจกต์ได้ทันที เพื่อให้ AI ทำงานเป็นขั้นเป็นตอน อธิบายเข้าใจง่าย ขอความเห็นชอบก่อนแก้ และสำรองไฟล์ไว้ให้เสมอ ไม่แก้ไฟล์มั่วจนงานพัง

![แผนภาพขั้นตอนการทำงานตั้งแต่ต้นจนจบ — Antigravity Agent Workflow](./.github/assets/workflow-flowchart-th.jpg)

### สิ่งที่ระบบนี้ช่วยคุณได้ทันที

- **ตั้งค่าเริ่มต้นครบจบในเมนูเดียว (ภาษา, สายงาน 4 แบบ, ตัวเลือก `.diff` & เปิด/ปิดระบบ Auto):** เมื่อเปิดแชตครั้งแรก AI จะเด้งเมนูคลิก 1 ชุดให้เลือก: (1) ภาษาที่อยากใช้คุยและบันทึกเอกสาร, (2) **สายงานเวิร์กโฟลว์ตามลักษณะงาน** (`1. Coding` | `2. Visual & Video` | `3. Docs & Data Analysis` | `4. All-in-one` — ปรับทีมเอเจนต์ สิทธิ์เครื่องมือ และสกิลให้ตรงสายงานอัตโนมัติ), (3) **ตัวเลือกบันทึกเอกสาร `.diff`** ว่าจะให้เซฟไฟล์สรุปการแก้โค้ดลง `artifacts/diffs/` หรือข้ามไปเลย, และ (4) **เลือกเปิด/ปิดระบบ "Auto" ที่ต้องการ** (`auto_swarm`, `auto_boost`, `auto_learn`, `auto_fix`, `auto_sibling_recheck`) เพื่อไม่ให้ระบบซับซ้อนเกินจำเป็นในงานทั่วไป — เลือกได้ทั้ง **`Minimal`** (ปิดหมด: มือใหม่/งานสั้น/ประหยัดโควตา), **`Balanced`** *(แนะนำ: เปิดเฉพาะ `auto_boost` + `auto_fix` สำหรับงานทั่วไป)*, **`Full`** (เปิดครบ 5 ระบบ: โปรเจกต์ใหญ่ `>= 11` ไฟล์/ทีม), หรือ **`Custom`** (เลือกติ๊กเอง เช่น งานคุมเข้มที่ปิด `auto_fix`/`auto_swarm`) โดยคงกติกาเบื้องหลังเป็นอังกฤษเพื่อประหยัดความจำ AI แต่คุยกับคุณด้วยภาษาธรรมดาที่อ่านเข้าใจง่าย
- **คลิกเลือกได้ ไม่ต้องนั่งจำหรือพิมพ์คำสั่งเอง:** มีเมนูคลิกให้เลือก (`ask_question`) ครบทั้งตอนเลือกภาษาครั้งแรก, ตอนอนุมัติแผน (`/approve`), ตอนแชตยาวแล้วต้องเลือกระหว่าง `/handoff` กับ `/compact`, และตอนที่ AI แนะนำคำสั่งอื่นๆ ที่เหมาะกับงาน
- **วางแผนก่อน คัดกรองคำสั่ง สำรองไฟล์ ป้องกันคำสั่งอันตราย และย้อนกลับได้จริง:** ตั้งแต่รับคำสั่ง AI จะช่วยเสนอวิธีที่ดีกว่าหากมี และแจ้งเตือนทันทีหากคำสั่งจะก่อความซ้ำซ้อน ขัดแย้ง หรือลดประสิทธิภาพการทำงาน ก่อนแตะไฟล์สำคัญจะอธิบายแผนแบบเข้าใจง่าย ให้คุณคลิกอนุมัติ และเซฟไฟล์สำรอง (`Backup`) อัตโนมัติ (เก็บย้อนหลังสูงสุด **30 วัน** พร้อมตรวจ integrity ล่าสุดแบบ Fail-Closed และอนุญาตแก้ซ้ำในวันเดียวกันได้โดยไม่ทับ baseline เดิม) พร้อมฮุคถามยืนยันรันไทม์ (`ask`) เมื่อสร้าง Git Branch ใหม่, บล็อกคำสั่ง Git ล้างงานถาวร/alias injection และคำสั่งลบไฟล์ใน `artifacts/` อัตโนมัติ รวมถึงคุมการเขียนนอกโปรเจกต์เฉพาะ Session Artifact และ `browser_sandbox/` ที่ปลอดภัย โดยมีคำสั่ง `rollback`, `prune`, และ `inspect` ให้ตรวจและกู้คืนงานได้ครบวงจร
- **เน้นใช้ของเดิมก่อน ห้าม Reward Hacking มีทางเลือกตรวจซ้ำจุดฝาแฝดแบบ 2 ขั้น และหยุดปรึกษาเมื่อพลาดครบ 3 รอบ:** AI จะไม่สร้างโค้ดหรือฟังก์ชันใหม่เว้นแต่จำเป็นจริง (ปรับหรือยุบรวมของเดิมมาใช้ซ้ำแทน และแจ้งแนะนำให้ลบทิ้งหากพบโค้ดซ้ำซ้อน/ไม่จำเป็น) ห้ามเลี่ยงปัญหาหรือลบเงื่อนไขเทสต์เพื่อบังคับให้ดูเหมือนเสร็จสมบูรณ์โดยเด็ดขาด ก่อนปิดงานที่ซับซ้อนหรือแก้ไขไฟล์จริง `>= 11` ไฟล์ (เมื่อเปิด `auto_features.auto_sibling_recheck` ซึ่งปิดเป็นค่าเริ่มต้นในพรีเซ็ต `balanced` เปิดได้ใน `full`/`custom` หรือสั่งเรียกเอง) จะมีเมนูคลิก **2 ขั้น** เสนอ **ทางเลือกตรวจซ้ำหาสาเหตุคล้ายกัน (Optional Similar Root-Cause / Sibling Re-check)** โดยเมื่อเลือกแล้วจะให้เลือกต่อระหว่าง **`Perform standard verification`** (ตรวจอ่านอย่างเดียวแล้วรายงาน) หรือ **`Continue fixing until the bug count reaches 0 and the pass rate reaches 100%`** (อนุญาตเฉพาะรอบนั้นแม้ปิด `auto_fix` พร้อม Backup, รันเทสต์ใหม่ทุกรอบ, หยุดขอ `/approve` หากพบ Enhancement/Breaking Change/นโยบาย Security-PII/ต้นทุนแบบกลุ่ม/Core ภายนอก, Circuit Breaker `N >= 3` ต่อต้นตอเดิม และ Checkpoint Pause รอบที่ `6` หรือ Context `≥60%`) และหากงานล้มเหลวครบ `3` รอบจะหยุดทันทีเพื่อร่วมกันหาทางออกกับคุณ
- **แบ่งทีม AI กะทัดรัด `5` ตำแหน่งชัดเจน (ปรับบทบาทตามสายงานอัตโนมัติ):**
  - `@lead` — **หัวหน้างาน (Orchestrator):** รับโจทย์ พาตั้งค่าเริ่มต้น เสนอเมนูให้อนุมัติ และสรุปผลการทำงาน
  - `@researcher` — **ผู้ช่วยค้นหา (อ่านอย่างเดียว):** ค้นหาไฟล์ เอกสาร เทรนด์ หรือข้อมูลดิบอย่างรวดเร็วและประหยัดโควตา
  - `@planner` — **นักวางกลยุทธ์และออกแบบเวิร์กโฟลว์:** แตกโจทย์เป็นเช็กลิสต์ Input/Output และพิมพ์เขียว พร้อมแนะนำ `/grill-me` (สัมภาษณ์แยกความต้องการทีละขั้น) หรือ `/plan` (เมื่อมีแผนคร่าวๆ แล้ว)
  - `@builder` — **ช่างลงมือทำ:** สำรองไฟล์และสร้างโค้ด สคริปต์/Prompt หรือรายงานที่คำนวณด้วย Python ตามแผนที่อนุมัติ
  - `@verifier` — **ผู้ตรวจงาน (อ่านอย่างเดียว):** รันเทสต์จริง ตรวจความต่อเนื่องของงานภาพ/วิดีโอ หรือทวนตัวเลขด้วย Python โดยไม่แอบแก้ไฟล์เอง
- **ปรับขนาดทีม 3 ระดับ (`auto-boost` + `auto-learn` + เลือกพูล Tier 2 Swarm ได้ 3 โหมด), Auto Checkpoint & `> 450K` Handoff:** งานเล็กแก้จบในแชตเดียว (`Tier 0`), งานทั่วไป `1–10` ไฟล์ใช้ `Tier 1` โดยเมื่อเจอ **โจทย์ซับซ้อนหรือบั๊กแก้ไม่ตก** ระบบจะแนะนำ/เรียกใช้สกิล **`auto-boost`** (แยกสายสืบสวน 2 ทาง + ตัวหลักสังเคราะห์ + วนแก้/ตรวจสูงสุด `3` รอบ) แทนการพิมพ์ `/boost` และหากยังไม่ผ่านหลังลองครบ `3` รอบจึงแนะนำให้พิมพ์ **`/boost`** ตัวจริง เมื่อแก้บั๊กซ้ำหรือผู้ใช้สั่งแก้กฎจะแนะนำ **`auto-learn`** (ร่าง Proposal อัปเดตกฎ/สกิลรอ `/approve` แทน `/learn`) ส่วนงานใหญ่ `>= 11` ไฟล์หรือแยกหลายสายงานใช้ `Tier 2` Auto-Swarm ตาม **`--swarm-pool`** ที่เลือกไว้ (**`gemini-first`** ค่าเริ่มต้น: `Gemini Models` → `Claude Models`, **`claude-first`**: `Claude Models` → `Gemini Models`, หรือ **`gemini-only`**: **ไม่ใช้ `Claude Models`**) โดยไม่ทำให้งานค้างหาย ระบบ **Auto Checkpoint** เซฟจุดคืบหน้า `15` ก้าวล่าสุดพร้อมจำค่าภาษา/สายงาน/`.diff`/ระบบ Auto/พูล Swarm ข้ามรอบ และเมื่อ **Context Memory เกิน `450K`** (หรือ `10–12` รอบ) จะเปิดเมนูคลิกชวนทำ **`/handoff`** (แนบ **`Source Conversation ID`**) หรือพิมพ์ `/compact` แล้วกด `Enter`
- **ใช้ได้ทั้งแบบมี Git และไม่มี Git โดยไม่ต้องลงโปรแกรมเสริม:** ระบบสำรองไฟล์, สรุปจุดที่เปลี่ยน (`.diff`), ตัวตรวจความสมบูรณ์ และระบบเตือนบั๊กที่ค้างเกิน `3` วัน (`3–7d` / `>7d OVERDUE`) ทำงานด้วย Python `3.10+` มาตรฐาน ไม่ต้องติดตั้งไลบรารีเพิ่ม

### อยากทำอะไร → ใช้คำสั่งไหนดี? (ตารางลัดสำหรับมือใหม่)

| สิ่งที่คุณอยากทำ | คำสั่งที่ใช้ (พิมพ์ หรือคลิกจากเมนูเมื่อระบบเสนอ) | สิ่งที่ระบบจะทำให้ |
|---|---|---|
| สั่งสร้างหรือปรับแก้ฟีเจอร์อย่างปลอดภัย | `/vibe <บอกเป้าหมายที่ต้องการ>` | วางแผน → ให้คลิกอนุมัติ → สำรองไฟล์ → ลงมือแก้ → ทดสอบจริง |
| อยากเห็นแผนก่อน (ยังไม่ให้แก้ไฟล์) | `/design <หัวข้อ>` หรือ `@planner` | ทำพิมพ์เขียว (`U-IDs`) โดยยังไม่แตะไฟล์; ใช้ `/grill-me` (แตกโจทย์ทีละขั้น) หรือ `/plan` (มีแผนคร่าวๆ แล้ว) |
| อยากให้อธิบายแบบสั้นๆ เข้าใจง่าย | `/concept <คำถาม>` | ตอบเฉพาะหลักการ `3–5` ข้อ ภาษาธรรมดา งดโค้ด (เป็นค่าเริ่มต้นของแชต) |
| อยากดูรายละเอียดเชิงลึกครบทุกไฟล์ | `/more-detail` | แสดงชื่อไฟล์ บรรทัด โค้ด และผลคำสั่งแบบละเอียด |
| เจอโจทย์ซับซ้อนหรือบั๊กแก้ไม่ตก | `/auto-boost` *(หรือ `/boost` หลังพลาด 3 รอบ)* | แยกสายสืบสวน 2 ทาง + ตัวหลักสังเคราะห์ + วนตรวจสูงสุด 3 รอบ (หากยังไม่ผ่านครบ 3 รอบจะแนะนำพิมพ์ `/boost`) |
| บันทึกวิธีกันบั๊กซ้ำหรือคำสั่งปรับกฎถาวร | `/auto-learn` | วิเคราะห์ Rule vs Skill, เช็กไฟล์เดิมกันซ้ำ และร่าง Proposal รอคลิก `/approve` |
| แชตเริ่มยาว อยากย้ายไปหน้าต่างใหม่สะอาดๆ | `/handoff` *(คลิกเลือกจากเมนูได้)* | สร้างสรุปส่งมอบงาน + ข้อความพร้อมวางในหน้าต่างแชตใหม่ทันที |
| แชตเริ่มยาว แต่อยากทำต่อในหน้าต่างเดิม | `/compact` *(พิมพ์แล้วกด `Enter`)* | สั่งให้แอป Antigravity บีบอัดประวัติเก่าในหน้าต่างนี้ |
| ดูแถบ Context Memory 4 สีและกราฟวงกลม Quota สด | `workflow_ops.py context-usage` / `install-context-plugin` | วัด Token จริง (`🟢<45%`, `🟡≥450K/45%`, `🟠≥60%`, `🔴≥80%`) และติดตั้งปลั๊กอินแผงข้าง Context & Quota Pie Chart |
| อยากย้อนไฟล์กลับ หรือล้าง Backup เก่าเกิน 30 วัน | `workflow_ops.py rollback` / `prune` | แสดงตัวอย่างก่อน (`dry-run`) แล้วค่อยใส่ `--apply` เพื่อกู้คืน (`SHA-256`) หรือล้าง Backup เก่า |
| ค้นคืน-บันทึกบทเรียน คลังบั๊ก ADR และ Telemetry | `workflow_ops.py learn recall` / `bug` / `adr` / `stats` | ระบบเรียนรู้เชิงวิวัฒนาการ (`v1.2.0` ค้นคืน 4 แหล่งออฟไลน์ + บันทึกทางตัน), คลังบั๊ก `bugs.json`, ADR และตัวชี้วัดผลลัพธ์ |
| เตือนความเสี่ยงคำสั่ง 3 ระดับและตรวจกันลัดวงจร | `workflow_ops.py check-command` / `audit-diff` | จำแนกคำสั่ง Red/Amber/Green พร้อมคำแนะนำ 4 ส่วน และสแกน Diff ดักจับการแก้แบบขอไปที 5 รูปแบบ |
| แนะนำและตรวจความพร้อมเครื่องมือที่เหมาะกับงาน | `workflow_ops.py suggest-tools --task "<งาน>" [--check-env]` | จับคู่งานกับเครื่องมือครบ 4 ชั้น (CLI/`artifacts/tools/`, คำสั่ง-ซับเอเจนต์ของแอป, ตรวจเครื่องมือจริงในเครื่อง, ปลั๊กอิน/MCP) |
| ตรวจสุขภาพเวิร์กโฟลว์และชุดทดสอบในคำสั่งเดียว | `workflow_ops.py inspect --mode quick [--test-filter "<pat>"] [--audit-diff]` | โหมดเร็ว `< 15s` ตรวจโครงสร้าง + เทสต์ย่อยสำคัญ (`--mode full` รันครบ 100%; รองรับ `--audit-diff` & `--tool`) |

*(หมายเหตุ: คำสั่งของเวิร์กโฟลว์ เช่น `/handoff` หรือ `/vibe` คลิกจากเมนูแล้ว AI รันต่อให้ทันที ส่วนคำสั่งหลักของแอป Antigravity เช่น `/compact` หรือ `/plan` ผู้ใช้พิมพ์ลงในช่องแชตแล้วกดปุ่ม `Enter` ด้วยตนเองครับ)*

<p align="center">
  <img src="./.github/assets/memory-context-usage.jpg" alt="หน้าต่างปลั๊กอิน Context Memory Usage และกราฟวงกลม Quota" width="280" /><br/>
  <sub><b>ปลั๊กอิน Context Memory Usage &amp; Quota Monitor</b> — แสดง Token แยก 5 หมวดและโควตาแบบเรียลไทม์ไม่กินโควตาโมเดล (รองรับไทย/อังกฤษ, เตือน 4 ระดับ และสัดส่วนกล่อง 50/50)</sub>
</p>

### ติดตั้งอัตโนมัติใน 1 นาที (ไม่ต้องมีพื้นฐานเทคนิค!)

*(เคยติดตั้งเวอร์ชันเก่าไว้แล้ว? ข้ามไปที่ [อัปเกรดเวอร์ชันอย่างปลอดภัยใน 1 นาที](#อัปเกรดเวอร์ชันอย่างปลอดภัยใน-1-นาที-สำหรับโปรเจกต์ที่ติดตั้งไว้แล้ว))*

> **วิธีที่ง่ายที่สุด:** เปิด **โฟลเดอร์โปรเจกต์ของคุณ** ในแอป **Antigravity** แล้วคัดลอกข้อความด้านล่างไปวางในช่องแชต — Antigravity จะดาวน์โหลดและติดตั้งไฟล์เวิร์กโฟลว์ลงโฟลเดอร์โปรเจกต์ให้โดยอัตโนมัติ (ไม่เขียนทับ `README.md`, `LICENSE` หรือ `.git` เดิมของคุณ), อัปเดต `.gitignore`, ตรวจสุขภาพระบบ, และพาคุณเลือกภาษากับกรอกข้อมูลโปรเจกต์ทีละขั้น:

```text
ช่วยติดตั้ง Antigravity Agent Workflow ลงในโฟลเดอร์โปรเจกต์นี้โดยรันตัวติดตั้งจาก https://raw.githubusercontent.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm/main/install.py (ห้ามเขียนทับ README.md, LICENSE หรือ .git เดิมของฉัน) เมื่อติดตั้งเสร็จแล้วให้รันตรวจสุขภาพระบบ และช่วยพาฉันเลือกภาษาและกรอกข้อมูลโปรเจกต์ทีละขั้น
```

<details>
<summary>ทางเลือกเสริม: คำสั่ง Terminal บรรทัดเดียว (Windows / macOS / Linux — ไม่ต้องติดตั้ง Git)</summary>

เปิด Terminal ภายใน **โฟลเดอร์หลักของโปรเจกต์คุณ** แล้ววางคำสั่งเดียว:

- **Windows (PowerShell):**
  ```powershell
  irm https://raw.githubusercontent.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm/main/install.py | python
  ```
- **macOS / Linux:**
  ```bash
  curl -fsSL https://raw.githubusercontent.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm/main/install.py | python3
  ```
- **ขั้นตอนถัดไปหลังติดตั้งผ่าน Terminal:**
  1. *(โปรเจกต์เดิมที่มีไฟล์อยู่แล้ว?)* สแกนและเติมข้อมูลอัตโนมัติ: `python .agents/scripts/workflow_ops.py scan-project` (ตรวจแล้วใส่ `--apply`)
  2. ตั้งค่าเริ่มต้น: `python .agents/scripts/workflow_ops.py setup --lang "Thai" --profile coding --save-diff on --auto-preset balanced` *(หรือคลิกเมนูต้อนรับใน Antigravity; ใส่ `--swarm-pool` และ `--swarm-trigger` เฉพาะเมื่อเปิด `auto_swarm`)*
  3. ดูช่องว่างข้อมูลโปรเจกต์ (`30` ช่องทั้งหมด; `--active-only` ข้ามช่องสายโค้ดใน `visual-video`/`docs-data`): `python .agents/scripts/workflow_ops.py check-placeholders --guide --active-only`
  4. ตรวจสุขภาพรวม (`0` ข้อผิดพลาด): `python .agents/scripts/workflow_ops.py inspect --mode quick`

</details>

### อัปเกรดเวอร์ชันอย่างปลอดภัยใน 1 นาที (สำหรับโปรเจกต์ที่ติดตั้งไว้แล้ว)

หากเคยติดตั้งเวอร์ชันเก่าไว้ในโปรเจกต์แล้ว ให้ใช้โหมด **`--upgrade`** เพื่ออัปเดตสคริปต์ กฎ เทมเพลต ปลั๊กอิน และคู่มือรุ่นใหม่ **โดยไม่ทำข้อมูลเดิมหาย** (คงรายละเอียดโปรเจกต์ใน `AGENTS.md`, จุดเซฟและค่าตั้งต้นใน `.agents/ck/`, เอกสาร `artifacts/`, งานเฉพาะโปรเจกต์ใน `project-tasks/SKILL.md`, กฎ/เอเจนต์/สกิลที่เพิ่มเอง, ค่า `alert-stop-gate` และ Regex บล็อกคำสั่งใน `workflow_hooks.py` พร้อมสำรองแบบ `SHA-256` ที่ใช้ร่วมกับ `workflow_ops.py rollback` ได้ไว้ใน `backup/<เวลา>_workflow_upgrade/` อัตโนมัติ):

> **วิธีที่ง่ายที่สุด (แชต Antigravity):** เปิดโฟลเดอร์โปรเจกต์ใน **Antigravity** แล้ววางข้อความนี้ในช่องแชต:

```text
ช่วยอัปเกรด Antigravity Agent Workflow ในโฟลเดอร์โปรเจกต์นี้อย่างปลอดภัยโดยรัน https://raw.githubusercontent.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm/main/install.py พร้อมแฟล็ก --upgrade (คงค่า AGENTS.md, .agents/ck/, artifacts/, project-tasks/SKILL.md และ Custom Agents/Skills เดิมไว้) หลังอัปเกรดเสร็จให้รัน workflow_ops.py inspect --mode quick ตรวจหา Placeholder ที่ยังค้าง (workflow_ops.py check-placeholders --guide --active-only) แล้วเปิดเมนูคลิกแนะนำการกรอกค่าที่จำเป็นให้ฉัน พร้อมอัปเดตปลั๊กอิน Context Memory Usage หากติดตั้งไว้
```

<details>
<summary>ทางเลือกเสริม: คำสั่ง Terminal อัปเกรดบรรทัดเดียว (Windows / macOS / Linux)</summary>

เปิด Terminal ภายใน **โฟลเดอร์หลักของโปรเจกต์คุณ** แล้ววางคำสั่งเดียว *(ต้องมี `-` หน้า `--upgrade` เมื่อส่งผ่านท่อเข้า Python)*:

- **Windows (PowerShell):**
  ```powershell
  irm https://raw.githubusercontent.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm/main/install.py | python - --upgrade
  ```
- **macOS / Linux:**
  ```bash
  curl -fsSL https://raw.githubusercontent.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm/main/install.py | python3 - --upgrade
  ```
- **สิ่งที่ `--upgrade` ทำให้โดยอัตโนมัติ:**
  1. ตรวจความถูกต้องของไฟล์ ZIP และป้องกัน Symlink/ไฟล์ชนก่อน แล้วสำรองชุดเดิมแบบ `SHA-256` ลง `backup/<เวลา>_workflow_upgrade/` (พร้อมย้อนกลับอัตโนมัติหากเกิดข้อผิดพลาดกลางคัน)
  2. อัปเดตสคริปต์ กฎ ฮุค เทมเพลต `version.json` และโฟลเดอร์ `manual/` (พร้อมสำรองและเก็บกวาดไฟล์คู่มือเก่าที่ Root อัตโนมัติ) โดยคง `.agents/ck/`, `artifacts/`, `Ref/`, `AGENTS.md` *(ซิงค์เฉพาะเลขเวอร์ชันหัวไฟล์)*, `project-tasks/SKILL.md`, กฎ/เอเจนต์/สกิลที่เพิ่มเอง, `alert-stop-gate` และ `FORBIDDEN_COMMAND_PATTERNS` / `CUSTOM_PROTECTED_PREFIXES` ใน `workflow_hooks.py` ไว้ครบ (พร้อมเพิ่ม `.agents/ck/*.lock` ลง `.gitignore` อัตโนมัติ)
  3. นำภาษา (รวมถึงการรองรับรุ่นก่อน `v1.11.0`), สายงาน และค่า `placeholder_values` ที่เคยบันทึกไว้ใน `.agents/ck/context.json` มาปรับใช้ซ้ำอัตโนมัติ หากยังมี Placeholder ค้างอยู่จะตั้งสถานะให้ Antigravity เปิดเมนูคลิกแนะนำการกรอกค่าในแชตถัดไป (หรือดูผ่าน `workflow_ops.py check-placeholders --guide` / เติมด้วย `set-placeholders`) แล้วรัน `verify_workflow.py`
  4. *(หากใช้ปลั๊กอินแผงข้าง)* อัปเดตปลั๊กอินซ้ำ `1` ครั้งด้วย `python .agents/scripts/workflow_ops.py install-context-plugin` แล้วรีสตาร์ต Antigravity
- **ต้องการล้างและติดตั้งใหม่สะอาดทั้งหมด?** ใช้ `--force` แทน `--upgrade` *(เขียนทับ `AGENTS.md` และ `.agents/` แต่ยังเก็บไฟล์เดิมใน `artifacts/` ไว้)*

</details>

> **ตัวเลือกเสริม — "Turbo Mode" (หมายเหตุด้านขอบเขตความปลอดภัย):** ฮุค `PreToolUse` สำหรับตรวจ Pre-Action Backup คุ้มครองเฉพาะเครื่องมือ `edit_file` และ `write_file` เท่านั้น (ส่วนการตรวจ `run_command` เป็นเพียงเกราะเสริมเชิงรับแบบ best-effort ไม่ครอบคลุมการเขียนไฟล์ผ่าน shell หรือ MCP write tool ภายนอก และ **ไม่ใช่** security boundary) จึงควรเปิด **Turbo Mode** เฉพาะในโปรเจกต์ที่มี Git หรือทำงานใน OS/host sandbox ที่ปลอดภัย และอ่านแผน `/approve` ให้รอบคอบทุกครั้ง  
> **เริ่มใช้งานใน Antigravity ได้เลย:** เมื่อติดตั้งเสร็จ ให้ใช้ **`/plan`** เพื่อเริ่มวางแผนโปรเจกต์ หรือ **`/grill-me`** เพื่อซักถามเก็บความต้องการทีละขั้น (และใช้ `/vibe <สิ่งที่อยากสร้าง>` เมื่อพร้อมลงมือทำ) โดยไม่ว่าคุณจะพิมพ์ภาษาใดระหว่างสนทนา คำตอบและเอกสาร `artifacts/` ทั้งหมดจะคงภาษาที่เลือกไว้ตอนแรกเสมอ หากขอเปลี่ยนภาษา AI จะถามก่อนว่าต้องการเปลี่ยนถาวรหรือไม่และอัปเดต `AGENTS.md` ให้อัตโนมัติ อ่านคู่มือฉบับเต็มได้ที่ [manual/MANUAL_TH.md](./manual/MANUAL_TH.md)

### สนับสนุนโปรเจกต์ (Sponsor)

หากเวิร์กโฟลว์นี้ช่วยให้คุณทำงานได้เร็วและเป็นระบบขึ้น สามารถร่วมสนับสนุนการพัฒนาต่อยอดได้ผ่าน **Ko-fi** หรือ **พร้อมเพย์ (PromptPay)**:

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/F6V72AZBUH)

| QR Code Ko-fi | QR Code พร้อมเพย์ (PromptPay) |
| :---: | :---: |
| <img src="./.github/assets/qr-kofi.png" alt="Ko-fi QR Code" width="200" /> | <img src="./.github/assets/qr-promptpay.jpg" alt="PromptPay QR Code" width="200" /> |
| [ko-fi.com/F6V72AZBUH](https://ko-fi.com/F6V72AZBUH) | สแกนผ่านแอปธนาคารในประเทศไทย |

### ร่วมพัฒนา (Contributing) และสัญญาอนุญาต (License)

- ยินดีต้อนรับทุกข้อเสนอแนะ การแก้บั๊ก การเพิ่มความสามารถใหม่ และ Pull Request — อ่านกติกาและขั้นตอนได้ที่ [CONTRIBUTING.md](./CONTRIBUTING.md#ภาษาไทย)
- โปรเจกต์นี้เผยแพร่ภายใต้สัญญาอนุญาต **GNU General Public License v3.0 (GPL-3.0)** — ดูรายละเอียดเต็มใน [LICENSE](./LICENSE)
