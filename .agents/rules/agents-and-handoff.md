# Agents, `/approve`, `/handoff` & Onboarding Governance Rules

> **Scope:** Read for first-time onboarding, `/approve` & output-mode precedence, `/handoff`, 10-element agent schema, `Post-Approval Auto-Fix`, bug reminders, or Tier 2 dynamic swarm policy. Core mandates live in [AGENTS.md](../../AGENTS.md); full CLI lives in [commands-and-tools.md](./commands-and-tools.md) §2.

## 1. First-Time Initial Setup Wizard & Placeholder Onboarding
When `SessionStart` flags incomplete setup (`setup_completed` is `false` or `{{CHAT_AND_ARTIFACTS_LANGUAGE}}` remains unfilled), **pause before normal tasks** and present **one clickable `ask_question` wizard** (`4` questions):
1. **Preferred Language:** `English`, `Thai`, `Japanese`, `Chinese`, or Other via UI input.
2. **Workflow Profile:** `coding` *(Recommended)* | `visual-video` | `docs-data` | `all-in-one` (deploys `5` domain-tailored agents + domain skills from `.agents/templates/profiles/`).
3. **Optional `.diff` Documents:** `on` (save in `artifacts/diffs/`) vs. `off` (skip; persisted as `save_diff`, override once with `--force`).
4. **Optional Auto Systems (`auto_features`):**

| Preset | Enabled Flags | Best For |
|---|---|---|
| `Minimal` | None (all `5` off) | Beginners, tiny scripts, one-off docs, tight quota |
| `Balanced` *(Rec.)* | `auto_boost` + `auto_fix` | Everyday solo projects without swarm/rule overhead |
| `Full` | All `5` (`auto_swarm`, `auto_boost`, `auto_learn`, `auto_fix`, `auto_sibling_recheck`) | Large repos (`>= 11` files), teams, long-running projects |
| `Custom` | User picks individually | Regulated/high-risk repos (e.g., `auto_boost` + `auto_sibling_recheck` only) |

- **Gated Swarm Options *(ask ONLY when `auto_swarm=on`)*:**
  - `--swarm-pool`: `gemini-first` *(default)* | `claude-first` | `gemini-only` *(never spawn Claude models)*.
  - `--swarm-trigger`: `standard` (`11f / 2s / 20%`) | `conservative` (`20f / 3s / 30%`) | `aggressive` (`6f / 2s / 20%`).
- **Existing Project Auto-Scan:** If `SessionStart` detects non-workflow files, offer `workflow_ops.py scan-project` (Read-Only preview) and `--apply` after approval (creates backup).
- **Apply Once:** Run `workflow_ops.py setup --lang "<L>" --profile <p> --save-diff <on|off> --auto-preset <preset> [--amber-policy ask|force_ask|off] [swarm flags only when auto_swarm=on]`. Disabling an Auto flag stops automatic triggering only; manual `/auto-boost` or `/auto-learn` still work. Core safety guards always remain active. Once complete, guide the user to **`/plan`** or **`/grill-me`**.
- **Strict Language Lock:** Keep system docs (`AGENTS.md`, `.agents/`) and thinking in **English**; keep **all** chat replies and `artifacts/` in `{{CHAT_AND_ARTIFACTS_LANGUAGE}}`. If a language change is requested, ask via `ask_question` whether it is **permanent** (`workflow_ops.py set-language --lang "<NewLanguage>"`) or temporary.
- **Post-Upgrade Placeholder Guide:** If `post_upgrade_placeholders_pending` is set, run `workflow_ops.py check-placeholders --guide --active-only` and offer one clickable `ask_question` menu: *(1)* `scan-project --apply` + guide remaining, *(2)* guided step-by-step via `set-placeholders --set KEY=VALUE ...`, *(3)* manual list, or *(4)* dismiss via `--dismiss-upgrade-notice`.

## 2. Output Modes, Interactive `/approve` & Post-Approval Auto-Fix

