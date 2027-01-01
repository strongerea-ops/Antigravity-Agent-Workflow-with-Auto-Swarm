---
name: auto-swarm
description: "Tier 2 Multi-Agent Swarm orchestration (explicitly invokes the swarm tool after /approve when auto_features.auto_swarm=true and check-swarm criteria are met — read this skill before calling swarm)."
---

# Skill: auto-swarm

> **Purpose:** Activate Antigravity Harness's native `swarm` tool through its sanctioned skill path for approved Tier 2 tasks with disjoint file ownership and dynamic pool discipline.

## 1. Mandatory Pre-Conditions (All Required)
1. **Feature Flag Enabled:** Confirm `auto_features.auto_swarm=true` in `.agents/ck/context.json` (never auto-invoke when disabled unless the user invokes `/swarm`).
2. **Explicit `/approve` Granted:** Complete all `4` approval steps (`AGENTS.md` §2) before spawning editing workers.
3. **Deterministic Criteria Check (`check-swarm`):** Run `workflow_ops.py check-swarm --files <files...> --streams <N> [--quota <pct>] --json` and confirm `"should_swarm": true` (`standard`: `>= 11` non-artifact files or `>= 2` disjoint streams; or `conservative`/`aggressive`).
4. **Consolidated Pre-Action Backup:** Run `workflow_ops.py backup --topic "<topic>" <all-planned-files...>` before spawning editing workers.

## 2. Explicit `swarm` Tool Invocation Protocol
Once §1 is satisfied, `@lead` invokes `swarm` in order:
1. `swarm` `action: "title"`, `title: "<concise-goal>"`.
2. `swarm` `action: "models"` — resolve live model IDs dynamically (never hardcode IDs).
3. `swarm` `action: "add"`, `name: "<slug>"`, `model: "<pool-compliant-model>"`, `workspace: "<inherit|share>"`, `brief: "<exclusive file ownership + AC + done condition>"`.
   - **Dirty-Tree Guardrail:** On uncommitted local changes or non-Git dirs, **always use `workspace: "inherit"`** with strictly disjoint ownership (`workspace: "share"` only on clean committed Git trees).
   - **Zero Write Collisions:** Keep final verification, `diff`, ADR, and `log-turn` sequential on `@lead` after all workers finish.

## 3. Dynamic Pool Policy (`swarm_pool`) & Runtime Switching
Follow [agents-and-handoff.md](../../rules/agents-and-handoff.md) §5:
- **`gemini-first` *(default)*:** Prefer Gemini pool models; fall back to Claude pool via `swarm action:"model"` on quota/capacity limits.
- **`claude-first`:** Prefer Claude pool models; fall back to Gemini pool on quota/capacity limits.
- **`gemini-only`:** Strictly Gemini models only — **never spawn Claude workers**.
- Always switch models via `swarm action:"model"` (never `kill` + `add`). Halt new workers if fallback/sole pool quota drops `< min_fallback_quota_pct` (default `20%`) and continue sequentially in Tier 1.

## 4. Integration, Verification & Teardown
1. Inspect modified files on disk and run `verify_workflow.py` + `workflow_ops.py inspect --mode quick --audit-diff` (or `--mode full`).
2. After integrating all work, call `swarm` `action: "kill"` on each worker to clean up.
