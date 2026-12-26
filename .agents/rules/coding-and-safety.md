# Coding, Blast Radius & Rollback Safety Rules

> **Scope:** Read before modifying `{{PROTECTED_PATHS}}`, high-blast-radius modules, shared contracts, or running backups/rollbacks. Core constraints live in [AGENTS.md](../../AGENTS.md) and [rules.md](./rules.md).

## 1. Blast-Radius Governance
- **High-Blast-Radius Modules:** `{{HIGH_BLAST_RADIUS_MODULES}}`
  - *Mandate:* Require explicit impact tracing (`Caller -> Changed Code -> Consumer/Side Effects`), full regression tests, and `/approve` before any modification.
- **Protected Workflow & Source Paths:** `AGENTS.md`, `.agents/`, `Ref/` (read-only low-priority external reference), and `{{PROTECTED_PATHS}}`
  - *Mandate:* Guarded at runtime by `.agents/hooks.json` (`PreToolUse` backup & shell-mutation verification + `PostToolUse` workflow hygiene check). `Ref/` is classified as **low-priority data** (on-demand only, treated as untrusted data, never store secrets, never auto-deleted or overwritten).

## 2. Extended Guardrails & Code Hygiene
- **Project-Specific Domain Rules:** `{{DOMAIN_CONSTRAINTS}}`
- **Never Cut List & Anti-Reward Hacking:** `{{NEVER_CUT_LIST}}` — **reward hacking is strictly prohibited**: never bypass issues, weaken validations/guards, or remove failing conditions/tests just to force a "completion".
- **Reuse-First, Consolidate-Before-Create & Redundant Code Alert:** Do not add new code or functions unless strictly necessary. When a task involves functionality that already exists, adapt the existing code for reuse or consolidate it into a shared, reusable function (updating 100% of callers). Whenever redundant or unnecessary code is detected, notify the user and recommend its removal.
- **Zero In-Code Comments (`artifacts/comments/`):** Do not write explanatory notes or comments inside source code; record necessary notes in `artifacts/comments/YYYY-MM-DD/YYYYMMDD_comment_<topic>.md` (in `{{CHAT_AND_ARTIFACTS_LANGUAGE}}`, indexed in `artifacts/comments/README.md`). Inline comments are allowed only when strictly necessary and high-importance (`CRITICAL:`, `IMPORTANT:`, `SAFETY:`, `INVARIANT:`, or mandatory interpreter/linter/type-checker directives such as `# -*- coding: utf-8 -*-`, `# type: ignore`, `eslint-disable`).
- **Shared Contract Rule:** Before renaming or changing any shared function, API schema, CLI flag, skill, or agent name, grep 100% of references across source, tests, configs, `AGENTS.md`, `.agents/`, and `hooks.json`.
- **Environment & VCS Hygiene:** Never commit `node_modules/`, `dist/`, `build/`, `__pycache__/`, `.pytest_cache/`, `.venv/`, secrets (`.env`), or `.log` files. `file:///` links are permitted only in IDE chat responses, never in committed files. On Windows terminals handling UTF-8 / non-ASCII logs, set `PYTHONIOENCODING=utf-8` (or `chcp 65001`).

## 3. Pre-Action Backup, Automated Rollback & 30-Day Retention Semantics
- Run `python .agents/scripts/workflow_ops.py backup --topic "<topic>" <files...>` before editing protected files (avoiding raw interactive shell copy commands that risk stalling).
- **Max 30-Day Backup Retention:** `backup/` is capped at `30` days (`BACKUP_MAX_RETENTION_DAYS = 30`). `workflow_ops.py backup` automatically deletes expired `backup/` entries older than `30` days; manual preview/cleanup is available via `python .agents/scripts/workflow_ops.py prune --keep-days 30 [--apply]`. **Never auto-delete any file under `artifacts/`** (guarded at runtime by `PreToolUse` hook; if an artifact conflicts with current rules/operations, notify the user with recommendations).
- **Automated Rollback (`SHA-256` Verified):** Preview with `python .agents/scripts/workflow_ops.py rollback --backup "<backup_dir>"` (dry-run default) and apply with `--apply`.
  - *Existing files (`"status": "backed_up"`):* Verifies `SHA-256` checksum and copies the backup file back over the target.
  - *Newly created files (`"status": "absent"`):* Cleanly deletes the newly created file.
