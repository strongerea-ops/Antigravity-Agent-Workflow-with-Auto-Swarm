# Commands, Hooks & Tooling Hygiene Rules

> **Scope:** Canonical single source of truth (SSOT) for all `25` `workflow_ops.py` CLI subcommands, [.agents/hooks.json](../hooks.json) contracts, `artifacts/`/`Ref/` retention, tool promotion, and `vX.Y.Z` versioning. Daily quick commands live in [AGENTS.md](../../AGENTS.md) §1.

## 1. Hook Runner CWD Contract & Built-In Guards
- Antigravity runs `.agents/hooks.json` commands with **`CWD = .agents/`**; all script paths resolve relative to `.agents/` (e.g., `scripts/workflow_hooks.py`). Switch `python` to `python3` on Linux/macOS if needed.
- **Built-In `PreToolUse` Guards (`workflow_hooks.py`):**
  - Requires today's SHA-256 Pre-Action Backup before `edit_file`/`write_file` on protected workflow/source paths (verifies latest backup integrity/size/symlink fail-closed; allows subsequent same-day edits once backed up) and scopes outside-repo writes to safe session Artifact/Browser Sandbox paths only.
  - Prompts at runtime (`decision: "ask"`/`"force_ask"`, never silently allowed even when `amber_policy=off`) for Git branch creation (`AMBER-git-branch-create`: `checkout -b/-B`, `switch -c/--create`, `branch <name>`) after all Tier Red checks run, and blocks destructive Git commands (`reset --hard`, `clean -f`, `checkout -- .`, unleased force-push including `HEAD:+branch`, alias/config injection).
  - Blocks pipe-to-shell (`curl`/`wget ... | [sudo -E|env] sh/bash`, `irm | iex`), root wipes (`rm -rf /`, `rm -rf ~`), and auto-deletion/relocation of `artifacts/` or `Ref/`, plus direct shell mutation of core workflow files. Safe FD redirects (`2>&1`, `1>&2`, `>&2`, `*>&1`, `>&-`) are allowed.
  - **3-Tier Command Risk Engine (`workflow_ops.py check-command`):**
    - **🔴 Tier Red:** Deterministically blocked by `PreToolUse` (`decision: "deny"`) — destructive Git, pipe-to-shell, root wipes, protected-path deletion.
    - **🟠 Tier Amber:** Enforced at runtime via `decision: "ask"` default (or `"force_ask"` via `setup --amber-policy force_ask`; prompt-only via `off`) with a `4`-part plain warning *(what it does, risk/impact, Dry-Run, Rollback)*. Single unchained `check-command` calls are exempted; allowlisted `amber_command_warn` telemetry is logged.
      - *Covered commands:* `DROP TABLE`, `TRUNCATE`, unfiltered `DELETE FROM`, `prisma migrate reset`, `alembic downgrade`, `rm -rf` outside protected paths, `chmod 777`, `chown -R`, `--force-with-lease`, `git rebase`, `commit --amend`, `stash drop/clear`, `npm publish`, `twine upload`, `terraform apply/destroy`, `kubectl delete`, `docker system prune`, `Set-ExecutionPolicy`, `pip install --force-reinstall`.
    - **🟢 Tier Green:** Runs silently.
  - Evaluates optional `FORBIDDEN_COMMAND_PATTERNS` and records allowlisted `guardrail_blocks` counters (never raw commands/secrets).
- **`PostToolUse (run_command)` Auto-Capture & Escalation:**
  - Captures sanitized command-failure skeletons (Zero-Secrets) in `.agents/ck/learning_memory.json` and queues a one-shot `[Auto-Recall on Command Failure]` hint when a verified lesson matches.
  - Tracks `consecutive_cmd_failures` per skeleton (passing matching commands reset the counter; probe binaries are ignored) to queue a one-shot `pending_auto_boost_hint` (`N=2` when `auto_boost=true`; `N>=3` Circuit Breaker recommending `/boost`) delivered via `PreInvocation`.
  - **No Unattended Rule Retirement:** Recurring promoted rules (`recurred_after_promotion >= 2`) surface as `PROMOTED_RECURRING`; retire explicitly via `learn verify-outcome --id <id> --result obsolete` after `/approve`.
