---
name: plan-and-build
description: "End-to-end planning, approval, implementation, simplification, and closure lifecycle (/vibe, /design, /approve, /code, /simplify, /finalize) with @planner, Tier 1 auto-scaling, Pre-Action Backup, and optional .diff output."
---

# Skill: plan-and-build

> **Core Rules:** Reference [AGENTS.md](../../../AGENTS.md) (§3, §6, §9) and [rules.md](../../rules/rules.md). This skill governs `/vibe`, `/design`, `/approve`, `/code`, `/simplify`, and `/finalize`.

## 1. Proportional Triage & Dynamic 5-Role Routing (`/vibe`)
- **Dynamic Routing:** `[User] -> @lead -> (if missing info) @researcher -> @planner -> @builder -> @verifier`. On small, clear, or repetitive tasks, skip `@researcher` and `@planner` (route straight to `@builder -> @verifier`) to save quota. Pass only structured handoff summaries between roles.
- **Tier 0 (In-line Fast Path):** 1–2 line low-risk fixes with explicit targets or concise Q&A (`<= 3` reads).
- **Tier 1 (`invoke_subagent` + `auto-boost`):** Scoped feature/bug work (`1–10` files) routed through `@researcher`, `@planner`, `@builder`, and `@verifier`. When encountering **complex problems or persistent bugs** (and `auto_features.auto_boost` is enabled in `.agents/ck/context.json`), suggest or activate **[auto-boost](../auto-boost/SKILL.md)** (2-angle parallel investigation + main-chat deep synthesis + bounded 3-round Build/Verify loop); if disabled, keep debugging in the main flow unless the user invokes `/auto-boost` manually. Reserve recommending native **`/boost`** (user types `/boost` + `Enter`) for when a task remains unresolved after `3` failed attempts.
- **Tier 2 (`swarm` / `run_workflow`):** When `auto_features.auto_swarm` is enabled AND `.agents/ck/context.json` **`swarm_criteria`** thresholds are met (default `standard`: `>= 11` non-artifact modified files OR `>= 2` clearly disjoint workstreams; configurable via `conservative`/`aggressive` or `--swarm-min-files`/`--swarm-min-streams`), explicitly invoke `swarm` per §4 below (obeying the Dirty-Tree Rule in `rules.md`: `workspace:"inherit"` on dirty trees, `workspace:"share"`/`"branch"` only on clean committed trees); if `auto_swarm=false` or below criteria, execute sequentially in Tier 1 unless the user explicitly invokes `/swarm`. Structured multi-file analysis uses `run_workflow` (`.agents/workflows/project_fanout.py`).

## 2. Strategy & Blueprint Phase (`@planner`, `/design`, `/grill-me`, `/plan`)
- When requirements are unclear or open-ended, guide the user to Antigravity's native **`/grill-me`** command (clickable option; user types `/grill-me` + `Enter` to refine requirements step-by-step). When a rough plan or requirements already exist, recommend **`/plan`** or dispatch **`@planner`** directly via `/design`.
- For new features, architectural changes, or multi-file tasks, `@planner` writes a blueprint under `artifacts/blueprints/YYYY-MM-DD/YYYYMMDD_blueprint_<topic>.md` containing:
  1. **As-Is vs. To-Be Evidence:** Real entry points, callers, configs (`Static-confirmed` / `Runtime-confirmed` / `Unknown`).
  2. **Conflict, Redundancy & Guardrails:** Config, schema, data-flow checks + Never Cut List.
  3. **Edge Cases & Considered-and-Not-Built:** Failure modes and intentionally skipped abstractions (KISS/YAGNI).
  4. **Stable Implementation Units (`U1, U2...`) & Rollback:** Explicit Input/Output per step and Allowed Files; never renumber existing `U-IDs`.
  5. **Acceptance Criteria & Test Cases:** Measurable checks mapped to `U-IDs` for `@verifier`.

## 3. Supreme Approval Gate (`/approve`)
Before editing source code or workflow architecture, `@lead` presents:
1. Atomic steps (`U-IDs`), exact Allowed Files, and clear **Acceptance Criteria** bullets.
2. Conflict/Redundancy audit results (halt immediately if found).
3. Pros/Cons **only** for divergent architectural options (bundle compatible items) and proactively proposes any better approach with merit & feasibility evaluation.
4. A clickable `ask_question` menu (`Approve (/approve)` / `Cancel`, or all proposed options) and awaits explicit `/approve` (respecting `session-settled:` user choices). On any agent mistake, propose a preventive rule for `AGENTS.md`/`.agents/` and obtain `/approve` first.

