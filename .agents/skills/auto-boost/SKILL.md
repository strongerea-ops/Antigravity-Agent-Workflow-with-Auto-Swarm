---
name: auto-boost
description: "Automated 3-stage deep-reasoning, parallel investigation, and bounded build-verify loop (replaces routine /boost for complex problems or persistent bugs; escalates to native /boost after 3 failed attempts)."
---

# Skill: auto-boost

> **Purpose:** Deliver deep, multi-angle problem solving inside Antigravity workflows without requiring manual `/boost` on routine hard tasks. Keep heavy synthesis on the main chat model (`High`/`Extra High`) while parallel subagents gather evidence cheaply.

## 1. When to Suggest or Trigger `auto-boost`
Activate or suggest within Tier 1 (`1–10` files) **only when `auto_features.auto_boost=true`** (manual `/auto-boost` works anytime):
- **Complex or Persistent Bugs:** Unclear root cause (race conditions, cascading errors, cross-module state bugs) or a failed initial fix (`N=2`).
- **Coding:** Cross-file design, non-trivial refactoring, perf bottlenecks, or persistent test failures.
- **Visual & Video:** Multi-scene storyboards (`>= 4` scenes) requiring strict continuity (delegate image generation to `image-generator` when requested).
- **Docs & Data Analysis:** Multi-file datasets (CSV/Excel/JSON/PDF), zero-tolerance Python calculations, or cross-source reconciliation.
- *(Keep Tier 2 `swarm` for `>= 11` files or `>= 2` disjoint workstreams.)*

## 2. 3-Stage Auto-Boost Pipeline

### Stage 1 — Pre-Solve Recall & Parallel Deep Investigation (2 Disjoint Angles)
Run `workflow_ops.py learn recall --query "<symptom>" [--file "<path>"]` first so both angles receive proven fixes, ADRs, and `failed_approaches`. Dispatch `2` parallel Read-Only `invoke_subagent` calls (`@researcher`, or `TypeName: "self"` for deep critique):
1. **Angle A — Root-Cause & Structural Analyst:** Trace file paths, callers, contracts, and `Trigger -> State -> Root Cause -> Symptom`.
2. **Angle B — Edge-Case & Alternative Architect:** Generate `2–3` distinct hypotheses, counter-arguments, edge cases, and the smallest clean fix.

### Stage 2 — Deep Synthesis & Approval Gate (`@lead` + `@planner`)
- Synthesize both findings (never raw file dumps) into an ordered checklist (`U1, U2...`, Allowed Files, Input/Output, AC).
- Complete the mandatory `4`-step `/approve` gate (`AGENTS.md` §2) and Pre-Action Backup before editing protected files.

### Stage 3 — Bounded Build & Verify Loop (Max `3` Attempts)
1. **Build:** Dispatch `@builder` strictly inside the approved checklist (Minimal Diff `-U1`, Reuse-First, Zero-Mock, Zero In-Code Comments).
2. **Verify (Read-Only):** Dispatch `@verifier` to run real tests/linters, continuity checks, or independent Python re-checks. **`@verifier` NEVER edits files.**
3. **Loop & Escalation Rule:**
   - In-scope `FAIL` with zero conflicts -> `@lead` returns exact defects to `@builder` (`Post-Approval Auto-Fix`).
   - At **`N = 2`** on the same premise -> force **Attack the Premise** before retrying.
   - At **`N >= 3`** -> **STOP immediately** (zero reward hacking), summarize evidence/blockers, and offer a clickable `ask_question` menu **recommending native `/boost`** (`Enter`).