- **`PreInvocation` / `PostInvocation` (`context-usage-meter`):** Reads `input_tokens + cache_read_tokens` from `transcriptPath`, renders a zero-token 4-level bar (`🟢 <45%/450K`, `🟡 >=450K|45%`, `🟠 >=60%`, `🔴 >=80%`) via `metadata.user_markdown` (custom capacities via `CONTEXT_METER_CAPACITY_MAP` or `.agents/ck/context_capacity.json`), debounced in session `scratch/.context_meter_state.json`.
- **`alert-stop-gate` (`hooks.json`, `enabled: false` Stop hook):** Optional opt-in `Stop` hook running `python scripts/workflow_hooks.py stop` (`timeout: 10`); disabled by default (`enabled: false`) so normal sessions incur zero extra Stop-turn blocking.

## 2. Full `workflow_ops.py` CLI Reference (All `25` Subcommands)
| Category | Command | Purpose |
|---|---|---|
| **Setup & Config** | `setup --lang "<L>" --profile <coding\|visual-video\|docs-data\|all-in-one> --save-diff <on\|off> --auto-preset <minimal\|balanced\|full> [--amber-policy ask\|force_ask\|off] [--protect-dir <d>] [--auto-swarm on\|off ...] [--swarm-pool <p>] [--swarm-trigger <t>] [--dry-run]` | One-shot Initial Setup Wizard (backup, profile deploy, language lock, `auto_features`, gated swarm config) |
| **Setup & Config** | `scan-project [--apply] [--profile <id>] [--exclude <dir>] [--json]` | Detect project profile, stack, dirs, commands & preflight; `--apply` populates placeholders with backup |
| **Setup & Config** | `preflight [--profile <id>] [--python <path>] [--json]` | Read-only Environment Preflight check (auto-detects `.venv`/`venv`) |
| **Setup & Config** | `set-language --lang "<L>"` | Update `{{CHAT_AND_ARTIFACTS_LANGUAGE}}` permanently (creates backup) |
| **Setup & Config** | `check-placeholders [--guide] [--active-only] [--profile <id>] [--json]` | Scan unfilled `{{PLACEHOLDER}}` tokens (profile-aware with `--active-only`) |
| **Setup & Config** | `set-placeholders --set KEY=VALUE [...] [--dismiss-upgrade-notice]` | Fill placeholders safely with backup or dismiss post-upgrade notice |
| **Setup & Config** | `version [--json]` | Print workflow name and version metadata (`.agents/version.json`) |
| **Backup & Diff** | `backup --topic "<t>" <files...>` | SHA-256 Pre-Action Backup (`backup/` auto-prunes entries `> 30` days) |
| **Backup & Diff** | `diff [--backup "<d>"] --output "artifacts/diffs/YYYY-MM-DD/<t>.diff" [--force]` | Unified `-U1` diff with secret redaction; honors `save_diff` unless `--force` |
| **Backup & Diff** | `rollback --backup "<d>" [--apply]` | Dry-run default; `--apply` restores SHA-256 backups & removes `absent` files |
| **Backup & Diff** | `prune --keep-days 30 [--apply]` | Prune expired `backup/` entries only (never touches `artifacts/` or `Ref/`) |
| **Verify & Risk** | `inspect --mode <quick\|full\|tools-only> [--test-filter "<p>"] [--audit-diff] [--domain-check] [--tool <p>] [--fail-fast] [--json] [--report <p>]` | Unified health gate (`quick` <15s smoke, `full` 100% tests, `tools-only` reusable helpers) |
| **Verify & Risk** | `check-command "<cmd>" [--fail-on red\|amber] [--json]` | 3-Tier Command Risk Engine (Red/Amber/Green + 4-part guidance) |
| **Verify & Risk** | `check-swarm --files <f...> [--streams N] [--quota N] [--json]` | Tier 2 Auto-Swarm criteria gate (`auto_swarm`, `swarm_criteria`, `swarm_pool`) |
| **Verify & Risk** | `audit-diff [--base <ref\|backup>] [--diff-file "<p>"] [--json]` | Anti-Quick-Fix diff gate (`5` shortcut/weakening anti-patterns) |
| **Verify & Risk** | `suggest-tools --task "<t>" [--profile <id>] [--check-env] [--json]` | 4-layer tool & provisioning advisor (CLI/local helpers, Harness, stack, MCP) |
| **Memory & Ops** | `task <add\|update\|list\|done\|archive> [--priority P0-P3] [--depends-on <id>] [--owner <o>] [--blueprint <p>] [--sort priority]` | Persistent task tracking (`.agents/ck/tasks.json`) |
| **Memory & Ops** | `learn <record-error\|record-correction\|recall [--record-telemetry]\|mine\|list\|promote\|dismiss\|verify-outcome\|profile\|prune> ...` | Evolutionary learning & offline 4-source recall (`recall` is read-only by default; `.agents/ck/learning_memory.json` v1.2.0) |
| **Memory & Ops** | `bug <add\|list\|update\|close\|summary> ...` | Structured Bug Ledger (`.agents/ck/bugs.json`; requires root-cause + verify-cmd to close Critical/Major) |
| **Memory & Ops** | `adr --title "<t>" --context "<c>" --decision "<d>" [--refs <r...>]` | Record `ADR-NNN` in `artifacts/project-memory/` and update index |
| **Memory & Ops** | `stats [--conversation-id "<id>"] [--json]` | Quantitative workflow telemetry (tasks, bugs, confessions, backups, ADR, learning, context) |
| **Memory & Ops** | `log-turn --title "<t>" --summary "<s>"` | Log conversation turn, update `README.md`, rotate Rolling `15` Checkpoints |
| **Memory & Ops** | `context-usage [--conversation-id "<id>"] [--json]` | Inspect 4-level context memory usage bar from `transcript.jsonl` |
| **Memory & Ops** | `install-context-plugin` | Install bundled Context & Quota Pie-Chart sidecar plugin globally |
| **Memory & Ops** | `handoff --objective "<next>" --conversation-id "<id>" [--completed/--settled/--next/--blockers/--touched ...]` | Generate new-window handoff packet (`.agents/ck/HANDOFF.md` + `artifacts/handoffs/`) |