## 4. Build & Simplify (`/code`, `/simplify`)
1. **Pre-Action Backup:** Run `python .agents/scripts/workflow_ops.py backup --topic "<topic>" <files...>` before modifying protected files.
2. **Tier 2 Auto-Swarm Dispatch (Post-`/approve` Only):** When `auto_features.auto_swarm` is enabled and an approved plan meets `.agents/ck/context.json` **`swarm_criteria`** (default `>= 11` non-artifact files OR `>= 2` disjoint workstreams, verifiable via `workflow_ops.should_trigger_swarm`), explicitly invoke `swarm` honoring **`swarm_pool`** per `agents-and-handoff.md` §5: **`gemini-first`** *(default: `Gemini Models` to `0%` -> `Claude Models`)*, **`claude-first`** *(`Claude Models` to `0%` -> `Gemini Models`)*, or **`gemini-only`** *(strictly `Gemini Models` only — never spawn `claude-*` workers)*; apply Auto Effort per role; halt Auto-Swarm if active fallback/sole pool quota `< min_fallback_quota_pct`; use `workspace:"inherit"` with disjoint file ownership on dirty working trees. Never edit code before `/approve`.
3. **Baseline & Idempotent Re-entry:** Check `git status --short` (or backup manifest in non-Git repos); never revert pre-existing user changes; skip units already satisfied.
4. **Minimal Diff & Reuse-First Implementation:** Smallest Complete Change — **never add new code or functions unless strictly necessary** (adapt existing code for reuse or consolidate into a shared reusable function; notify the user and recommend removing any redundant/unnecessary code detected), 100% caller updates, root-cause fixes, **strictly zero reward hacking** (never bypass or remove failing conditions to force completion), zero mock data on owned code, Zero In-Code Comments (`artifacts/comments/`), `BOM=False`, relative paths only.
5. **Post-Build Simplification (`/simplify`):** Pass changes through `5` lenses — **Reuse & Consolidate** (plus alert user to remove detected redundant code), **Quality** (never disguise logic in fake config/JSON/DSL to appear smaller; check hidden coupling such as `import` side-effects, runtime registration, and string-referenced config/data before deleting dead code), **Efficiency**, **Test Value**, and **Zero In-Code Comments** (`AGENTS.md` §6.12 takes precedence over global `antislop-code`; relocate necessary notes to `artifacts/comments/YYYY-MM-DD/YYYYMMDD_comment_<topic>.md`; keep inline comments only for high-importance safety/invariant markers or mandatory directives) — without weakening validations or tests. Follow **`Behavior > Performance > Size`**: allow localized code growth during bug fixes without dropping features, **stop size-only optimization immediately once behavior checks pass**, and re-run targeted checks after any simplification (never inherit a prior pass; revert if verification regresses).

## 5. Post-Approval Auto-Fix & Closure (`/finalize`)
- **Post-Approval Auto-Fix:** When `auto_features.auto_fix` is enabled and `@verifier` reports a defect strictly inside approved scope with zero Conflict/Redundancy, `@lead` may dispatch `@builder` again without re-asking `/approve` (respecting Circuit Breaker $N \ge 3$); if `auto_fix=false`, report the failure and request a fresh `/approve` before every retry.
- **Optional Similar Root-Cause / Sibling Re-check (`ask_question`):** When `auto_features.auto_sibling_recheck` is enabled, before closing if the modified work is complex (e.g., cross-module bug/refactor, schema/contract/security change, or `auto-boost`/multi-round fix) **or** `>= 11` actual files were edited (excluding `artifacts/`/`.agents/ck/` — `workflow_ops.py diff` emits a `[SiblingRecheck]` hint on `stderr` only when enabled), offer a clickable `ask_question` option asking whether the user wants a Read-Only **Similar Root-Cause / Sibling Re-check** in other areas (per [verify-and-debug](../verify-and-debug/SKILL.md) §4; any out-of-scope `Sibling Risks` require a fresh `/approve` before editing).
- **Acceptance Evidence Closure (`/finalize`):** Verify every criterion (`Verified / Not Verified / N/A`), attach modified file links + `.diff` (`workflow_ops.py diff` — **only when `save_diff` is enabled**, skipped when `save_diff=false`), follow the **Version Numbering Policy** (`commands-and-tools.md` §4: non-functional tweaks increment `Z`, new features or critical bug fixes increment `Y`, breaking changes increment `X`) when cutting releases, suggest **[auto-learn](../auto-learn/SKILL.md)** when `auto_features.auto_learn` is enabled and recurring errors were fixed or rules were adjusted (manual `/auto-learn` still works anytime), and run `workflow_ops.py log-turn`.

## Default Coding Stack & Foundational Skills (`AGENTS.md` §10)
- **Core Stack:** Python 3.11+ (`uv`/`pip`, `pytest`, `ruff`) or TypeScript/Node.js LTS (`pnpm`/`npm`, `vitest`, `eslint`, `prettier`) + `git` checkpoints.
- **Capabilities:** `terminal_execution`, `file_system_ops`, `code_verification`, and `browser_preview`/`playwright` (frontend).
