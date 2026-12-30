---
name: auto-boost
description: "Automated 3-stage deep-reasoning, parallel investigation, and bounded build-verify loop (replaces routine /boost for complex problems or persistent bugs; escalates to native /boost after 3 failed attempts)."
---

# Skill: auto-boost

> **Purpose:** Deliver deep, multi-angle problem solving inside Antigravity Desktop/CLI workflows without requiring the user to manually invoke native `/boost` on routine hard tasks. Keep heavy synthesis on the main chat model (`High`/`Extra High` effort) while parallel subagents gather evidence and run verification cheaply.

## 1. When to Suggest or Trigger `auto-boost`
Suggest (via clickable `ask_question` when choosing approaches) or automatically activate `auto-boost` within Tier 1 (`1–10` files) **only when `auto_features.auto_boost` is enabled** in `.agents/ck/context.json` (if disabled, never auto-trigger; users may still invoke `/auto-boost` manually anytime) whenever any condition holds:
- **Complex Problems or Persistent Bugs:** Root cause is unclear (race conditions, cascading build/test errors, cross-module state bugs), or an initial fix attempt failed verification.
- **Coding Profile:** Cross-file feature design, non-trivial refactoring, performance bottlenecks, or persistent test failures.
- **Visual & Video Profile:** Multi-scene storyboards (`>= 4` scenes) requiring strict character/color continuity, trend/spec research + full script/prompt sets (delegate final image generation to built-in `image-generator` subagent when requested).
- **Docs & Data Analysis Profile:** Multi-file datasets (CSV/Excel/JSON/PDF), Python cleaning/statistical calculations with zero tolerance for numeric drift, or strategic reports cross-checking external + internal sources.
- *(Keep Tier 2 `swarm` at `>= 11` files or `>= 2` disjoint workstreams to preserve quota.)*

## 2. 3-Stage Auto-Boost Pipeline

### Stage 1 — Pre-Solve Recall & Parallel Deep Investigation (2 Disjoint Angles)
Before dispatching investigation angles, run `python .agents/scripts/workflow_ops.py learn recall --query "<symptom>" [--file "<path>"]` so both angles receive proven prior fixes, relevant ADRs, and known `failed_approaches` (preventing wasted cycles on dead ends).
Dispatch `2` parallel `invoke_subagent` calls using registered Read-Only subagents (`research` / `@researcher`, or `TypeName: "self"` to inherit main-chat High Effort when deep code critique is required — avoid calling `define_subagent` and `invoke_subagent` in the same turn):
1. **Angle A — Root-Cause & Structural Analyst:** Trace exact file paths, callers/imports, data contracts, failure chain (`Trigger -> State -> Root Cause -> Symptom`), and fragile points.
2. **Angle B — Edge-Case & Alternative Architect:** Generate `>= 2–3` distinct hypotheses/approaches, counter-arguments, edge cases, and the smallest clean solution.

### Stage 2 — Deep Synthesis & Approval Gate (Main Chat Model + `@planner`)
- The main orchestrator (`@lead`, using main-chat `High`/`Extra High` model) synthesizes both investigation outputs (never raw file dumps) with `@planner` into an explicit checklist (`U1, U2...`, Allowed Files, Input/Output, Acceptance Criteria).
- Complete the mandatory `4`-step `/approve` gate (`AGENTS.md` §2) and Pre-Action Backup (`workflow_ops.py backup`) before editing protected files.

### Stage 3 — Bounded Build & Verify Loop (Max `3` Attempts)
1. **Build:** Dispatch `@builder` (or `TypeName: "self"` acting strictly as Builder on high-effort fixes) to apply only the approved checklist with Minimal Diff `-U1`, Reuse-First, Zero-Mock, and Zero In-Code Comments.
2. **Verify (Strictly Read-Only):** Dispatch `@verifier` to execute real tests/linters, continuity audits, or independent Python number re-checks. **`@verifier` MUST NEVER edit files directly.**
3. **Loop & Escalation Rule:**
   - If `@verifier` reports `FAIL` within approved scope and zero Conflict/Redundancy, `@lead` returns exact error logs/defects to `@builder` (`Post-Approval Auto-Fix`).
   - At **$N = 2$** failures on the same premise, force **Attack the Premise** (challenge the core assumption before retrying).
   - **After `3` failed attempts (`N >= 3` — unresolved after 3 tries):** **STOP immediately** (never brute-force past `3` attempts and never engage in reward hacking). Summarize verified root-cause findings, attempted fixes, and blockers, and present a clickable `ask_question` menu **recommending that the user invoke Antigravity's native `/boost` command** (type `/boost` in chat and press `Enter`) to mobilize maximum deep-reasoning capacity together.
