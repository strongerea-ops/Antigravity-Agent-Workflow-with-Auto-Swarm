---
name: plan-and-build
description: "End-to-end planning, approval, implementation, simplification, and closure lifecycle (/vibe, /design, /approve, /code, /simplify, /finalize) with @planner, Tier 1 auto-scaling, Pre-Action Backup, and optional .diff output."
---

# Skill: plan-and-build

> **Core Rules:** Reference [AGENTS.md](../../../AGENTS.md) (§1–§4) and [rules.md](../../rules/rules.md). Governs `/vibe`, `/design`, `/approve`, `/code`, `/simplify`, and `/finalize`.

## 1. Proportional Triage & Dynamic 5-Role Routing (`/vibe`)
- **Dynamic Routing:** `[User] -> @lead -> (if missing info) @researcher -> @planner -> @builder -> @verifier`. Skip `@researcher`/`@planner` on small, clear tasks (straight to `@builder -> @verifier`). Pass structured summaries only.
- **Tier 0 (Inline):** 1–2 line low-risk fixes or concise Q&A (`<= 3` reads).
- **Tier 1 (`invoke_subagent` + `auto-boost`):** `1–10` files obeying Parallel Guardrails (`rules.md` §4). When `auto_features.auto_boost=true` and bugs persist or complexity is high, activate/suggest [auto-boost](../auto-boost/SKILL.md); reserve native `/boost` for `N>=3` unresolved attempts.
- **Tier 2 (`swarm` / `run_workflow`):** Only when `auto_features.auto_swarm=true` and `workflow_ops.py check-swarm` passes `swarm_criteria` (default `standard`: `>= 11` non-artifact files or `>= 2` disjoint streams), read [auto-swarm](../auto-swarm/SKILL.md) to invoke `swarm` per auto-swarm §2 / rules.md §4 (`workspace:"inherit"` on dirty trees). Wide read-only fan-outs use `run_workflow`.

## 2. Strategy, Pre-Solve Recall, Tool Advisor & Blueprint (`@planner`, `/design`, `/grill-me`, `/plan`)
- **Pre-Solve Recall & Tool Advisor:** Before designing non-trivial work, run `workflow_ops.py learn recall --query "<topic>" [--file "<path>"]` (offline `4` sources, active even in `Balanced`) and `workflow_ops.py suggest-tools --task "<task>" [--check-env]` (Reuse-First over `artifacts/tools/`, Harness, stack, MCP). (`@planner` requests these outputs from `@lead`.)
- Guide unclear goals to native **`/grill-me`** (clickable option) or rough plans to native **`/plan`** / `@planner` via `/design`.
- Blueprints live under `artifacts/blueprints/YYYY-MM-DD/YYYYMMDD_blueprint_<topic>.md` with: *(1)* As-Is vs To-Be evidence, *(2)* Conflict/Redundancy & Never Cut List, *(3)* Edge cases & Considered-and-Not-Built, *(4)* Stable `U-IDs` (Allowed Files + Input/Output + Rollback), *(5)* Measurable AC & test cases (incl. migration compat and perf benchmarks).

## 3. Supreme Approval Gate (`/approve`) & Working-Example Proposals
Before modifying code or workflow architecture, `@lead` completes all `4` steps:
1. Atomic `U-IDs`, exact Allowed Files, and measurable **Acceptance Criteria**.
2. Conflict/Redundancy audit + `7`-dimension **Blind-Spot Pre-Check** (rollback, compat, `check-command` Red/Amber/Green & secrets, edge/Cross-OS, perf/tokens, sibling/4-profile parity, companion docs).
3. Pros/Cons **only** on divergent options + proactive better proposals; for complex/visual ideas, offer opt-in **working-example demo** (`generative_ui` or session `scratch/`, zero project mutations, higher-token warning, text-only when Context `>= 60%`).
4. Same-turn clickable **`ask_question`** menu (`Approve (/approve)` / `Cancel` or options); await explicit `/approve`. On any agent mistake, propose a preventive rule for `/approve` first.

## 4. Build & Simplify (`/code`, `/simplify`)
1. **Pre-Action Backup:** Run `workflow_ops.py backup --topic "<topic>" <files...>` before modifying protected files.
2. **Tier 2 Auto-Swarm Dispatch (Post-`/approve` Only):** Confirm `auto_features.auto_swarm=true` + `workflow_ops.py check-swarm`, read [auto-swarm](../auto-swarm/SKILL.md), resolve live IDs via `swarm action:"models"`, honor `swarm_pool` (`gemini-first` / `claude-first` / `gemini-only`) per `agents-and-handoff.md` §5, switch via `swarm action:"model"`, and use `workspace:"inherit"` on dirty trees.
3. **Baseline & Idempotency:** Check `git status --short` (or backup manifest); preserve pre-existing edits and skip completed `U-IDs`.
4. **Minimal Diff & Reuse-First:** Smallest Complete Change, consolidate before creating (flag redundant code), 100% caller updates, root-cause fixes, **zero reward hacking**, zero mocks on owned code, Zero In-Code Comments (`artifacts/comments/`), `BOM=False`, relative paths only.
5. **Post-Build `/simplify`:** Check `5` lenses — **Reuse & Consolidate**, **Quality** (no fake config/DSL hiding; check hidden coupling), **Efficiency**, **Test Value**, **Zero In-Code Comments** (`AGENTS.md` §2). Follow **`Behavior > Performance > Size`**, stop size-only tuning once checks pass, and re-run targeted checks.

## 5. Post-Approval Auto-Fix & Closure (`/finalize`)
- **Post-Approval Auto-Fix:** When `auto_features.auto_fix=true` and `@verifier` finds an in-scope defect with zero conflicts, `@lead` may dispatch `@builder` without re-asking `/approve` (Circuit Breaker `N>=3`); if `auto_fix=false`, request fresh `/approve` before retries.
- **2-Step Sibling Re-check (`auto_features.auto_sibling_recheck`):** On complex work or `>= 11` non-artifact files (`[SiblingRecheck]` on `stderr`), Step 1 asks to opt in; Step 2 picks **(1) `Perform standard verification`** (Read-Only `Sibling Risks` for `/approve`) OR **(2) `Continue fixing until the bug count reaches 0 and the pass rate reaches 100%`** (per-run opt-in even if `auto_fix=false`; Read-Only `@verifier`, backup + fresh check, zero reward hacking, real defects only, `N>=3` halt, Checkpoint Pause at round `6` or Context `>= 60%`) per [verify-and-debug](../verify-and-debug/SKILL.md) §5.
- **Mandatory 4-Pillar ADR:** Run `workflow_ops.py adr` on any **major change** or **multiple minor changes** (`>= 3` non-artifact files or distinct edits/task; `log-turn` and `verify_workflow.py` warn on ADR drift).
- **Evidence Closure:** Verify every criterion (`Verified / Not Verified / N/A`), save `.diff` only when `save_diff=true`, follow `commands-and-tools.md` §4 (`vX.Y.Z`) on releases, suggest [auto-learn](../auto-learn/SKILL.md) when `auto_learn=true`, and run `workflow_ops.py log-turn`.

## Default Coding Stack & Foundational Skills (`rules.md` §5)
- **Core Stack:** Python 3.11+ (`uv`/`pip`, `pytest`, `ruff`) or TypeScript/Node LTS (`pnpm`/`npm`, `vitest`, `eslint`, `prettier`) + `git`.
- **Capabilities:** `terminal_execution`, `file_system_ops`, `code_verification`, headless `playwright`, and `@lead` -> built-in `browser` subagent.