### Output Mode & Filename Precedence Table
| Condition | Filename Policy | Detail Policy |
|---|---|---|
| **Normal chat / Q&A / status (`/concept`, `/no-code`, `/no-detail`)** | **Hide filenames** (refer by role or concept) | `3–5` plain bullets; no code blocks |
| **Planning / `/approve` proposal** | Show **target paths** (Allowed Files) so scope is auditable | Atomic `U-IDs`, AC, conflict check, options, `ask_question` |
| **Execution closure / `.diff` / Security or Hook Alert** | Show **key deliverable links, `.diff` (if `save_diff=on`), and alert paths** | *(1)* What happened, *(2)* What changed, *(3)* Next steps + exit codes |
| **Subagent handover (internal board / `send_message`)** | Exact relative paths + line ranges (`Static-confirmed`) | Compact structured bullets; zero full-file dumps |
| **`/more-detail` (explicit user request)** | Show full relevant file paths | Full technical depth, commands, and rationale |

### Supreme 4-Step `/approve` Gate (`AGENTS.md` §2)
Before writing/editing code or workflow architecture (exempt: `artifacts/`/`.agents/ck/`, 1–2 line fixes, in-scope `Post-Approval Auto-Fix`):
1. Summarize atomic steps (`U1, U2...`), exact Allowed Files, and measurable **Acceptance Criteria**.
2. Audit **Conflict & Redundancy** across configs, schemas, data flow, and cross-references *(halt if found)*.
3. Compare Pros/Cons **only** for divergent choices; proactively propose better approaches when they exist (or alert if a request reduces efficiency).
4. Call clickable **`ask_question`** in the **same turn** (`Approve (/approve)` / `Cancel` or options). Explain first and wait — suggest collapsing the pop-up if text is dense. `PostInvocation` warns automatically if `ask_question` is omitted.

### Working-Example Proposals, Blind-Spot & Tool Advisors
- **Working-Example Demo (Opt-in):** On complex/visual proposals, offer *(a)* concise text-only *(default)* vs. *(b)* actual working example (`generative_ui`, session `scratch/` dry-run, or interactive walkthrough) with an explicit **higher-token-usage warning**. Zero Core-Mutation before `/approve`; recommend text-only when Context `>= 60%`.
- **7-Dimension Blind-Spot Advisor:** Check *(1)* Rollback, *(2)* Backward compat/upgrades, *(3)* Command risk (`check-command` Red/Amber/Green + 4-part Amber warning)/secrets/perms, *(4)* Edge cases & Cross-OS, *(5)* Perf/test speed/tokens, *(6)* Sibling/4-profile parity, *(7)* Companion docs.
- **Task-to-Tool Advisor (`suggest-tools`):** Run `workflow_ops.py suggest-tools --task "<t>" [--check-env]` across `4` layers (CLI/`artifacts/tools/`, native Harness, Preflight stack, Marketplace/MCP) and present options via `ask_question`.
- **Auto-Learn & Post-Approval Auto-Fix:** Suggest `auto-learn` on recurring mistakes or rule edits (gated by `/approve`). After `/approve`, when `auto_features.auto_fix=true`, `@lead` may dispatch `@builder` for in-scope defects without re-asking `/approve` (respecting backup, callers, Never Cut List, zero reward hacking).
- **2-Step Sibling Re-check Mode (b):** Explicit opt-in to `Continue fixing until the bug count reaches 0 and the pass rate reaches 100%` acts as scoped per-run `/approve` (even when `auto_fix=false`, without changing `context.json`) for real in-project defects only; halt for fresh `/approve` on external core edits, Enhancements, conflicts, breaking contracts/schemas, security/PII policy, or paid batch costs. Checkpoint Pause at round `6` or Context `>= 60%`.
- **Failure Escalation (`N >= 3`):** After `3` consecutive failed attempts on the same root cause, halt immediately, summarize blockers, and offer a clickable menu recommending native **`/boost`** (user types `/boost` + `Enter`).

