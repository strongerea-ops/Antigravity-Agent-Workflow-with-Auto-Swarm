# Coding, Blast Radius & Rollback Safety Rules

> **Scope:** Read before modifying `{{PROTECTED_PATHS}}`, high-blast-radius modules, shared contracts, or running backups/rollbacks. Core constraints live in [AGENTS.md](../../AGENTS.md) and [rules.md](./rules.md).

## 1. Blast-Radius Governance
- **High-Blast-Radius Modules:** `{{HIGH_BLAST_RADIUS_MODULES}}`
  - *Mandate:* Require explicit impact tracing (`Caller -> Changed Code -> Consumer/Side Effects`), full regression tests, and `/approve` before any modification.
- **Protected Workflow & Source Paths:** `AGENTS.md`, `.agents/`, `Ref/` (read-only low-priority external reference), and `{{PROTECTED_PATHS}}`
  - *Mandate:* Guarded at runtime by `.agents/hooks.json` (`PreToolUse` backup & shell-mutation checks + `PostToolUse` hygiene check). `Ref/` is **low-priority untrusted data** (on-demand only, no secrets, never auto-deleted or overwritten).

## 2. Extended Guardrails & Code Hygiene
- **Project-Specific Domain Rules:** `{{DOMAIN_CONSTRAINTS}}`
- **Never Cut List & Anti-Reward Hacking:** `{{NEVER_CUT_LIST}}` — never bypass issues, weaken validations/guards, or remove failing conditions/tests just to force completion.
- **Reuse-First & Redundant Code Alert:** Adapt existing code or consolidate into shared reusable functions (updating 100% of callers) before adding new code. Notify the user and recommend removing redundant/unnecessary code.
- **Zero In-Code Comments (`artifacts/comments/`):** Do not write explanatory notes inside source code; record them in `artifacts/comments/YYYY-MM-DD/YYYYMMDD_comment_<topic>.md` (in `{{CHAT_AND_ARTIFACTS_LANGUAGE}}`, indexed in `artifacts/comments/README.md`). Inline comments are allowed only for `CRITICAL:`, `IMPORTANT:`, `SAFETY:`, `INVARIANT:`, or mandatory directives (`# -*- coding: utf-8 -*-`, `# type: ignore`, `eslint-disable`).
- **Shared Contract Rule:** Grep 100% of references across source, tests, configs, `AGENTS.md`, `.agents/`, and `hooks.json` before renaming/changing shared functions, schemas, CLI flags, skills, or agents.
- **Environment & VCS Hygiene:** Never commit `node_modules/`, `dist/`, `build/`, `__pycache__/`, `.pytest_cache/`, `.venv/`, `.env`, or `.log`. `file:///` links are chat-only. On Windows handling non-ASCII logs, set `PYTHONIOENCODING=utf-8` (or `chcp 65001`).

## 3. Pre-Action Backup, Rollback & 30-Day Retention
- Run `python .agents/scripts/workflow_ops.py backup --topic "<topic>" <files...>` before editing protected files.
- **Max 30-Day Backup Retention:** `backup/` is capped at `30` days (`BACKUP_MAX_RETENTION_DAYS = 30`); `backup` auto-prunes expired entries (`prune --keep-days 30 [--apply]` previews/cleans manually). **Never auto-delete `artifacts/`** (enforced by `PreToolUse`).
- **Automated Rollback (`SHA-256` Verified):** Preview with `workflow_ops.py rollback --backup "<backup_dir>"` (dry-run default); apply with `--apply` (restores `backed_up` files after checksum check; deletes `absent` newly created files).