*Standalone workflow auditor:* `python .agents/scripts/verify_workflow.py [--root "<path>"]` (validates schema, links, profiles, hooks, hygiene, and non-blocking bloat warnings).

## 3. Tool Storage, Artifact Retention & Promotion Hygiene
- Check `artifacts/tools/README.md` before writing a new local helper script to avoid duplication.
- **Never Auto-Delete `artifacts/`:** User-managed reference material; notify and recommend updates/removal if an artifact conflicts with current rules.
- **No Workspace `artifacts/scratch/`:** Always put disposable one-off scripts in Antigravity's per-session scratch directory (`<appDataDir>/brain/<conversation-id>/scratch/`).
- **Reusable Helpers (`artifacts/tools/`):** Comply with Senior Invariants (`BOM=False`, relative paths, no hardcoded drive letters), index in `artifacts/tools/README.md`, and run via `workflow_ops.py inspect --tool artifacts/tools/<script>.py`.
- **Core Tooling (`.agents/scripts/`):** Pure Python 3.10+ stdlib only; promote recurring invariant checks into unit tests or `.agents/scripts/`.

## 4. Version Numbering Policy (`vX.Y.Z`)
- **Patch (`Z`):** Docs, wording, formatting, non-behavioral tweaks (`v1.9.2` -> `v1.9.3`).
- **Minor (`Y`):** New features or critical/security bug fixes (`v1.9.2` -> `v1.10.0`).
- **Major (`X`):** Breaking architectural/incompatible changes (`v1.10.0` -> `v2.0.0`).
- **Zero-Drift Sync:** Keep `.agents/version.json`, `AGENTS.md`, `install.py` (`REPO_VERSION`), `README.md`, `CHANGELOG.md`, and Git tag (`^v\d+\.\d+\.\d+$`) identical on every release.