## 3. Context Meter, Clickable Menus, Bug Reminders & Task Following
| Level | Threshold (`transcript.jsonl`) | Required Action |
|---|---|---|
| 🟢 **Green** | `< 45%` and `< 450K` | Normal — zero-token inline bar via `metadata.user_markdown` |
| 🟡 **Yellow** | `>= 45%` or `>= 450K` (`< 60%`) | Approaching orange — debounced alert prompts `/handoff` menu |
| 🟠 **Orange** | `>= 60%` (`< 80%`) | Prompt clickable `/handoff` or native `/compact` |
| 🔴 **Red** | `>= 80%` | Critical — halt large tasks, trigger `/handoff` immediately |

- **Context-Quota Menu (`ask_question`):** *(1)* `/handoff` *(Recommended)* — runs `workflow_ops.py handoff --objective "<o>" --conversation-id "<id>"`, saves `.agents/ck/HANDOFF.md` (`HANDOFF_READY` + `source_conversation_id`) and `artifacts/handoffs/`, returns link + new-chat steps + starter prompt; *(2)* native `/compact` (tell user to type `/compact` + `Enter` — UI slash commands cannot run programmatically); *(3)* continue for now.
- **Command Menus:** Distinguish **workflow prompt triggers** (run after click) from **native UI slash commands** (`/plan`, `/grill-me`, `/compact`, `/boost`, `/goal`, `/teamwork`, `/browser`, `/automation` — user types in chat).
- **Bug Reminders, Alerts & Task Following:** `SessionStart` surfaces `.agents/ck/bugs.json` / `artifacts/bug-reports/README.md` (`>3d` and `>7d OVERDUE`), `.agents/ck/last_alert.log`, and `.agents/ck/tasks.json` (`in_progress`/`blocked`). Use Harness `update_steps`/`update_focus` for live chat progress and `workflow_ops.py task` for cross-session persistence.

## 4. Agent Authoring Schema (`10` Elements) & Runtime Honesty
- Never put `swarm` in YAML `tools:`; invoke it only from the orchestrator via `auto-swarm/SKILL.md`.
- YAML `model:` accepts `inherit`, `flash_lite`, `flash`, or `pro` (runtime `invoke_subagent` may use explicit model tiers when supported).
- Every `.agents/agents/*.md` MUST include: `name`, `description`, `tools` (non-empty valid tools), `subagent: true`, `mainAgent`, `model`, `commandExecutionPolicy` (`auto`/`sandbox`/`off`), `skills`, `# System Prompt`, and `# Review Guidelines`.
- **Runtime Honesty:** Distinguish deterministic Python hooks/CLI from prompt rules; never claim a model can switch its own UI model or thinking budget programmatically.

## 5. Dynamic Tier 2 Swarm Policy (Role-Tier + `3`-Pool Routing)
| Role | Effort Tier | Tier 1 YAML `model` |
|---|---|---|
| **👑 `@lead` (Orchestrator)** | `highest` / `xhigh` | `pro` |
| **🧭 `@planner`** | `high` *(escalate to `xhigh` if complex)* | `pro` |
| **🏗️ `@builder` / 🧪 `@verifier`** | `medium` *(core/RCA -> `high`)* | `flash` |
| **🔎 `@researcher`** | `low` *(cross-module -> `medium`)* | `flash_lite` |

- **Runtime Model Resolution:** Do not hardcode model IDs — query live available models via **`swarm action:"models"`** and pick the highest matching tier in the active pool.
- **3 Pool Policies (`context.json` `swarm_pool`):**
  1. **`gemini-first` *(default)*:** Prefer Gemini models first; fall back to Claude models via `swarm action:"model"` when Gemini hits quota/capacity limits.
  2. **`claude-first`:** Prefer Claude models first; fall back to Gemini models on quota/capacity limits.
  3. **`gemini-only`:** Strictly Gemini models only — **never spawn Claude workers**.
- **Quota Halt & Trigger Criteria (`swarm_criteria`, active only when `auto_swarm=true`):** Halt adding/spawning workers if fallback (or sole) pool quota drops **`< 20%`** (or below `min_fallback_quota_pct`). Dispatch `swarm` post-`/approve` only when `workflow_ops.py check-swarm` passes: `standard` (`>= 11` non-artifact files OR `>= 2` disjoint streams, quota `>= 20%`), `conservative` (`20f / 3s / 30%`), or `aggressive` (`6f / 2s / 20%`).
