---
name: verify-and-debug
description: "Dynamic test execution (/test), Causal-Chain RCA debugging (/debug), Read-Only static diff auditing (/audit), Circuit Breaker N >= 3 (recommend /boost), and Auto-Learn handover."
---

# Skill: verify-and-debug

> **Active Agents:** `@verifier` (Read-Only QA & Static Audit) and `@lead` (Escalation, Circuit Breaker & Compound Learning Closure).

## 1. Dynamic Verification (`/test`)
1. **Preflight Check:** Confirm test isolation (no destructive production writes, no forbidden commands).
2. **Real Execution Only:** Run `{{TEST_COMMAND}}`, `{{LINT_COMMAND}}`, and `python .agents/scripts/verify_workflow.py` (plus `python -m unittest discover -s .agents/scripts -p "test_*.py" -v` when scripts change).
3. **Truthful Reporting & Fresh Re-verification:** Output exact commands, pass/fail counts, exit codes, verdict (`PASS / FAIL / PARTIAL / NOT RUN`), pre-existing failures, and `Untested Scope`. **Never Inherit a Pass Across Changes** — re-run checks after any edit; timeouts or truncated outputs count as `FAIL`. Never mock owned code.

## 2. Systematic Debugging & Causal-Chain RCA (`/debug`)
0. **Pre-Solve Recall (`learn recall`):** Run `workflow_ops.py learn recall --query "<symptom>" [--file "<path>"]` first for proven fixes, ADRs, and `failed_approaches`.
1. **Reproduce & Evidence:** Capture exact traceback, inputs, `file:line`, and observed vs expected behavior.
2. **Hypothesis -> Prediction -> Check:** State a falsifiable hypothesis, predict the test result, and verify.
3. **Causal Chain:** Trace `Trigger -> Intermediate State -> Root Cause -> Symptom` and fix root cause (never hide with broad `try-except` or dummy defaults).
4. **Attack the Premise (`N = 2`):** After `2` failed fixes on the same premise, stop and challenge assumptions (wrong file, runner, stale cache, contract, OS line endings).
5. **Circuit Breaker (`N >= 3`):** After `3` consecutive failed attempts on the same root cause, **stop immediately** (never reward-hack), emit `HALT_CIRCUIT_BREAKER` to `@lead` with evidence/blockers, and **recommend native `/boost`** (`Enter`).

## 3. Read-Only Static Diff Audit & Anti-Quick-Fix Gate (`/audit`)
1. Inspect `git diff -U1` (or `workflow_ops.py diff`) against scope, and run **`workflow_ops.py audit-diff`** to catch `5` shortcut anti-patterns: swallowed errors, skipped/weakened tests, unjustified suppressions, shortcut markers (`HACK`/`WORKAROUND`/`FIXME`), and test expectation tampering.
2. Trace `Caller -> Changed Code -> Consumer/Side Effects` for 100% caller/test/config updates and no unwired parameters.
3. Audit Never Cut List (`{{NEVER_CUT_LIST}}`), **Anti-Reward Hacking**, **Secret & Dependency Hygiene**, fresh test evidence, redundant code, Zero-Mock, Zero In-Code Comments (`artifacts/comments/`), crash-hiding `try-except`, `BOM=False`, no hardcoded drive letters, no truncation ellipses, and clean `.agents/ck/last_alert.log`.
4. Issue `Static Audit: PASS / FAIL / PARTIAL / NOT AUDITED` with severity-ranked findings (`Critical`, `Major`, `Minor`) to `@lead`.

## 4. Zero-Defect Critical Bug Hunt (`/bug-hunt`) — 6-Stage Protocol
1. **Discovery Sweep (4 Layers):** Static/AST/Lint (`verify_workflow.py`, `audit-diff`, linter) -> Contract/Callers -> Dynamic/Edge/Cross-OS (`inspect --mode full`) -> Hook/Security Fuzz (`check-command`).
2. **Severity Triage:** Log confirmed defects via `workflow_ops.py bug add --title "..." --severity <critical|major|minor> --files ...` synced to `artifacts/bug-reports/README.md`.
3. **Recall + RCA:** Run `learn recall` + trace Causal Chain; log dead ends via `--failed-approach`.
4. **Red -> Green Fix:** Write failing regression test -> Pre-Action Backup -> root-cause fix -> fresh re-verification (`Exit 0`) + clean `audit-diff`.
5. **Sibling Sweep Loop:** Scan sibling files until `Critical=0, Major=0, Minor=0` and `Pass Rate=100%` (Read-Only `@verifier`, `N>=3` -> `/boost`, Checkpoint Pause at round `6` or Context `>= 60%`).
6. **Evolutionary Closure:** Close each bug via `workflow_ops.py bug close --id <BUG-NNN> --root-cause "<rc>" --verify-cmd "<cmd>" --record-learning` (CLI enforces `--root-cause` and `--verify-cmd` for Critical/Major) and archive major fixes in `artifacts/solutions/`.

## 5. Optional Similar Root-Cause / Sibling Re-check (2-Step Flow)
- **Step 1 — Opt-In Trigger:** Offer only when `auto_features.auto_sibling_recheck=true` (or user requests it) before closing complex work or `>= 11` non-artifact files edited.
- **Step 2 — Mode Selection (`ask_question`):**
  1. **`Perform standard verification` (Read-Only):** Scan sibling files outside the diff strictly Read-Only and return **`Sibling Risks`** (`File:Line`, pattern, severity) to `@lead` for fresh `/approve`.
  2. **`Continue fixing until the bug count reaches 0 and the pass rate reaches 100%` (Per-Run Opt-In Loop):** Acts as scoped per-run `/approve` (even if persistent `auto_fix=false`, without modifying `context.json`) strictly for real in-project Defects.
     - Keep `@verifier` Read-Only; `@lead` dispatches `@builder` with Pre-Action Backup + Fresh Re-Verification + Zero Reward Hacking each round.
     - Split Enhancements out for separate `/approve`; halt on external core edits, conflicts, breaking contracts/schemas, security/PII policy changes, or paid batch costs.
     - Track `N >= 3` per root cause -> `HALT_CIRCUIT_BREAKER` + `/boost`; **Checkpoint Pause** at round `6` or Context `>= 60%` (carry round & `N` counts in `HANDOFF.md`).

## 6. Post-Task Auto-Learn Handover (`auto-learn`)
When `auto_features.auto_learn=true` (or on explicit `/auto-learn`), after recurring fixes or rule updates hand off to [auto-learn](../auto-learn/SKILL.md) to pick the cheapest durable guard (`Test/Lint -> Rule -> Skill -> Solution Doc`) and request `/approve`.

## Default Coding Verification Stack (`rules.md` §5)
- Run type-check, linter (`ruff`/`eslint`), unit tests (`pytest`/`vitest`), dependency/secret screening, headless `playwright` (or `@lead` -> `browser` subagent), and multimodal `read_file` screenshots for frontend apps.
