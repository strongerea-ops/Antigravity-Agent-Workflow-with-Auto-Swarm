---
name: auto-swarm
description: "Tier 2 Multi-Agent Swarm orchestration (explicitly invokes the swarm tool after /approve when auto_features.auto_swarm=true and check-swarm criteria are met — read this skill before calling swarm)."
---

# Skill: auto-swarm

> **Purpose:** Activate Antigravity Harness's native `swarm` tool through its sanctioned skill path (*"a skill you read explicitly instructs you to call it"*) for approved Tier 2 tasks with disjoint file ownership and configurable model-pool discipline.

## 1. Mandatory Pre-Conditions (All Required)
1. **Feature Flag Enabled:** Confirm `auto_features.auto_swarm` is `true` in `.agents/ck/context.json` (never auto-invoke when disabled unless the user explicitly types `/swarm`).
2. **Explicit `/approve` Granted:** Never invoke `swarm` to edit project files before completing all `4` approval steps (`AGENTS.md` §2).
3. **Deterministic Criteria Check (`check-swarm`):** Run `python .agents/scripts/workflow_ops.py check-swarm --files <target-files...> --streams <disjoint-streams> [--quota <pct>] --json` and verify `"should_swarm": true` (honors `swarm_criteria` presets: `standard` `>= 11` non-artifact files or `>= 2` disjoint streams, `conservative`, or `aggressive`).
4. **Consolidated Pre-Action Backup:** Run `python .agents/scripts/workflow_ops.py backup --topic "<topic>" <all-planned-files...>` before spawning editing workers.

## 2. Explicit `swarm` Tool Invocation Protocol
Once §1 is satisfied, the Main Orchestrator (`@lead`) **explicitly invokes the `swarm` tool** in order:
1. Name the swarm: call `swarm` with `action: "title"`, `title: "<concise-goal>"`.
2. Inspect available model IDs if needed: call `swarm` with `action: "models"`.
3. Spawn workers per disjoint stream: call `swarm` with `action: "add"`, `name: "<worker-slug>"`, `model: "<pool-compliant-model>"`, `workspace: "<inherit|share>"`, `brief: "<exclusive file ownership + Acceptance Criteria + done condition>"`.
   - **Dirty-Tree Guardrail:** On uncommitted local changes or non-Git folders, **always use `workspace: "inherit"`** with strictly disjoint file ownership (use `workspace: "share"` only on clean committed Git trees).
   - **Zero Write Collisions:** Never assign overlapping files to two workers; keep final verification, `diff`, ADR, and `log-turn` sequential on the Main Orchestrator after all workers report back.

## 3. Configurable Model Pool (`swarm_pool`) & Runtime Switching
Follow the pool configured in `.agents/ck/context.json` (`agents-and-handoff.md` §5):
- **`gemini-first` *(default)*:** Prioritize `Gemini Models` (`gemini-pro-orchestrator-neon` / `gemini-4-neon-*` / `gemini-helium-*`) first; switch via `swarm` `action: "model"` to `Claude Models` only on quota/capacity limits.
- **`claude-first`:** Prioritize `Claude Models` (`claude-opus-5-5-*` / `claude-sonnet-5-5-*`) first; switch via `swarm` `action: "model"` to `Gemini Models` on quota/capacity limits.
- **`gemini-only`:** Strictly use `Gemini Models` only — **never spawn `claude-*` workers**.
- Never `kill` and `add` a worker just to change models; always use `swarm` `action: "model"`. If fallback/sole pool hits quota limits or the user reports `< min_fallback_quota_pct`, stop adding new workers and continue sequentially in Tier 1.

## 4. Integration, Verification & Teardown
1. Wait for worker reports, inspect modified files on disk, and run `verify_workflow.py` + `workflow_ops.py inspect --mode quick --audit-diff` (or `--mode full` for broad changes).
2. After integrating all work (merging any `share`/`branch` workspaces first), call `swarm` with `action: "kill"` for each worker to clean up.
