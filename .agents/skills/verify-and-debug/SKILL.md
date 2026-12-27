---
name: verify-and-debug
description: "Dynamic test execution (/test), Causal-Chain RCA debugging (/debug), Read-Only static diff auditing (/audit), Circuit Breaker N >= 3 (recommend /boost), and Auto-Learn handover."
---

# Skill: verify-and-debug

> **Active Agents:** `@verifier` (Read-Only QA & Static Audit) and `@lead` (Escalation, Circuit Breaker & Compound Learning Closure).

## 1. Dynamic Verification (`/test`)
1. **Preflight Check:** Confirm test environment isolation (no destructive production writes, no forbidden commands).
2. **Real Execution Only:** Run `{{TEST_COMMAND}}`, `{{LINT_COMMAND}}`, and `python .agents/scripts/verify_workflow.py` (plus `python -m unittest discover -s .agents/scripts -p "test_*.py" -v` when scripts change).
3. **Truthful Reporting & Fresh Re-verification:** Output exact command, pass/fail counts, exit code, verdict (`PASS / FAIL / PARTIAL / NOT RUN`), pre-existing failures separated clearly, and explicit `Untested Scope`. **Never Inherit a Pass Across Changes** — after any edit or simplification, re-run all checks in scope rather than carrying over a prior `PASS`; treat command timeouts or truncated outputs as `FAIL` (never `PARTIAL`/`SKIP`). Never mock owned code to force a green test.

## 2. Systematic Debugging & Causal-Chain RCA (`/debug`)
When tests fail or bugs occur, do **not** guess-patch:
1. **Reproduce & Evidence:** Capture exact traceback, inputs, file:line, and observed vs. expected behavior.
2. **Hypothesis -> Prediction -> Check:** State a falsifiable hypothesis, predict what a targeted read/test will show, and verify.
3. **Causal Chain:** Trace `Trigger -> Intermediate State -> Root Cause -> Symptom` and fix at the root cause (never hide with broad `try-except` or dummy defaults).
4. **Attack the Premise ($N = 2$):** After `2` failed fix attempts on the same premise, stop and explicitly challenge the underlying assumption (wrong file, wrong runner, stale cache, mismatched contract, OS line endings).
5. **Circuit Breaker & >3 Attempts Escalation ($N \ge 3$):** After `3` consecutive failed attempts on the same root cause (reset on pass, new root cause, or environment failure), **never exceed `3` failed attempts and never engage in reward hacking** — emit `HALT_CIRCUIT_BREAKER` to `@lead`, summarize verified root-cause evidence and blockers, and **recommend that the user invoke native `/boost`** (type `/boost` + `Enter`) to resolve it collaboratively.

## 3. Read-Only Static Diff Audit (`/audit`)
1. Inspect `git diff -U1` (or `python .agents/scripts/workflow_ops.py diff` in non-Git repos) against approved scope.
2. Trace `Caller -> Changed Code -> Consumer/Side Effects` to verify 100% caller/test/config updates and no unwired parameters.
3. Check Never Cut List (`{{NEVER_CUT_LIST}}`), **Anti-Reward Hacking** (no bypassed issues or deleted/weakened failing conditions to force completion), **Secret & Dependency Hygiene** (screen diffs for leaked keys/tokens/PII and run package audits when dependencies change), fresh verification evidence (reported test logs/exit codes must come from a run after the latest edit — no inherited `PASS` and no timeouts counted as pass/skip), redundant/unnecessary code (notify user and recommend removal), Zero-Mock, Zero In-Code Comments (notes in `artifacts/comments/`, allowing only high-importance exceptions/directives), crash-hiding `try-except`, `BOM=False`, no hardcoded drive letters, no truncation ellipses, and clean `.agents/ck/last_alert.log`.
4. Issue `Static Audit: PASS / FAIL / PARTIAL / NOT AUDITED` with severity-ranked findings (`Critical`, `Major`, `Minor`) back to `@lead`.

## 4. Optional Similar Root-Cause / Sibling Re-check (2-Step Flow)
- **Step 1 — Opt-In Trigger:** Offer/run only when `auto_features.auto_sibling_recheck` is enabled in `.agents/ck/context.json` (or when explicitly requested by the user) before closing complex work or `>= 11` non-artifact edited files (excluding `artifacts/`/`.agents/ck/`).
- **Step 2 — Mode Selection (Immediately After Selecting `Optional Similar Root-Cause / Sibling Re-check`):** `@lead` presents a clickable `ask_question` menu with `2` modes:
  1. **`Perform standard verification` (Read-Only):** Scan/grep sibling files outside the current diff for the same root-cause or anti-pattern (use `@researcher` or `run_workflow` for wide scopes) strictly Read-Only and report findings separately as **`Sibling Risks`** (`File:Line`, shared pattern, severity) back to `@lead` for user review and fresh `/approve` before any edit.
  2. **`Continue fixing until the bug count reaches 0 and the pass rate reaches 100%` (Per-Run Opt-In Iterative Fix Loop):** Selecting this mode acts as explicit per-run `/approve` (even if persistent `auto_features.auto_fix=false`, without changing saved settings) to iteratively fix real in-project Defects found during sibling verification until **bug count = `0`** (`Critical 0 / Major 0 / Minor 0`) and **pass rate = `100%`**, strictly enforcing:
     - **Read-Only Verifier & Exclusive Dispatcher:** `@verifier` remains 100% Read-Only and returns findings to `@lead`, who dispatches `@builder` with Pre-Action Backup before every newly touched file and requires Fresh Re-Verification after every edit (never inherit a prior `PASS` or engage in reward hacking).
     - **Scope & Safety Boundary:** Fix real in-project Defects only (never modify external project core functionality); split Enhancement Proposals out for separate `/approve`; halt and request fresh `/approve` if a fix introduces conflicts, breaking contract/schema changes, high-risk security/PII policy changes, or paid batch cost expansion.
     - **Circuit Breaker & Checkpoint Pause:** Track consecutive failures per root cause ($N \ge 3$ on the same root cause -> `HALT_CIRCUIT_BREAKER` and recommend native `/boost`); if round `6` completes or Context reaches `≥60%` with bugs still remaining, pause to report progress and ask via `ask_question` whether to continue or `/handoff` first (when creating `/handoff`, carry forward the current round number and per-root-cause retry counts $N$ in `HANDOFF.md`).

## 5. Post-Task Auto-Learn Handover (`auto-learn`)
When `auto_features.auto_learn` is enabled in `.agents/ck/context.json` (or on explicit `/auto-learn`), after closing a recurring error fix or whenever the user provides additional instructions to modify workflow rules, hand off to **[auto-learn](../auto-learn/SKILL.md)** to select the cheapest durable guard (`Test/Lint -> Rule -> Skill -> Solution Doc`), check existing files first to avoid duplication, and present a Proposal for `/approve` before editing.

## Default Coding Verification Stack (`rules.md` §5)
- Always run type-check, linter (`ruff`/`eslint`), unit tests (`pytest`/`vitest`), and dependency/secret screening via `code_verification`, plus headless `playwright` (or `@lead` -> built-in `browser` subagent) and multimodal `read_file` screenshot inspection for frontend apps before marking complete.
