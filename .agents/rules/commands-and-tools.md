# Commands, Hooks & Tooling Hygiene Rules

> **Scope:** Read when configuring [.agents/hooks.json](../hooks.json), running expanded workflow CLI commands (`rollback`, `prune`, `inspect`, `stats`), managing `artifacts/`/`Ref/` retention, or promoting reusable helper scripts. Core commands live in [AGENTS.md](../../AGENTS.md) §1.

## 1. Hook Runner CWD Contract & Built-In `PreToolUse` Guards
- Antigravity executes `.agents/hooks.json` commands with **`CWD = .agents/`**.
- All script paths inside `.agents/hooks.json` MUST resolve relative to `.agents/` (e.g., `scripts/workflow_hooks.py`).
- On Linux/macOS environments where `python` is not aliased to Python 3, switch `python` to `python3` inside `.agents/hooks.json` while keeping relative script paths intact.
- **Deterministic Built-In `PreToolUse` Guards (`workflow_hooks.py`):**
  - Blocks `edit_file`/`write_file` on protected workflow/source files if today's Pre-Action Backup is missing.
  - Blocks unauthorized Git branch creation (`git checkout -b/-B`, `git switch -c/--create`, `git branch <name>`) and destructive Git commands (`git reset --hard`, `git clean -f`, `git checkout -- .`).
  - Blocks automatic deletion/relocation commands targeting `artifacts/` or `Ref/` (`rm`, `del`, `Remove-Item`, `shutil.rmtree`, `os.remove`, `.unlink(`) and blocks direct shell mutation/deletion of core workflow files (`AGENTS.md`, `.agents/hooks.json`, `.agents/{rules,agents,skills,scripts,workflows,templates}`) bypassing Pre-Action Backup.
  - Evaluates optional project-specific regex patterns in `FORBIDDEN_COMMAND_PATTERNS`.
  - Records fail-safe guardrail near-miss counters (`guardrail_blocks`) into `.agents/ck/learning_memory.json` using allowlisted policy codes only (never stores raw commands or secrets).
- **`PreInvocation` / `PostInvocation` (`context-usage-meter`):** Reads live `input_tokens + cache_read_tokens` from `transcriptPath`, renders a 4-level inline bar (`🟢 <45%/450K`, `🟡 ≥450K/45% approaching orange`, `🟠 ≥60%`, `🔴 ≥80%`) via `metadata.user_markdown` (zero tokens to model; supports custom model capacity maps via `CONTEXT_METER_CAPACITY_MAP` or `.agents/ck/context_capacity.json`), and debounces threshold alerts in session `scratch/.context_meter_state.json`.

## 2. Expanded CLI Reference (`rollback`, `prune`, `inspect`, `stats`, `learn`, `adr`, `context-usage`, `install-context-plugin`)
```bash
python .agents/scripts/workflow_ops.py rollback --backup "<dir>" [--apply]  # Dry-run default; --apply restores (SHA-256) & removes absent
python .agents/scripts/workflow_ops.py prune --keep-days 30 [--apply]       # Backup-only (max 30d; auto-runs on backup; never touches artifacts/ or Ref/)
python .agents/scripts/workflow_ops.py inspect --mode quick                 # quick | full | tools-only (+ --tool, --fail-fast, --json, --report)
python .agents/scripts/workflow_ops.py stats [--conversation-id "<id>"] [--json]  # Telemetry summary (tasks, bugs, confessions, backups, ADR, learning, context)
python .agents/scripts/workflow_ops.py learn <record-error|record-correction|mine|list|promote|dismiss|verify-outcome|profile|prune> ...  # Bounded self-improvement CLI (Zero-Secrets)
python .agents/scripts/workflow_ops.py adr --title "<t>" --context "<c>" --decision "<d>" [--refs <r...>]  # Record ADR-NNN & update project-memory README
python .agents/scripts/workflow_ops.py context-usage [--conversation-id "<id>"] [--json]  # 4-level Context Memory Usage bar from transcript.jsonl
python .agents/scripts/workflow_ops.py install-context-plugin               # Install Context & Quota Pie-Chart sidecar plugin globally
```

## 3. Tool Storage, Artifact Retention & Promotion Hygiene
- Check `artifacts/tools/README.md` before writing a new local helper script to avoid duplication.
- **Artifacts Are User-Managed Reference Materials (Never Auto-Delete):** Never automatically delete any file under `artifacts/`. If a document in `artifacts/` conflicts with current operations or rules, proactively notify the user and recommend how to address it (update, mark superseded, or let the user remove it).
- **No Workspace `artifacts/scratch/` Saves:** Never save one-off probes, disposable scripts, or temporary logs under workspace `artifacts/scratch/` (or root `scratch/`) — always use Antigravity's built-in per-session scratch folder (`<appDataDir>/brain/<conversation-id>/scratch/`) for temporary files.
- **Reusable Local Tools (`artifacts/tools/`):** Clean reusable diagnostic/inspection scripts to comply with Senior Invariants (`BOM=False`, relative paths, no hardcoded drive letters), save them under `artifacts/tools/`, and index them in `artifacts/tools/README.md`. They can be executed safely via `workflow_ops.py inspect --tool artifacts/tools/<script>.py`.
- **Core Production Workflow Tooling (`.agents/scripts/`):** Keep Git-tracked workflow, hook, verifier, and unit test scripts here (pure Python 3.10+ stdlib only).
- **Promotion Rule:** Clean and promote reusable scripts from session scratch into `artifacts/tools/`, and recurring invariant checks into the project's test suite or `.agents/scripts/`.

## 4. Version Numbering Policy (`vX.Y.Z`)
- **Minor non-functional changes** (docs, wording, formatting, non-behavioral tweaks) → increment the **3rd digit (`Z` — Patch)**, e.g., `v1.9.2` → `v1.9.3`.
- **Significant changes** (**adding new features** or **fixing critical/security bugs**) → increment the **2nd digit (`Y` — Minor)** and reset `Z = 0`, e.g., `v1.9.2` → `v1.10.0`.
- **Breaking architectural / incompatible changes** → increment the **1st digit (`X` — Major)** and reset `Y = 0, Z = 0`, e.g., `v1.10.0` → `v2.0.0`.
- **Zero-Drift Release Sync:** Keep `.agents/version.json`, `AGENTS.md`, `install.py` (`REPO_VERSION`), `README.md`, `CHANGELOG.md`, and the Git release tag (`^v\d+\.\d+\.\d+$`) identical on every release.
