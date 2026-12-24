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
3. Check Never Cut List (`{{NEVER_CUT_LIST}}`), **Anti-Reward Hacking** (no bypassed issues or deleted/weakened failing conditions to force completion), fresh verification evidence (reported test logs/exit codes must come from a run after the latest edit — no inherited `PASS` and no timeouts counted as pass/skip), redundant/unnecessary code (notify user and recommend removal), Zero-Mock, Zero In-Code Comments (notes in `artifacts/comments/`, allowing only high-importance exceptions/directives), crash-hiding `try-except`, `BOM=False`, no hardcoded drive letters, no truncation ellipses, and clean `.agents/ck/last_alert.log`.
4. Issue `Static Audit: PASS / FAIL / PARTIAL / NOT AUDITED` with severity-ranked findings (`Critical`, `Major`, `Minor`) back to `@lead`.

## 4. Optional Similar Root-Cause / Sibling Re-check (Read-Only)
- **Trigger (User Opt-In Only):** Offer/run only when `auto_features.auto_sibling_recheck` is enabled in `.agents/ck/context.json` (or when explicitly requested by the user) and the user accepts `@lead`'s optional pre-closure prompt (offered when modified work is complex or `>= 11` non-artifact files were edited, excluding `artifacts/`/`.agents/ck/`).
- **Method:** Take the root-cause or anti-pattern just fixed (e.g., regex edge cases, trust-boundary validation, state/error handling, path/BOM hygiene) and scan/grep sibling files outside the current diff (use `@researcher` or `run_workflow` for wide scopes).
- **Strict Read-Only & Scope Guard:** Never edit files outside the `/approve`d scope directly — report findings separately as **`Sibling Risks`** (`File:Line`, shared pattern, severity) back to `@lead` so the user can decide and grant a fresh `/approve` if fixes are desired.

## 5. Post-Task Auto-Learn Handover (`auto-learn`)
When `auto_features.auto_learn` is enabled in `.agents/ck/context.json` (or on explicit `/auto-learn`), after closing a recurring error fix or whenever the user provides additional instructions to modify workflow rules, hand off to **[auto-learn](../auto-learn/SKILL.md)** to select the cheapest durable guard (`Test/Lint -> Rule -> Skill -> Solution Doc`), check existing files first to avoid duplication, and present a Proposal for `/approve` before editing.

## Default Coding Verification Stack (`AGENTS.md` §10)
- Always run type-check, linter (`ruff`/`eslint`), and unit tests (`pytest`/`vitest`) via `code_verification`, plus `browser_preview`/`playwright` console checks for frontend apps before marking complete.
