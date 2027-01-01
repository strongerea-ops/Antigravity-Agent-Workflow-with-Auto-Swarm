# Changelog — Antigravity Agent Workflow with Auto-Swarm
# บันทึกการเปลี่ยนแปลง (Changelog)

> **Language / เลือกภาษา:** [English](#english) | [ภาษาไทย](#ภาษาไทย)  
> **Project Overview / ภาพรวมโปรเจกต์:** [README.md](./README.md) | [MANUAL_EN.md](./manual/MANUAL_EN.md) | [MANUAL_TH.md](./manual/MANUAL_TH.md)

---

## English

All notable changes to **Antigravity Agent Workflow with Auto-Swarm** are documented in this file in reverse chronological order.

### [v1.18.1] — 2027-01-01 — Balanced 50/50 Context & Quota Side Pane Layout

#### Improved
- **Equal 50/50 Context Memory & Quota Usage Card Sizing (`.agents/templates/plugins/context-meter/sidecars/context_bar/styles.css`, `index.html`):** Updated `.ctx-card` and `.quota-card` to `flex: 1 1 0` (preserving `min-height: auto` to prevent content clipping on short panes), vertically centered `.ctx-grid` and `.q-pie-item` inside evenly distributed `.q-group` rows, removed bottom dead space above `.ftr`, and bumped stylesheet cache-busting to `?v=10` (`11/11` Node tests passing).

---

### [v1.18.0] — 2027-01-01 — SSOT Lean Architecture, Least-Privilege Subagents, Hardened Hooks U1–U4 (AST Diff Gate & Runtime Branch Ask) & Upgraded 5-Category Bilingual Context Meter

#### Added & Upgraded
- **5-Category Bilingual Context Meter & Compact Quota Side Pane (`.agents/templates/plugins/context-meter/`, `workflow_ops.py`):** Split Context Memory into `5` color-coded usage categories (*Conversation*, *Tools*, *Subagents*, *AI Thinking*, *System & Rules*) with a `Ring: Type` / `Ring: Level` toggle, synced plugin UI language (`ui_config.json`: Thai/English via `setup`, `set-language`, or `install-context-plugin --language`), added `.agents/ck/context_capacity.json` & `CONTEXT_METER_CAPACITY_MAP` overrides, filtered `PLANNER_RESPONSE` token records accurately, reset `aria-valuenow`, moved `Weekly`/`5h` labels above rings with color-coded reset countdowns (`<25%`/`Full` green, `25–50%` orange, `>50%` red), and compacted the Quota Usage box (`~245px`, Option A, `?v=9`) so cards and footer fit cleanly without vertical overflow (`11/11` Node tests passing).
- **SSOT Prompt Bloat Reduction, Dynamic 2-Pool Swarm Policy & Output Mode Precedence (`AGENTS.md`, `.agents/rules/`, `.agents/agents/`, `4` Profiles, `verify_workflow.py`):** Cut active Markdown bloat across rules/agents/profiles (zero drift across all `4` profiles sharing a single core), added the explicit Output Mode & Filename Precedence Table, unified the Retry Ladder, replaced hardcoded model matrices with Dynamic 2-Pool runtime resolution (`swarm action:"models"`), and added non-blocking bloat `[WARN]` guards plus fenced-code-block skipping & `OSError` resilience in `verify_workflow.py`.
- **Least-Privilege Subagents & Domain-Leak Cleanup (`.agents/agents/`, `4` Profiles):** Enforced `mainAgent: false` on Read-Only/specialist subagents, tightened `sandbox` policies, and removed cross-domain leaks with automated parity tests.
- **Refreshed `v1.18.0` End-to-End Flowcharts & Bilingual Manuals (`.github/assets/workflow-flowchart-{en,th}.jpg`, `README.md`, `manual/`):** Re-rendered pixel-sharp `2688x1512` EN & TH workflow flowcharts and synced all `6` manuals plus `README.md` and `CHANGELOG.md` to `v1.18.0`.

#### Hardened & Fixed
- **Hooks U1–U4 Security & Ergonomics Revision (`workflow_hooks.py`, `workflow_risk.py`, `test_workflow_ops_and_hooks.py`):**
  - **U1 (`_has_today_backup`):** Switched to Fail-Closed latest-backup integrity verification (`backup_sha == expected_sha`, `size`, `timestamp`, `st_nlink == 1`, full-chain symlink/junction checks across `backup_root` → `files/` → backup & `live_path`) allowing clean same-day multi-edits without mid-task backup churn while keeping `status == "absent"` Fail-Safe.
  - **U2 (`_is_session_artifact_path`):** Expanded outside-repo write allowlist strictly to safe top-level session Artifacts (`.html,.htm,.md,.png,.jpg,.jpeg,.webp,.svg,.json,.txt,.csv,.pdf`), `scratch/`, and `browser_sandbox/{uploads,references}/` (requiring absolute `artifactDirectoryPath`, pre-`resolve()` symlink/junction chain checks, hardlink rejection, and executable extension blocking).
  - **U3 (`AMBER-git-branch-create` Runtime `ask`):** Converted Git branch creation (`checkout -b/-B`, `switch -c`, `worktree -b`, `branch <name>`) from hard-deny to always-prompt runtime confirmation (`decision: "ask"` / `"force_ask"`, never silently `"allow"` even when `amber_policy=off`), deferred until **all** Tier Red `deny` checks finish (preventing short-circuit downgrade on chained destructive commands), and hardened `BUILTIN_GIT_ALIAS_RE` (`GIT_CONFIG_COUNT`/`GIT_CONFIG_KEY_*`, `git config alias.*`, `include.path`) plus combined branch flags (`-vC`, `-fc`, `-fM`).
  - **U4 (Python `ast` Fail-Closed `test_expectation_tampering`):** Added 1:1 canonical AST assertion cancellation `(func_name, core_args, non_msg_keywords)` on `.py` tests (pure `msg`-only changes produce `0` false positives; value changes, side-effectful `msg`, `assertAlmostEqual` precision edits, and `SyntaxError`/non-Python cases fall back Fail-Closed to regex `[MAJOR]`).
- **Performance, Read-Only `learn recall` & Sibling Re-check Fixes (`verify_workflow.py`, `workflow_learning.py`, `workflow_hooks.py`, `workflow_ops.py`):** Accelerated `audit_workspace` (`6.6s` → `2.4s`), made `learn recall` strictly Read-Only by default (`--record-telemetry` opt-in), fixed `PostToolUse` non-zero exit capture with fast zero-exit early return, closed `21` verified defects from Sibling Re-check, and expanded regression coverage to `87` Python tests + `11` Node tests.

---

### [v1.17.0] — 2026-12-30 — Evolutionary Problem-Solving, Sanctioned Auto-Swarm Skill & `check-swarm`, Runtime Tier Red/Amber Hooks, PostToolUse Escalation & Recall, Anti-Quick-Fix Gate, Bug Ledger `/bug-hunt`, 4-Layer Tool Advisor & `manual/` Hub

#### Fixed & Optimized
- **Shell Guard False-Positive, Zero-Space Redirect & Security Parity Hardening (`workflow_hooks.py`, `workflow_risk.py`, `workflow_ops.py`):** Replaced bare redirect regexes with shared `_FILE_REDIRECT_PAT` so read-only commands using FD redirects (`2>&1`, `1>&2`, `>&2`, `*>&1`, `>&-`) are allowed cleanly while real file redirects (`>`, `>>`, `2>`, `&>`, including zero-space `>AGENTS.md`, `>.agents/ck/context.json`, `>Ref/note.txt`, `>backup/a.txt`) are deterministically blocked; hardened `workflow_risk.py` for short-flag combos (`git push -fu`/`-fv`), `git -C.`/`--git-dir` wrappers, `rm -r -f` / PowerShell `Remove-Item`/`ri` root wipes, `sudo`/`env` shell pipes, `<src>:+<dst>` force-push refspecs, comment-interleaved swallowed errors, and multiset assertion cancellation in `test_expectation_tampering` (eliminating false positives when adding new assertions alongside unchanged ones); added quote-state `_inline_pem_continues_multiline` diff redaction so single-line PEM literals/comments never over-redact subsequent code lines while preserving multiline key redaction; and auto-cleared stale `.agents/ck/last_alert.log` when editing `artifacts/**/*.md` resolves all audit errors.
- **Learning Candidates Parity, `stats`/`wontfix` Accuracy, Solution Secret Gate & Repeatable `--failed-approach` (`workflow_learning.py`, `workflow_hooks.py`, `workflow_ops.py`):** Fixed `learn list --candidates-only` to include `PROMOTED` entries with `recurred_after_promotion >= 2` (`PROMOTED_RECURRING`) aligned with `SessionStart`, separated `wontfix` (`⚪` `[WONTFIX]`) from `resolved` (`✅`) in `stats` and bug-report classification while aggregating `.agents/ck/bugs.json` primarily plus non-duplicate markdown fallback, enforced Zero-Secrets (`assert_no_secrets`) inside `_save_promoted_solution()`, and made `--failed-approach` repeatable (`action="append"`) on `learn` and `bug`.
- **Fast `inspect --mode quick` + `--test-filter` + `--audit-diff` (`workflow_ops.py`, `workflow_risk.py`):** Tuned `--mode quick` to run `verify_workflow` plus fast smoke tests (`< 15s`, >90% faster than full suite) and added `--test-filter "<pattern>"` plus optional `--audit-diff` / `--audit-diff-base` gate in `inspect`.
- **Profile Parity, Section-Reference Validator, Doc Drift Gate & Zero-Mutation Alignment (`verify_workflow.py`, `4` Profiles, `.agents/rules/`, `.agents/skills/`):** Fixed stale `verify-and-debug/SKILL.md §4` → `§5` Sibling Re-check refs, wired `learn recall` and `auto-swarm`/`check-swarm` across all `4` profiles with deterministic `verify_workflow.py` checks for `SKILL.md §N` section refs, `PostToolUse` `run_command` coverage, and doc/CLI drift (`7 Skills` and `check-swarm` across `workflow-ops/SKILL.md`, `commands-and-tools.md`, `manual/MANUAL_{EN,TH}.md`, and Starter-Kit `README.md`), and aligned docs to state clearly that recurring promoted rules are flagged without unattended `RETIRED` mutation.

#### Added
- **Sanctioned Tier 2 `auto-swarm` Skill (`7` Skills), `check-swarm` CLI & `Auto-Triage` Visibility (`.agents/skills/auto-swarm/SKILL.md`, `AGENTS.md`, `rules.md`, `4` Profiles, `workflow_ops.py`):** Added dedicated `auto-swarm/SKILL.md` so Antigravity Harness's native `swarm` tool activates cleanly through its sanctioned skill path after `/approve` (honoring `auto_features.auto_swarm`, `swarm_pool` `gemini-first`/`claude-first`/`gemini-only`, `swarm_criteria`, Dirty-Tree `workspace:"inherit"`, and `swarm action:"model"` pool switching), surfaced concise `Auto-Triage / Auto-Boost / Auto-Swarm` rules directly in always-loaded `AGENTS.md`, wired `workflow_ops.py check-swarm --files <f...> [--streams N] [--quota N] [--json]` (opt-in `default=False` aligned with `Balanced` preset), and added `check-swarm` recommendations in `suggest-tools` for large/parallel multi-file tasks.
- **`PostToolUse (run_command)` Auto-Capture, One-Shot `PreInvocation` Recall & Consecutive Failure Escalation (`hooks.json`, `workflow_hooks.py`):** Registered `run_command` under `workflow-hygiene-postcheck` `PostToolUse` with probe/diagnostic/user-cancel filters, Zero-Secrets command skeletonizing, automatic failure recording into `learning_memory.json`, one-shot `PreInvocation` `[Auto-Recall on Command Failure]` hints, and skeleton-scoped consecutive failure tracking (`N=2` `[Auto-Boost Trigger]` honoring `auto_features.auto_boost` with symlink-safe fail-closed config read, `N>=3` `[Circuit Breaker]` recommending native `/boost`, and targeted auto-reset only when the matching command skeleton succeeds without probe commands wiping the counter).
- **Evolutionary Learning & Offline Recall Engine (`workflow_learning.py`, `learning_memory.json` `v1.2.0`):** Extracted modular Pure-Python stdlib engine (auto-upgrading `v1.1.0` seamlessly), added normalized root-cause fingerprinting (stripping timestamps, line numbers, UUIDs, hex, and temp paths), `--root-cause`, `--tags`, `--files`, repeatable `--failed-approach`, `--verify-cmd`, and `--severity` (all Zero-Secrets checked), offline 4-source BM25/token+path+tag `learn recall` (`learning_memory.json`, `artifacts/solutions/`, `artifacts/bug-reports/` + `bugs.json`, `artifacts/project-memory/` ADRs) separating Passive Recall from Active Rule Promotion, expanded `learn mine` (solutions, confessions, reviews, `guardrail_blocks`, and module hotspots), stale-knowledge warnings in `verify_workflow.py`, and learning effectiveness metrics (`recall_hits`, `useful_rate`, `recurrence_rate`) in `stats`.
- **3-Tier Command Risk Engine, Runtime Tier Red/Amber Enforcement & Anti-Quick-Fix Diff Gate (`workflow_risk.py`, `workflow_hooks.py`, `workflow_ops.py`):** Added `check-command "<cmd>"` and runtime `PreToolUse` enforcement classifying Red (`deny`), Amber (`decision: "ask"` by default or `"force_ask"` / `"off"` via `setup --amber-policy`, emitting 4-part warnings and `amber_command_warn` telemetry with `context.json` tamper guard and safe single-command exemption for `workflow_ops.py check-command`), and Green (`allow`); added `audit-diff` deterministically detecting `5` shortcut anti-patterns.
- **Structured Bug Ledger, 6-Stage `/bug-hunt`, 7-Dimension Blind-Spot Advisor, 4-Layer Tool Advisor & Dedicated `manual/` Hub (`workflow_learning.py`, `workflow_ops.py`, `install.py`, `manual/`, `.github/`):** Added `bug <add|list|update|close|summary>` (`.agents/ck/bugs.json` synced to `artifacts/bug-reports/README.md` with mandatory `--root-cause` + `--verify-cmd` gate for closing `Critical`/`Major` bugs and `--record-learning` integration), 6-stage `/bug-hunt` protocol, 7-Dimension Proactive Blind-Spot Advisor, `suggest-tools --task "<goal>" [--check-env]` across `4` layers, and consolidated all bilingual guides into `manual/` (`manual/README.md`, `MANUAL_{EN,TH}.md`, `QUICK_GUIDE_{EN,TH}.md`, `CAPABILITIES_GUIDE_{EN,TH}.md`) with automatic `LEGACY_ROOT_MANUALS` backup/cleanup migration in `install.py --upgrade` and refreshed `README.md`, `CONTRIBUTING.md`, PR/Issue templates, and flowcharts.

---

### [v1.16.2] — 2026-12-27 — Permanent Checksum Alignment (Immutable Release Asset URL, `--verify-release`, CI Checksum Smoke-Test & `.gitattributes` LF Lock)

#### Fixed & Hardened
- **Immutable Release Asset Alignment (`install.py`):** Pointed default `REPO_ZIP_URL` directly to the deterministic GitHub Release asset (`.../releases/download/v1.16.2/Antigravity-Agent-Workflow-with-Auto-Swarm-v1.16.2.zip`) matching `SHA256SUMS.txt` 100%, added `--verify-release` (fetches `SHA256SUMS.txt` from the matching release for fail-closed SHA-256 verification), and added a safe HTTP 404 fallback to the tag source archive strictly when no checksum verification is requested.
- **CI End-to-End Checksum Smoke-Test (`.github/workflows/release.yml`):** Updated URL pinning assertions to verify the release asset & `SHA256SUMS.txt` URLs, and added an automated smoke-test step that parses `dist/SHA256SUMS.txt` and runs `install.install_from_zip_bytes(..., expected_sha256=...)` against the built release archive before uploading assets.
- **Cross-Platform Line Ending Stability (`.gitattributes`, `workflow_ops.py`, `workflow_hooks.py`, `test_workflow_ops_and_hooks.py`):** Added `.gitattributes` enforcing `eol=lf` for code/docs/JSON/YAML and `binary` for images/archives to prevent Windows `LF <-> CRLF` drift from invalidating SHA-256 backup/archive checksums, registered `.gitattributes` in project-scan ignore lists, and added unit tests covering `SHA256SUMS.txt` parsing, `--verify-release` fail-closed guards, and 404 fallback behavior.

---

### [v1.16.1] — 2026-12-27 — Windows 8.3 Short-Path Fix in `inspect --domain-check`

#### Fixed
- **Windows 8.3 Short-Path Normalization (`workflow_ops.py`):** Added `root = root.resolve()` at the entry of `_run_domain_check` so resolving `assets/manifest.json` targets against temporary or Windows 8.3 short paths (such as `<TempDir>/RUNNER~1/...` on GitHub Actions `windows-latest`) matches the canonical repo root cleanly without false `path outside repo root` errors.

---

### [v1.16.0] — 2026-12-27 — Three-Workflow Capability Upgrades, Profile-Aware Placeholders, Environment Preflight & Profile Integrity Guard

#### Added & Changed
- **Profile-Aware Placeholders, Standalone `preflight`, New Options & Cross-Module Hardening (`workflow_ops.py`, `workflow_hooks.py`, `install.py`, `project_fanout.py`):** Synced `PROFILE_OPTIONAL_PLACEHOLDERS` identically across `workflow_ops.py`, `workflow_hooks.py`, and `install.py` (with automated parity tests), added profile-tailored `--guide` examples (`TASK_1–3` + `all-in-one`), standalone Read-Only `preflight [--profile] [--python] [--json]` (pure `PathFinder.find_spec` without executing `__init__.py`, CWD-filtered `_safe_which`, `.venv`/`venv` auto-detection, stack-conditional Coding checks, boolean-only `GEMINI_API_KEY`), `setup --protect-dir` (repeatable) + `--dry-run` + saved `placeholder_values` preservation + profile-aware default protected dirs + strict profile allowlist & junction guards, `scan-project --profile` + `--exclude` + `confidence`/`signals` + bounded reads, `inspect --domain-check` (Asset Manifest, stdlib PII & Excel `.xlsx` formula error checks in `output/`), secret redaction in `diff`, fail-closed corrupt `context.json` handling, tightened `ref_protection` regex, and symlink-safe `project_fanout.py`.
- **Coding Profile Upgrades (`coding.json`, active `.agents/`, `rules.md` §5):** Replaced nonexistent `browser_preview` references with accurate Antigravity routing (`@lead` -> built-in `browser` subagent for live UI verification; `@builder`/`@verifier` -> headless `playwright` via `run_command`), added Dependency Audit (`npm audit`/`pip-audit`) & Secret Diff Screening in `@verifier`, added DB/API migration backward-compatibility & before/after performance benchmark gates in `@planner`, and synced `Working-Example Proposals` + `4-Pillar ADR Check` into `coding.json`.
- **Visual & Video Profile Upgrades (`visual-video.json`, `rules.md` §5):** Resolved the `@verifier` `commandExecutionPolicy` contradiction (`sandbox` read-only `ffprobe`/`ffmpeg` inspection aligned with YAML frontmatter), added **Proxy/Draft-First** & batch paid media cost `/approve` gates, **Asset Manifest**, platform UI safe-zone checks, `ffmpeg` audio loudness/clipping checks, and native multimodal `read_file` inspection on images/keyframes/video/audio.
- **Docs & Data Analysis Profile Upgrades (`docs-data.json`, `rules.md` §5):** Added **PII & Data Privacy Guardrails** + large-table profiling guard (no raw huge-table dumps into chat), **Reproducible Audit Trail** (calculation script + provenance/row counts/rounding rules), **Fact / Assumption / Recommendation** Executive Summary split, and multimodal `read_file` (`formulas`/`visual`/`page_image`) QA on `.xlsx`/`.pdf`/`.docx`/`.png` deliverables.
- **Primary Chat Model Guidance (`Neon`+ Planning -> `/handoff` -> `Helium` Implementation) (`MANUAL_EN.md`, `MANUAL_TH.md`, `QUICK_GUIDE_EN.md`, `QUICK_GUIDE_TH.md`):** Added clear guidance recommending a **`Neon`-tier or higher** primary chat model (`Gemini Neon`, `Orchestrator (Neon)`, or `Gemini Carbon`) for reliable `/approve` and `ask_question` menus, along with a step-by-step **`Neon+` (plan & approve) -> `/handoff` -> `Helium` (fast implementation)** pattern preserving deterministic hook safety and explaining when to return to `Neon+`.
- **All-in-One Sync, 2-Step Optional Sibling Re-check, Profile Integrity Guard & Guides (`all-in-one.json`, `coding.json`, `visual-video.json`, `docs-data.json`, `workflow_ops.py`, `verify_workflow.py`, `test_workflow_ops_and_hooks.py`, `CAPABILITIES_GUIDE_*.md`, `MANUAL_*.md`, `README.md`):** Mirrored all domain upgrades into `all-in-one.json`, upgraded **Optional Similar Root-Cause / Sibling Re-check** into a **2-step `ask_question` flow** across all `4` profiles and `[SiblingRecheck]` hints (after selecting Sibling Re-check, pick **`Perform standard verification`** Read-Only OR **`Continue fixing until the bug count reaches 0 and the pass rate reaches 100%`** with Pre-Action Backup, Fresh Re-Verification, Circuit Breaker $N \ge 3$ per root cause, and Checkpoint Pause), extended `verify_workflow.py` to audit every `.agents/templates/profiles/*.json` file (10-element schema, `VALID_TOOLS`, policy-body contradiction check, and banned `browser_preview` check), added regression tests including active-file parity with `coding.json`, and synced bilingual Capabilities Guides & Manuals.

---

### [v1.15.3] — 2026-12-27 — Installer & Link Integrity Fix for Capabilities Guides

#### Fixed
- **Installer & Ownership Sync (`install.py`, `workflow_ops.py`, `workflow_hooks.py`):** Added `CAPABILITIES_GUIDE_EN.md` and `CAPABILITIES_GUIDE_TH.md` to `WORKFLOW_ITEMS`, `PROTECTED_EXISTING`, `WORKFLOW_OWNED_TOP_FILES`, and `EXISTING_PROJECT_IGNORED_FILES` so fresh installs, upgrades, and project scans include both bilingual Capabilities Guides cleanly.
- **Target-Project Relative Link Fix (`CAPABILITIES_GUIDE_EN.md`, `CAPABILITIES_GUIDE_TH.md`):** Replaced header `./README.md` link with `./AGENTS.md` (which is always installed into target projects) so `verify_workflow.py` and `inspect --mode quick` pass cleanly in installed repositories.
- **Unit Test Coverage (`test_workflow_ops_and_hooks.py`):** Updated installer and 4-profile setup deployment tests to bundle and verify both Capabilities Guides (`56/56` Python tests + `5/5` Node tests passing).

---

### [v1.15.2] — 2026-12-27 — Bilingual Capabilities & Field Guides, Plain-Language Quick Guides & Documentation Hub Refresh

#### Added & Changed
- **Capabilities & Field Guides (`CAPABILITIES_GUIDE_EN.md`, `CAPABILITIES_GUIDE_TH.md`):** Added comprehensive, easy-to-understand English and Thai guides covering what the workflow can do, how it helps, target audiences, suited task types, competencies organized by job function, features grouped by user type, and field-specific recommendations (tools, complementary skills, strategic planning approaches, and best practices) for `Coding`, `Visual & Video`, `Docs & Data Analysis`, and `All-in-one` projects.
- **Plain-Language Quick Guides (`QUICK_GUIDE_EN.md`, `QUICK_GUIDE_TH.md`):** Added Section 7 (*"Who Is This For? / Quick Field Tips"*) matching each profile to simple, actionable advice with direct links to the new Capabilities & Field Guides.
- **Documentation Hub & Manual Cross-Links (`README.md`, `MANUAL_EN.md`, `MANUAL_TH.md`):** Added quick-access links to `CAPABILITIES_GUIDE_EN.md` and `CAPABILITIES_GUIDE_TH.md` in the top navigation bar, Documentation Hub table, and manual headers while retaining all existing technical details intact.

---

### [v1.15.1] — 2026-12-27 — Backward-Compatibility Patch (`tasks.json` Legacy Safety, Pre-`v1.11.0` `--upgrade` Language Fallback & Ubuntu CI Parity)

#### Fixed & Hardened
- **Legacy `tasks.json` `KeyError` Fix (`workflow_ops.py`):** Replaced direct dictionary key indexing (`t['id']`, `t['status']`, `t['progress']`, `t['title']`) with safe `.get(...)` defaults in `run_task` (`list`, `update`, `done`) so older or hand-edited `tasks.json` entries missing `progress` no longer crash with `KeyError`.
- **Pre-`v1.11.0` `--upgrade` Language Fallback (`install.py`):** Extended `_reapply_saved_setup_on_upgrade()` to safely re-apply `chat_language` via `workflow_ops.py set-language --no-backup` when upgrading legacy `v1.8.0`–`v1.10.0` installs (where `setup_completed` did not exist yet, provided `AGENTS.md` exists and already has `{{CHAT_AND_ARTIFACTS_LANGUAGE}}` filled), while keeping unconfigured repositories strictly skipped.
- **Ubuntu/Linux CI Test Parity & Regression Tests (`test_workflow_ops_and_hooks.py` — `56` Python tests + `5` Node tests):** Guarded Windows-only trailing-dot shell test assertions under `if os.name == "nt":` for clean Ubuntu/macOS/Windows CI parity across Python `3.10`/`3.12`/`3.14`, and added regression tests for legacy `tasks.json` without `progress` and pre-`v1.11.0` `--upgrade` language re-apply.

---

### [v1.15.0] — 2026-12-27 — Bounded Auto-Learn (`v1.1.0`), ADR CLI & Drift Check, `240s` Inspect Default & Comprehensive Security Hardening

#### Added & Changed
- **Bounded Recursive Self-Improvement (`learn` v1.1.0), User Working Profile & Guardrail Near-Miss Telemetry (`workflow_ops.py`, `workflow_hooks.py`, `auto-learn/SKILL.md`, `AGENTS.md`, `MANUAL_EN.md`, `MANUAL_TH.md`):** Added `workflow_ops.py learn` (`record-error`, `record-correction`, `mine`, `list`, `promote [--save-solution]`, `dismiss`, `verify-outcome`, `profile`, `prune`) backed by schema `v1.1.0` `.agents/ck/learning_memory.json` with unified Zero-Secrets filtering; surfaced bounded User Working Profile (`<= 10` preferences) and `auto_features.auto_learn`-gated candidates on `SessionStart`; added fail-safe `PreToolUse` `guardrail_blocks` counter recording allowlisted `policy_code` keys only (zero raw commands).
- **ADR CLI (`workflow_ops.py adr`), `[ADR Reminder]` & ADR Drift Warning (`workflow_ops.py`, `verify_workflow.py`, `plan-and-build/SKILL.md`, `commands-and-tools.md`):** Added `workflow_ops.py adr` to record dated Architecture Decision Records and update `artifacts/project-memory/README.md` automatically, added `[ADR Reminder]` in `log-turn` and ADR/learning counters in `stats`, and added non-blocking ADR Drift `[WARN]` detection in `verify_workflow.py`.
- **Increased `inspect` Default Timeout (`120s` → `240s`) & Lock-File Gitignore (`workflow_ops.py`, `install.py`, `.gitignore`):** Raised default per-gate timeout in `workflow_ops.py inspect` to `240` seconds for reliable Windows/OneDrive full test runs (while keeping `--timeout` override), and added `.agents/ck/*.lock` to `.gitignore` and `install.py` `GITIGNORE_ENTRIES`.

#### Fixed & Hardened
- **`PreToolUse` Shell/Script/Config Bypass Hardening (`workflow_hooks.py`, `workflow_ops.py`):** Moved `backup/` into `BASE_PROTECTED_PREFIXES`, added `protected_prefixes` tamper protection on `.agents/ck/context.json`, enforced `argparse(allow_abbrev=False)` and `--output`/`--report`/`--repo-root` + NTFS ADS (`:stream`) path guards, and closed practical bypasses including Unicode dashes, backticks before path separators, cmd carets, quote-splitting, `/./` & Windows trailing dots/spaces, tracked relative CWD + `cd`/`pushd`/`popd` stack, `..`/`.` traversal, `git` (`switch --orphan`, `--config=alias.*`/`--config-env=alias.*`, `worktree -b`, quoted pathspecs), indirect `Start-Process`/`subprocess`, `sed` combined flags (`-ni`/`-Ei`/`--in-place`), `Path.rename`/`replace`, `os.truncate`, and Python `open()` write-mode permutations without false-positiving `mode='r'`.
- **Data-Integrity, Concurrency, Secret Filtering & `--upgrade` Hardening (`workflow_ops.py`, `install.py`, `verify_workflow.py`):** Added atomic temp+`os.replace` writes with 5x Windows `PermissionError` retry, cross-platform file locking (`msvcrt`/`fcntl`), Windows NTFS junction checks, intra-manifest file/directory collision pre-checks in `run_rollback`, strict backup folder & manifest validation in `run_prune`, post-copy SHA-256 verification in `run_backup`/`install.py`, pre-validation + JSON/Python escaping + `\r\n\x00` rejection in `setup`/`set-language`/`set-placeholders`, unified expanded secret scanning across all CLI inputs and `scan-project` (filtering before truncation), `errors="replace"` resilience in `verify_workflow.py`, improved bug-marker priority & `context-meter` compaction handling, and `install.py --upgrade` reliability (`SRC_DIR` preservation, rollback wrapping for re-apply steps, `setup_completed` guard, YAML frontmatter preservation, `alert-stop-gate` boolean preservation, `UnicodeDecodeError` handling, and junction-safe bottom-up cleanup).
- **Regression Tests (`55` Python tests + `5` Node tests):** Expanded `test_workflow_ops_and_hooks.py` (`55/55` OK), verified `meter_core.test.mjs` (`5/5` OK), `verify_workflow.py` (`Exit 0`), and `check-placeholders` (`30` placeholders).

---

### [v1.14.3] — 2026-12-25 — Complete Resolution of Issues #13 & #12, Sibling Risk Hardening & Updated Context Meter Illustration

#### Added & Changed
- **Updated Context Memory Usage Illustration (`.github/assets/memory-context-usage.jpg`):** Replaced the plugin preview screenshot referenced in both English and Thai sections of `README.md` with the updated Context & Quota UI view.
- **Full Documentation & Profile Parity (`MED-01`, `LOW-01`):** Updated all remaining stale `AGENTS.md` section citations (`§6`/`§7`/`§8`/`§9`/`§10`) across `.agents/rules/`, `.agents/skills/`, `.agents/agents/`, all `4` profile templates (`coding.json`, `visual-video.json`, `docs-data.json`, `all-in-one.json`), `MANUAL_EN.md`, and `MANUAL_TH.md`, plus updated script docstrings and skill counts (`4 Skills` → `6 Skills`).

#### Fixed & Hardened (Resolves Issues #13 & #12 + Sibling Re-check)
- **`PreToolUse` & Windows Case/Junction Hardening (`CRIT-02`, `HIGH-01`, `HIGH-02`, `HIGH-05`, `HIGH-06`):** Stripped PowerShell backtick escapes (`` g`it ``), blocked PowerShell encoded commands (`-e`/`-en`/`-enc`..`-encodedcommand`/`-ec` without false-positiving `pwsh -c "pip install -e ."`), added `chdir` and `Move-Item`/`mv artifacts` protection (avoiding false positives on `grep -ri foo artifacts/` and `mv a b ; ls artifacts/`), enforced `_is_junction_or_symlink()` across `_has_today_backup()` and `run_install_context_plugin()`, made `_resolve_safe_output_path()` case-insensitive on Windows/macOS, fixed `_has_today_backup()` to continue checking earlier backups from today on SHA mismatch, and stopped swallowing `PermissionError` in `run_install_context_plugin()`.
- **Installer, Verifier & Operations Reliability (`HIGH-03`, `HIGH-04`, `MED-02`..`MED-09`, `LOW-02`..`LOW-05`):** Added missing `Sequence` import and `Optional[str]` fallback in `install.py`, tracked `.gitignore` in upgrade rollback, added per-placeholder fallback with UTF-8 subprocess encoding in `_reapply_saved_placeholders_on_upgrade()`, added `6` documented Harness tools to `VALID_TOOLS`, hardened `verify_workflow.py` (`hooks.json` active same-group matchers, fenced code blocks, link containment, YAML `#` comment stripping), made `_META_LANG_DOC_RE` symmetric across `set-language`/`set-placeholders`/`scan_placeholders()`/`install.py`, fixed `run_scan_project` to persist only `validated_placeholders` and use BFS traversal, fixed `SessionStart` `setup_completed: false` detection, bytes-based UTF-8 chunk splitting in `_extract_latest_planner_usage()`, word-boundary bug markers (`"unfixed"` no longer matches `"fixed"`), timestamp sorting in `_find_latest_backup()`, Markdown link label escaping, missing `context.json` creation in `run_set_language()`, `sys.path` guard in `run_context_usage()`, and Windows drive-casing + single-line tail handling in `meter_core.mjs`.
- **Regression Tests (`47` Python tests + `5` Node tests):** Expanded `test_workflow_ops_and_hooks.py` (`47/47` OK) and verified `meter_core.test.mjs` (`5/5` OK) with `verify_workflow.py` (`Exit 0`).

---

### [v1.14.2] — 2026-12-25 — Parallel Guardrails, 10KB `AGENTS.md` Budget & Comprehensive Security Hardening

#### Added & Changed
- **Parallel Guardrails (`rules.md` §4 & `lead.md`):** Added `3` hard red lines while letting the AI choose Parallel Tool Calls vs. Sub-agents per Triage: `(1)` max `3` parallel `invoke_subagent` calls per turn (`Concurrency Cap`), `(2)` no simultaneous edits to the same file/tightly coupled modules (`No Write Collisions`), and `(3)` force sequential execution on dependencies or stateful mutations (`Sequential Override`), preserving Role Separation.
- **Expanded `AGENTS.md` Lean Budget (`8,000` -> `10,000` bytes):** Updated `AGENTS_MD_BYTE_BUDGET = 10000` in `verify_workflow.py` and synced across `AGENTS.md`, `.agents/rules/`, `.agents/skills/`, `MANUAL_EN.md`, and `MANUAL_TH.md` (target `4.5–9.5 KB`).

#### Fixed & Hardened
- **Python Placeholder Injection & Top-Level `await` Syntax Gate (`workflow_ops.py`):** Escaped placeholder values written into `.py` files (`_escape_placeholder_for_file`) and validated compiled Python syntax before writing (`_validate_python_syntax_if_py`, enabling `ast.PyCF_ALLOW_TOP_LEVEL_AWAIT` for `.agents/workflows/*.py`), plus filtered symlinks/junctions in `_placeholder_target_files()`.
- **`PreToolUse` Bypass, Case-Insensitive Path & Fail-Closed Hardening (`workflow_hooks.py`):** Closed `run_command` bypasses (`git.exe`, `& "git"`, compact `-C`/`-c`/`-p`/`-P`/`--attr-source`, `-bevil`/`-cevil`, `git reset HEAD --hard`, `git checkout .`, quoted git subcommands, `cmd /c`/`$(...)` `git branch` wrappers, `Push-Location`/piped `artifacts/` deletes, and shell `hooks.json` mutations); added `.casefold()` on Windows/macOS, Windows NTFS junction detection on backup roots, fail-closed `sha256` & `FORBIDDEN_COMMAND_PATTERNS` `re.error` handling, and top-level `PreToolUse` exception catch.
- **NTFS Junction & Prune/Force-Install Safety (`workflow_ops.py`, `install.py`, `verify_workflow.py`):** Hardened `_parse_backup_utc` (`lstat` for broken symlinks), `_remove_entry_safe`, and `run_prune` (timestamp/`manifest.json` entries only); added Python 3.10–3.11 Windows reparse-point junction checks, preflight + automatic rollback for `install.py --force`, unverified custom `--url` script-execution guard (`--allow-unverified-scripts`), and null-byte/invalid-link safety in `verify_workflow.py`.
- **Regression Tests (`test_workflow_ops_and_hooks.py` — `46` tests):** Added security regression coverage for `.py` escaping, `project_fanout.py` top-level `await`, safe pruning, `PreToolUse` bypasses, casefold protection, fail-closed regex/null-byte/no-SHA checks, and custom-URL `--upgrade` blocking.

---

### [v1.14.1] — 2026-12-25 — Updated EN/TH Hub-and-Spoke Flowcharts, Session `scratch/` Allowlist & Missing `ask_question` Guard

#### Added & Changed
- **Updated EN & New TH Hub-and-Spoke Flowcharts (`.github/assets/workflow-flowchart-en.jpg`, `.github/assets/workflow-flowchart-th.jpg`, `README.md`):** Rebuilt the English flowchart (`2688×1512`) around `@lead` as the central orchestrator and exclusive dispatcher (adding dynamic routing, `Tier 0` edit/check path, `gemini-first` default Swarm pool, Auto presets, `4-Level Context Meter`, and `QA Verdict & Retry Gate`), added a matching Thai flowchart (`workflow-flowchart-th.jpg`), and pointed the Thai section of `README.md` to it.
- **Session `scratch/` Allowlist in `PreToolUse` (`workflow_hooks.py`):** Added fail-closed `_is_session_scratch_path()` so `edit_file`/`write_file` are permitted strictly under `<artifactDirectoryPath>/scratch/` when `artifactDirectoryPath` is provided in the hook payload (still denying all other out-of-repo writes and path traversals).
- **Missing `ask_question` Detector & Pre-Send Self-Check (`workflow_hooks.py`, `agents-and-handoff.md`):** Added debounced `_detect_missing_ask_question()` in `post-invocation` to alert immediately when a response invites the user to click an option/menu without invoking `ask_question`, paired with a 1-line Pre-Send Self-Check rule.
- **Regression Tests (`test_workflow_ops_and_hooks.py` — `45` tests):** Added unit tests covering session `scratch/` containment checks and debounced missing `ask_question` detection.

---

### [v1.14.0] — 2026-12-25 — Post-Upgrade Interactive Placeholder Guidance Menu, Auto Re-Apply & JSON-Escape Hardening

#### Added
- **Post-Upgrade Interactive Placeholder Guidance Menu (`workflow_hooks.py`, `agents-and-handoff.md`, `lead.md`, all `4` profiles, `README.md`, `QUICK_GUIDE_*.md`, `MANUAL_*.md`):** After `install.py --upgrade` finishes, if any active `{{PLACEHOLDER}}` tokens remain unfilled, `install.py` sets `post_upgrade_placeholders_pending` + `post_upgrade_version` in `.agents/ck/context.json` so `SessionStart` (`[Post-Upgrade Placeholder Guide]`) immediately prompts `@lead` to open a clickable `ask_question` guidance menu (`scan-project --apply`, guided step-by-step entry via `set-placeholders`, view `check-placeholders --guide`, or skip/dismiss via `--dismiss-upgrade-notice`) without colliding with the First-Time Setup Wizard.
- **Placeholder Guide & Safe Batch Setter CLI (`workflow_ops.py` & `workflow-ops/SKILL.md`):** Added `PLACEHOLDER_GUIDE` metadata (`30` placeholders with categories, plain-language descriptions, and examples), `check-placeholders --guide [--active-only] [--json]`, and `set-placeholders --set KEY=VALUE [...] [--dismiss-upgrade-notice]` (with Pre-Action Backup, secret/drive-letter/brace validation, JSON-safe escaping, and automatic persistence of filled values under brace-free keys in `placeholder_values` across `PERSISTENT_CONTEXT_KEYS`).
- **Automatic Saved-Placeholder Re-Apply Across Upgrades (`install.py`):** During `--upgrade`, previously saved `placeholder_values` in `.agents/ck/context.json` are automatically validated and re-applied into upgraded `.agents/` templates before flagging any remaining blanks.
- **Regression Test Coverage (`test_workflow_ops_and_hooks.py` — `43` tests):** Added end-to-end tests covering post-upgrade placeholder re-apply, `SessionStart` menu injection, `log-turn` persistence, `--dismiss-upgrade-notice`, validation/secret/drive-letter blocking, JSON escaping with quotes/backslashes, and non-collision with the First-Time Setup Wizard.

#### Fixed & Hardened
- **JSON-Safe Escaping & Context Backup in `scan-project --apply` (`workflow_ops.py`):** Applied JSON string escaping when substituting placeholders into `.json` files (preventing corruption when project names contain quotes or backslashes) and ensured `.agents/ck/context.json` is included in Pre-Action Backup whenever persistable `placeholder_values` are recorded.
- **Windows NTFS Junction Parity in `SessionStart` (`workflow_hooks.py`):** Added `_is_link_or_junction()` to `_find_remaining_active_placeholders()` so symlinks and Windows NTFS junctions are skipped consistently with `install.py`.

---

### [v1.13.4] — 2026-12-25 — Safe Non-Destructive `--upgrade` Installer Mode, Security Hardening & Upgrade Documentation

#### Added
- **Safe Non-Destructive `--upgrade` Mode (`install.py`):** Added a dedicated `--upgrade` flag (mutually exclusive with `--force`) that updates core scripts, rules, hooks, templates, `version.json`, `QUICK_GUIDE_*.md`, and `MANUAL_*.md` while preserving `.agents/ck/`, `artifacts/`, customized `AGENTS.md` (syncing or inserting the `vX.Y.Z` workflow badge for legacy `v1.0.0–v1.8.x` installs and stripping UTF-8 BOM), customized `.agents/skills/project-tasks/SKILL.md`, custom user rules/agents/skills, `alert-stop-gate`, and custom `FORBIDDEN_COMMAND_PATTERNS` / `CUSTOM_PROTECTED_PREFIXES` in `workflow_hooks.py` (via safe static `ast.parse()` + warning for non-literal dynamic policies). Automatically re-applies saved language, workflow profile, and validated `protected_prefixes` from `.agents/ck/context.json` (`--no-backup` to avoid duplicate backups).
- **Upgrade Documentation & Navigation Links (`README.md`, `QUICK_GUIDE_EN.md`, `QUICK_GUIDE_TH.md`, `MANUAL_EN.md`, `MANUAL_TH.md`):** Added dedicated **Upgrade / วิธีอัปเกรด** links directly under the **Installation** header and inside the 1-Minute Auto-Install sections, with copy-paste Antigravity chat prompts and 1-line terminal commands (`python - --upgrade` / `python3 - --upgrade`).
- **End-to-End & Security Regression Tests (`test_workflow_ops_and_hooks.py` — `41` tests):** Added comprehensive unit tests covering `--upgrade` preservation, `workflow_ops.py rollback` SHA-256 compatibility, `workflow_hooks.py` AST policy preservation, legacy BOM `AGENTS.md` upgrades, invalid `protected_prefixes` resilience, corrupt ZIP / directory conflict / root-directory guards, symlink & junction preflight, and automatic rollback on mid-upgrade failures.

#### Security & Hardening
- **Pre-Flight Symlink / Windows NTFS Junction & Type-Conflict Protection (`install.py`):** Validates the archive before mutating disk, refuses filesystem root targets (`/` or `C:\`), detects both symlinks and Windows NTFS directory junctions (`_is_link_or_junction()`) across `backup/`, `.gitignore`, `artifacts/`, and `.agents/`, rejects nested file-vs-directory conflicts before backup, saves a `workflow_ops.py rollback`-compatible SHA-256 snapshot under `backup/<timestamp>_workflow_upgrade/`, and automatically restores the snapshot if any error occurs during file updates, `.gitignore` edits, or hook adjustments.

---

### [v1.13.3] — 2026-12-25 — Beginner-Friendly 3-Minute Quick Guides & Plugin Display Name Fix (`Context Memory Usage`)

#### Added
- **3-Minute Quick Guides for General Audiences ([QUICK_GUIDE_EN.md](./manual/QUICK_GUIDE_EN.md) & [QUICK_GUIDE_TH.md](./manual/QUICK_GUIDE_TH.md)):** Condensed the `491`-line full technical manuals (`MANUAL_EN.md` / `MANUAL_TH.md`) into `112`-line, jargon-free beginner guides covering 3-step onboarding, the 4-step safe workflow loop, the 7 daily shortcuts, the 5 AI helper roles, the 4-color chat memory traffic light, and plain-language FAQs. Linked from `README.md`, `MANUAL_EN.md`, and `MANUAL_TH.md`.
- **Installer & Existing-Project Detection Sync (`install.py`, `workflow_ops.py`, `workflow_hooks.py`, `test_workflow_ops_and_hooks.py`):** Added `QUICK_GUIDE_EN.md` and `QUICK_GUIDE_TH.md` to `WORKFLOW_ITEMS` / `PROTECTED_EXISTING`, `WORKFLOW_OWNED_TOP_FILES`, `EXISTING_PROJECT_IGNORED_FILES`, and installer/setup unit tests so installed target projects include the Quick Guides without triggering false-positive existing-project detection.

#### Fixed
- **Corrected Plugin Name (`Context Memory Usage`):** Renamed all active plugin UI labels, manifests, hooks, CLI help/output, rules, skills, and documentation references from `"Memory Context Usage"` / `"Memory Context"` to **`"Context Memory Usage"`** / **`"Context Memory"`** (preserving the `context-meter` plugin ID and `sidecar://context-meter/context_bar/` URL for zero breaking changes).

---

### [v1.13.2] — 2026-12-24 — Target-Project Compatibility for `workflow_unittest` in `workflow_ops.py inspect --mode quick`

#### Fixed
- **Installer-Dependent Unit Tests Failing in Installed Target Projects (`test_workflow_ops_and_hooks.py`):** Projects installed via `install.py` intentionally omit `install.py` from the target root, causing `workflow_ops.py inspect --mode quick` to fail with `ModuleNotFoundError: No module named 'install'` on `3` test points. Added `_has_workflow_installer()` (verifying both file presence and workflow-installer signatures without importing unrelated user `install.py` files), guarded `TestAutoInstaller` with `@unittest.skipUnless(_has_workflow_installer(), ...)`, and split `_HttpsOnlyRedirectHandler` out of `test_v192_security_hardening_regressions` into `test_v192_installer_https_only_redirect_regression` so all other security regression checks continue running in target projects.
- **Scoped Workflow Copy in Profile Setup Test (`test_workflow_ops_and_hooks.py`):** Updated `test_setup_deploys_all_four_profiles_and_passes_verify_workflow` to copy only the `5` workflow items (`AGENTS.md`, `MANUAL_EN.md`, `MANUAL_TH.md`, `.agents`, `artifacts`) instead of copying the entire target repository tree (`node_modules/`, `.venv/`, etc.) during `inspect --mode quick`.
- **End-to-End Target-Install Regression Test (`test_workflow_ops_and_hooks.py` — `39` tests):** Added `test_installed_target_project_inspect_quick_passes_without_install_py` to install real `WORKFLOW_ITEMS` into a temporary target project without `install.py` and verify `workflow_ops.py inspect --mode quick --json` exits `0` (`PASS`, `OK (skipped=4)`), while the template repository runs all `39/39` tests with `0` skipped.

---

### [v1.13.1] — 2026-12-24 — Starter-Kit Doc Signature Filter for Existing-Project Detection (`workflow_hooks.py` & `workflow_ops.py`)

#### Fixed
- **Starter-Kit Self-Detection False Positive (`workflow_hooks.py`, `workflow_ops.py`, `test_workflow_ops_and_hooks.py`):** Added a bounded `1,024`-byte header signature check (`_is_starter_kit_doc()`) so the starter repository's own `README.md`, `CHANGELOG.md`, and `CONTRIBUTING.md` are no longer falsely flagged as existing project files by `SessionStart` (`[Existing Project Detected]`) or `workflow_ops.py scan-project`, while still accurately detecting real user repositories whose root contains their own `README.md`. Added regression test coverage (`37` unit tests total).

---

### [v1.13.0] — 2026-12-24 — Gated Tier 2 Swarm Pool, Conditional Swarm Trigger Criteria & Existing-Project Auto-Scanner (`scan-project`)

#### Added
- **Conditional Swarm Trigger Criteria (`workflow_ops.py`, `workflow_hooks.py`, `agents-and-handoff.md`, `rules.md`, `plan-and-build`, `workflow-ops`, `@lead`, all `4` profiles, `AGENTS.md`, `install.py`):** Added `SWARM_TRIGGER_PRESETS` (`standard`: `>= 11` files or `>= 2` streams, `conservative`: `>= 20` or `>= 3`, `aggressive`: `>= 6` or `>= 2`), granular overrides (`--swarm-trigger`, `--swarm-min-files`, `--swarm-min-streams`, `--swarm-min-quota`), and deterministic `should_trigger_swarm()` persisted under `swarm_criteria` in `.agents/ck/context.json` and honored across all `4` domain profiles.
- **Existing-Project Auto-Scanner (`workflow_ops.py scan-project [--apply] [--json]` & `SessionStart` Auto-Detection):** Added a zero-dependency Python 3.10+ scanner that inspects existing repositories (stack, `src` dir, test/lint commands, existing docs/manifests), previews updates safely by default, and applies placeholder values via `--apply` (with Pre-Action Backup). `SessionStart` now detects pre-existing project files and emits `[Existing Project Detected]` guidance during setup.
- **Unit Test Coverage (`test_workflow_ops_and_hooks.py` — `36` tests):** Added coverage for gated `swarm_pool`/`swarm_criteria` persistence, `should_trigger_swarm()` presets/overrides, and `scan-project` preview/apply & `SessionStart` detection.

#### Changed
- **Gated Tier 2 Swarm Pool & Criteria Under `auto_swarm=true`:** `workflow_ops.py setup`, `workflow_hooks.py` `SessionStart`, `@lead`, and the Day-1 Setup Wizard now only prompt for, persist, and surface `swarm_pool` and `swarm_criteria` when `auto_features.auto_swarm=true` (keeping minimal/balanced setups clean without unnecessary Swarm prompts). Updated `MANUAL_EN.md`, `MANUAL_TH.md`, and `README.md` accordingly.

---

### [v1.12.0] — 2026-12-24 — Configurable Tier 2 Auto-Swarm Model Pool (`3` Modes: `gemini-first` / `claude-first` / `gemini-only`)

#### Added
- **Configurable Tier 2 Auto-Swarm Model Pool (`workflow_ops.py`, `workflow_hooks.py`, `agents-and-handoff.md`, `rules.md`, `plan-and-build`, `workflow-ops`, `@lead`, all `4` profiles, `install.py`, `AGENTS.md`):** Added `--swarm-pool <gemini-first|claude-first|gemini-only>` to `workflow_ops.py setup` and the Day-1 Initial Setup Wizard (persisted as `swarm_pool` in `.agents/ck/context.json` across `log-turn`/`handoff`/`setup` re-runs and surfaced deterministically on `SessionStart`):
  - **`gemini-first` *(Default)*:** Swarm prioritizes **Gemini Models** (`Gemini Neon` + `Gemini Helium`) to `0%` first, then falls back to **Claude Models**.
  - **`claude-first`:** Swarm prioritizes **Claude Models** to `0%` first, then falls back to **Gemini Models**.
  - **`gemini-only`:** **Do not use Claude models** — strictly **Gemini Models only** (never spawn `claude-*` workers).
- **Updated Manuals, README & Unit Tests (`MANUAL_EN.md`, `MANUAL_TH.md`, `README.md`, `test_workflow_ops_and_hooks.py`):** Updated Tier 2 Swarm Model Matrix tables, setup CLI guides, and unit tests covering all `3` pool modes, persistence, `SessionStart` `Do NOT use Claude models` enforcement note, and invalid pool rejection.

---

### [v1.11.0] — 2026-12-24 — Configurable Auto Systems in Initial Setup Wizard, Tailored User-Type Recommendations & Node.js 24 GitHub Actions

#### Added
- **Configurable "Auto" Systems in Initial Setup Wizard (`workflow_ops.py`, `workflow_hooks.py`, `agents-and-handoff.md`, `plan-and-build`, `auto-boost`, `auto-learn`, `verify-and-debug`, `workflow-ops`, `@lead`, all `4` profiles, `install.py`):** Expanded the clickable Day-1 Setup Wizard to `4` questions so users can enable or disable `5` optional automation systems (`auto_swarm`, `auto_boost`, `auto_learn`, `auto_fix`, `auto_sibling_recheck`) to prevent over-engineering on typical projects. Added `--auto-preset <minimal|balanced|full>` plus granular `--auto-* on|off` overrides persisted in `.agents/ck/context.json` (`PERSISTENT_CONTEXT_KEYS`), surfaced deterministically on `SessionStart`, and honored in `workflow_ops.py diff` (`auto_sibling_recheck=false` suppresses `[SiblingRecheck]`), while keeping core safety guardrails always active and manual slash commands usable anytime.
- **Tailored User-Type Recommendations (`MANUAL_EN.md`, `MANUAL_TH.md`, `README.md`, `agents-and-handoff.md`):** Added clear preset guidance across `4` user profiles: **`minimal`** (beginners/small scripts/tight quota), **`balanced`** *(Recommended default for solo/everyday projects: `auto_boost` + `auto_fix` only)*, **`full`** (large `>= 11`-file/team codebases), and **`custom`** (strict/regulated repos keeping `auto_fix`/`auto_swarm` off).
- **Unit Test Coverage (`test_workflow_ops_and_hooks.py` — `35` tests):** Added `test_setup_auto_feature_presets_overrides_persistence_and_session_start` and `run_diff()` suppression checks for `auto_sibling_recheck=False`.

#### Changed
- **GitHub Actions Node.js 24 Upgrade (`.github/workflows/ci.yml`, `.github/workflows/release.yml`, `7e3ba43`):** Upgraded `actions/checkout` and `actions/setup-python` to `@v6` to eliminate Node.js 20 deprecation warnings on GitHub-hosted runners.

---

### [v1.10.0] — 2026-12-24 — Optional Similar Root-Cause / Sibling Re-check, Version Numbering Policy, Profile Parity & README Visuals

#### Added
- **Optional Similar Root-Cause / Sibling Re-check (`plan-and-build`, `verify-and-debug`, `@lead`, `@verifier`, all `4` profiles, `MANUAL_EN/TH`, `README.md`):** Before closing complex work or `>= 11` non-artifact modified files (excluding `artifacts/`/`.agents/ck/`), `@lead` offers a clickable `ask_question` opt-in for a Read-Only sibling pattern scan outside the diff (reporting `Sibling Risks` back to `@lead`; out-of-scope fixes require a fresh `/approve`).
- **Deterministic `[SiblingRecheck]` Hint in `workflow_ops.py diff` (+ Unit Tests):** Added `should_suggest_sibling_recheck()` and a `stderr` hint `[SiblingRecheck]` when `>= 11` non-artifact files actually changed (keeping unified `.diff` output pure and continuing to emit the hint even when `save_diff=false` skips writing the `.diff` file).
- **Version Numbering Policy (`.agents/rules/commands-and-tools.md` §4 & `plan-and-build/SKILL.md` §5):** Standardized release increments (`Z` Patch for minor non-functional tweaks, `Y` Minor for new features or critical bug fixes, `X` Major for breaking changes) with Zero-Drift release sync across all version-bearing files.
- **README Visuals (`.github/assets/` & `README.md`, `36fa709`):** Added the end-to-end workflow flowchart (`workflow-flowchart-en.jpg`) and live Memory Context Usage & Quota pie-chart screenshot (`memory-context-usage.jpg`).

#### Fixed
- **4-Profile Template Parity (`.agents/templates/profiles/{coding,all-in-one,docs-data,visual-video}.json`):** Synced `coding.json` 7/7 with live `.agents/` files and aligned `Never Inherit a Pass Across Changes`, `Behavior > Performance > Size` (`all-in-one`), and `Anti-Reward Hacking` across the non-coding profile templates.

---

### [v1.9.2] — 2026-12-23 — Security & Reliability Hardening (`#1`–`#8`)

#### Fixed
- **Plugin Installer Wipe & Symlink Guard (`workflow_ops.py`):** Fixed `run_install_context_plugin()` to check `is_symlink()` *before* `.resolve()`, block root/home/repo destinations and non-directory files, and refuse deleting non-empty directories unless they contain an existing `context-meter` `plugin.json`.
- **Backup, Diff, Setup & Log-Turn Hardening (`workflow_ops.py`):** Contained `run_diff()` backup directories under `backup/` and validated every manifest `rel_path` inside `repo_root` (blocking arbitrary file reads via crafted manifests); rejected directory/symlink arguments in `run_backup()`; rejected symlinks in `run_setup()`; validated `conversation_id` and aligned `run_log_turn()` dates to UTC.
- **Installer Symlink, HTTPS Redirect & Windows `py -3` Hardening (`install.py`):** Blocked symlinked subdirectories during `artifacts/` merge and symlinked `.gitignore` writes; enforced HTTPS-only redirects via `_HttpsOnlyRedirectHandler`; added Windows `py -3` hook adjustment when `python` is unavailable.
- **PreToolUse Command-Chain & Bounded Transcript Reading (`workflow_hooks.py`, `meter_core.mjs`):** Added single-`&` (`cmd.exe`) command splitting and `Set-Location -Path`/quoted-space `artifacts/` matching in `PreToolUse`; replaced full-file `readFileSync()` / unbounded fallback reads with bounded tail-chunk scanning (`256 KB` → max `4 MB`), and expanded macOS/Linux `agy` binary discovery.
- **Verifier & CI Coverage (`verify_workflow.py`, `ci.yml`, `release.yml`):** Whitelisted `sidecar://` Markdown links, added BOM/hardcoded-path scanning for bundled plugin source files, added `node --test` to CI and Release workflows, and validated strict `vX.Y.Z` SemVer tag syntax in `release.yml`.

---

### [v1.9.1] — 2026-12-23 — Windows `cp1252` Console Encoding Fix for `context-usage`

#### Fixed
- **Encoding-Safe Console Printing (`workflow_ops.py`):** Added `_safe_print()` in `run_context_usage()` so direct Python/unittest calls under legacy Windows `cp1252` stdout (including `windows-latest` GitHub Actions CI) fall back safely without raising `UnicodeEncodeError` while preserving full UTF-8 emoji/bar rendering on UTF-8 terminals.

---

### [v1.9.0] — 2026-12-23 — 4-Level Memory Context Usage Meter, Live Context & Quota Pie-Chart Sidecar Plugin & Canonical Workflow Version Metadata

#### Added
- **4-Level Memory Context Usage Hook & CLI (`workflow_hooks.py`, `hooks.json`, `workflow_ops.py`):** Added `PreInvocation`/`PostInvocation` (`context-usage-meter`) reading live `input_tokens + cache_read_tokens` from `transcript.jsonl`, classifying usage into a 4-level scale (`🟢 Green <45% & <450K`, `🟡 Yellow ≥450K or ≥45%` warning approaching orange, `🟠 Orange ≥60%`, `🔴 Red ≥80%`), rendering a zero-token inline Markdown bar via `metadata.user_markdown`, debouncing threshold alerts per conversation in session `scratch/.context_meter_state.json`, enforcing Windows `cp1252`-safe ASCII JSON stdout, and adding `workflow_ops.py context-usage [--conversation-id "<id>"] [--json]`.
- **Bundled Context & Quota Pie-Chart Sidecar Plugin (`.agents/templates/plugins/context-meter/` & `workflow_ops.py install-context-plugin`):** Packaged an Antigravity `aux_pane` Sidecar Web UI featuring a 100vh zero-scrollbar Pie/Donut dashboard: Memory Context ring (with 45%/60%/80% threshold markers, top-right status badge, and live Input/Cache/Output/Model telemetry) plus 2×2 Quota Usage rings (Gemini Weekly/5h and Claude & GPT Weekly/5h with reset countdowns via documented `agy usage --json`, `Cache-Control: no-store`, and Node unit tests). Install globally in one command with `python .agents/scripts/workflow_ops.py install-context-plugin`.
- **Canonical Workflow Metadata & Zero-Drift Version Audit (`.agents/version.json`, `AGENTS.md`, `verify_workflow.py`, `workflow_ops.py`, `release.yml`):** Added `.agents/version.json` (`workflow_name`, `workflow_version`, `updated_at`, `source_repo`), a top-of-file workflow identity badge in `AGENTS.md`, `workflow_ops.py version [--json]`, version metadata inside `inspect` reports, and automated Zero-Drift validation across `.agents/version.json` ↔ `AGENTS.md` ↔ `install.py` (`REPO_VERSION`) ↔ Git release tags.

---

### [v1.8.0] — 2026-12-23 — Lean `AGENTS.md` (-57%), Persistent Task Following, 9-Risk AI Safety & Security Hardening (Fixes Issues #1–#11)

#### Added
- **Persistent Task Following (`workflow_ops.py task` & `SessionStart`):** Added `workflow_ops.py task <add|update|list|done>` writing structured progress, blockers, and next steps to `.agents/ck/tasks.json`, and updated `workflow_hooks.py` (`SessionStart`) to surface active `in_progress`/`blocked` tasks automatically alongside `update_steps`/`update_focus` (zero redundancy with Antigravity Harness).
- **9-Risk AI Safety Guardrails (`.agents/rules/ai-safety-guardrails.md`):** Added an on-demand safety matrix covering Hallucinations, Harmful Bias, Data Leakage, Prompt Injection (external content treated strictly as data, never instructions), Data Poisoning, Model Drift, Over-Reliance, Excessive Agency, and Resource Overuse, clearly distinguishing Hook/Code-Enforced vs. Prompt-Enforced controls.
- **Automated Release Verification & SHA-256 Checksums (`.github/workflows/release.yml`):** Added a tag-triggered (`v*`) release workflow that verifies `install.py`'s `REPO_VERSION` matches the release tag, runs `verify_workflow.py` + unit tests, and publishes a deterministic ZIP archive alongside `SHA256SUMS.txt`.

#### Changed
- **Lean `AGENTS.md` (`14,063 B` -> `<= 6,500 B`, ~55%–60% Reduction):** Lowered `AGENTS_MD_BYTE_BUDGET` in `verify_workflow.py` from `24,000` to `8,000` bytes; moved the full `5`-Agent catalog, `6`-Skill catalog, Directory Map, Triage details, and Domain Default Stacks into `.agents/rules/rules.md` (loaded on-demand) while preserving all `{{...}}` placeholders and `4`-profile setup compatibility.
- **Upgraded `auto-learn` (`.agents/skills/auto-learn/SKILL.md`):** Expanded `auto-learn` to support `3` explicit modes (`Test/Linter`, `Rule Draft`, and `New Skill Scaffold` with Agent YAML registration to prevent `orphan_skills`), checking existing files and Harness capabilities first and requiring clickable `/approve` before editing.

#### Fixed (Security & Reliability Hardening — Issues #1–#11)
- **Installer Safety & Release Pinning (`install.py` — `#1`, `#8`):** Preserved existing user files inside `artifacts/` via non-destructive merge (even with `--force`), expanded pre-install conflict checks across all overwritten `WORKFLOW_ITEMS`, handled symlinks safely before removal, pinned `REPO_ZIP_URL` to immutable tag `refs/tags/v1.8.0.zip` (`REPO_VERSION = "v1.8.0"`), enforced `https://`-only URLs, bounded download/extraction size & file counts (rejecting zip symlinks), added `--sha256` checksum verification, and replaced brittle `hooks.json` string patching with JSON parsing + Python `>= 3.10` version checks.
- **Backup Isolation, Rollback Integrity & Output Containment (`workflow_ops.py` — `#3`, `#4`, `#6`, `#10`):** Stored backup payloads under `backup_dir/files/<rel_path>` to prevent `manifest.json` and path-flattening collisions; enforced mandatory 64-hex SHA-256, `backup_file` containment, and symlink-safe rollback; constrained `diff --output` and `inspect --report` inside `repo_root` (never overwriting protected paths); validated `--conversation-id`; and fixed `setup --lang` re-runs & `AGENTS.md` meta-text preservation plus `--src-dir` protected-prefix persistence.
- **Hook Guardrails & Anti-Prompt-Injection (`workflow_hooks.py` — `#5`, `#7`, `#2`):** Normalized Git global flags and command chains (`-C`, `--force`, `--force-create`, `--orphan`, `restore`, `cd artifacts && rm`, `find -delete`), made `pre-tool` fail-closed on malformed/missing inputs or out-of-root paths, added `.agents/templates/` and `context.json` `protected_prefixes`, required fresh SHA-256/`absent` verification in `_has_today_backup`, sanitized untrusted `SessionStart` fields (`context.json`, `bug-reports/README.md`, `tasks.json`) with untrusted-data framing + contained `active_handoff`, and clarified `PreToolUse` / Turbo Mode security boundaries in `README.md`, `MANUAL_EN.md`, `MANUAL_TH.md`, and `AGENTS.md`.
- **Verifier & Workflow Template Bounds (`verify_workflow.py`, `project_fanout.py` — `#6`, `#9`, `#11`):** Whitelisted `conversation://` links, flagged committed `file://` links and POSIX absolute paths, audited `install.py` and `.agents/ck/*.json` for BOM/JSON validity, added explicit `.agents/hooks.json` presence/enabled checks, and enforced `max_items`/`model_tier`/`target_glob` bounds and non-dict `parallel()` result handling in `project_fanout.py`.

#### Affected Releases & Resolution Matrix (`#1`–`#11`)
| Issue | Origin Release(s) | Affected Releases | Fixed In |
| :---: | :--- | :--- | :---: |
| `#1`, `#8` | `v1.3.0` (`e207de9`) | `v1.3.0` – `v1.7.0` | **`v1.8.0`** |
| `#2` | `v1.0.0` (`8ecfe08`), `v1.4.0` (`f5727c9`) | `v1.0.0` – `v1.7.0` | **`v1.8.0`** |
| `#3`, `#11` | `v1.0.0` (`8ecfe08`) | `v1.0.0` – `v1.7.0` | **`v1.8.0`** |
| `#4` | `v1.2.0` (`4a80ed8`) | `v1.2.0` – `v1.7.0` | **`v1.8.0`** |
| `#5` | `v1.0.0` (`F-06/08/09`), `v1.2.0` (`F-05`) | `v1.0.0` – `v1.7.0` | **`v1.8.0`** |
| `#6` | `v1.5.0` (`4aad674`) | `v1.5.0` – `v1.7.0` | **`v1.8.0`** |
| `#7` | `v1.0.0` (`8ecfe08`/`c649b95`), `v1.1.0` (`c604dce`) | `v1.0.0` – `v1.7.0` | **`v1.8.0`** |
| `#9` | `v1.0.0` (`8ecfe08`), `v1.3.0` (`e207de9`) | `v1.0.0` – `v1.7.0` | **`v1.8.0`** |
| `#10` | `v1.0.0` (`run_diff`), `v1.2.0` (`run_inspect`), `v1.6.0` (`run_setup`) | `v1.0.0` – `v1.7.0` | **`v1.8.0`** |

---

### [v1.7.0] — 2026-12-20 — Code Simplification & Fresh Verification Guardrails + Always-Include `ask_question` Rule

#### Changed
- **Code Simplification & Hidden-Coupling Guardrails (`plan-and-build/SKILL.md`):** Enhanced `/simplify` Quality and Verification rules to prohibit disguising logic in fake config/JSON/DSL to appear smaller, require checking hidden coupling (`import` side-effects, runtime registration, string-referenced config/data) before deleting dead code, enforce **`Behavior > Performance > Size`** priority (allow localized growth during bug fixes without dropping features, stop size-only optimization immediately once behavior checks pass), and require re-running targeted checks after any simplification.
- **Fresh Verification & Timeout-as-Fail (`verify-and-debug/SKILL.md`):** Added **`Never Inherit a Pass Across Changes`** in `/test` (re-run all checks in scope after any edit or simplification; treat command timeouts or truncated outputs as `FAIL`, never `PARTIAL`/`SKIP`) and added fresh post-edit verification evidence checks in `/audit`.
- **Always-Include `ask_question` Rule (`agents-and-handoff.md`, `@lead` across all `4` profiles, `MANUAL_EN.md` & `MANUAL_TH.md`):** Refined the rule phrasing from a negative prohibition to a positive always-on trigger: *"Whenever an option is suggested, an `ask_question` tool call must always be included in the same turn."*
- **Explain-First, Wait-for-Approval & Pop-Up Collapse Hint (`agents-and-handoff.md`, `@lead` across all `4` profiles, `MANUAL_EN.md` & `MANUAL_TH.md`):** Updated the approval rule to require explaining first and waiting for approval before acting (never act first and ask later), permit/require calling `ask_question` immediately after the explanation, and suggest collapsing the pop-up window when the text might be difficult to read.

---

### [v1.6.0] — 2026-12-19 — Initial Setup Wizard (4 Task Profiles + Optional `.diff`), `@planner`, `auto-boost` & `auto-learn`, `Gemini Helium` Model Matrix & Slim `AGENTS.md`

#### Added
- **Interactive Initial Setup Wizard (`workflow_ops.py setup` & `SessionStart`):** Replaced the single language prompt with a 1-shot 3-question clickable `ask_question` wizard on first launch:
  1. Preferred chat & `artifacts/` language (`English`, `Thai`, `Japanese`, `Chinese`, or Other)
  2. **Task-nature workflow profile** (`1. Coding` | `2. Visual & Video` | `3. Docs & Data Analysis` | `4. All-in-one`) stored under `.agents/templates/profiles/{coding,visual-video,docs-data,all-in-one}.json` — automatically deploys the matching `5` agents, least-privilege tool policies, and domain-tailored skills (`visual-video` turns off shell execution for `@builder`/`@verifier` and supports `image-generator`; `docs-data` mandates Python computation and independent sandboxed fact-checking; `all-in-one` auto-detects the active domain per request)
  3. **Optional `.diff` saving (`save_diff: true|false`):** Persisted in `.agents/ck/context.json` across turns (`save_checkpoint()` now preserves `chat_language`, `workflow_profile`, `save_diff`, and `setup_completed`) and enforced deterministically in `workflow_ops.py diff` (skips writing `.diff` when `save_diff=false`, with `--force` to override)
- **`@planner` Agent (`.agents/agents/planner.md` — 4 -> 5 Agents):** Dedicated strategy, workflow design, Input/Output checklist, and blueprint (`U-IDs`) agent guiding users to native `/grill-me` (step-by-step requirement interview) or `/plan` (when a rough plan already exists), completing the 5-role pipeline (`@lead -> @researcher -> @planner -> @builder -> @verifier`).
- **`auto-boost` Skill (`.agents/skills/auto-boost/SKILL.md`):** Automated 3-stage deep-reasoning and parallel investigation pipeline (`2` parallel `invoke_subagent` angles + main-chat deep synthesis + bounded `3`-round Build/Verify loop) replacing routine `/boost` for complex problems or persistent bugs.
- **`auto-learn` Skill (`.agents/skills/auto-learn/SKILL.md`):** Replaces native `/learn` and consolidates `/compound` — suggested when fixing recurring errors or when the user provides new instructions to modify rules (classifies `Test/Lint -> Rule -> Skill -> Solution Doc`, checks existing files first to prevent duplicates, and drafts a clickable `/approve` proposal).
- **Manual Section 7 — Agents & Agent Skills Guide (`MANUAL_EN.md` & `MANUAL_TH.md`):** Added Section 7 to the Table of Contents and body of both manuals detailing the `5`-Agent dynamic pipeline, strict boundaries, `6` on-demand Agent Skills (`Progressive Disclosure`), and `3`-domain foundational capabilities, plus synced Section 3C shell policy notes for `Visual & Video`.
- **Default Tech Stacks & Foundational Skills by Domain (`AGENTS.md` §10 & All 4 Profiles):** Added built-in default stacks, foundational capabilities, and mandatory verification rules for all `3` domains (`Coding`: Python 3.11+/`uv`/`pytest`/`ruff` or TypeScript/Node.js/`pnpm`/`vitest`/`eslint`/`prettier` + `browser_preview`/`playwright`; `Visual & Video`: `FFmpeg`/`FFprobe`, `Remotion`+`TailwindCSS`, Python `google-genai`/`pillow`/`moviepy`, Gemini API models + `assets/ > 0KB` & `ffprobe` sync/inspection; `Docs & Data Analysis`: Python `pandas`/`numpy`/`openpyxl`/`duckdb`, `matplotlib`/`seaborn`/`plotly`, `pypdf`/`pdfplumber`/`python-docx`/`reportlab`/`weasyprint` + zero mental math & `output/` deliverables), enabled `run_command` in `visual-video` (`@builder: auto`, `@verifier: sandbox`), expanded profile unit tests, and preserved all `30` initial-setup placeholders.
- **Post-Install `/plan` & `/grill-me` Guidance:** Added clear next-step prompts across `install.py`, `workflow_ops.py setup`, `AGENTS.md`, `@lead` (all `4` profiles), `README.md`, `MANUAL_EN.md`, and `MANUAL_TH.md` guiding users to run `/plan` (begin project planning) or `/grill-me` (elicit requirements step-by-step) immediately after installation.
- **Strict Language Lock & Permanent Language Switching (`workflow_ops.py set-language`):** Enforced that all chat replies and saved `artifacts/` remain in the initially selected language regardless of the language typed by the user; if a change is requested, `@lead` asks via `ask_question` whether it is permanent and updates `AGENTS.md` + workflow files safely via an upgraded `run_set_language()` (preserving system-docs `**English**` and wizard option lists, covered by unit tests).
- **Anti-Empty-Prompt `ask_question` Guard:** Added an explicit rule in `agents-and-handoff.md` and `@lead` (all `4` profiles) prohibiting prose that invites option selection without emitting the `ask_question` tool call in the same turn.
- **Bilingual `CHANGELOG.md`:** Added this English & Thai release history document linked from [README.md](./README.md).

#### Changed
- **Circuit Breaker `> 3` Attempts Escalation:** When a task remains unresolved after `3` consecutive attempts, agents halt immediately, summarize blockers, and present a clickable menu **recommending that the user invoke native `/boost`** (`Enter`).
- **Updated 2-Pool Model Matrix (`Claude Models` -> `Gemini Models`):** Replaced `gemini-3.8-flash` with **`Gemini Helium`** (`gemini-helium-{low,medium,high,xhigh}`) tailored per agent role alongside `Gemini Neon` / `Orchestrator (Neon)`, and completely removed `Argon` and `GPT` (`gpt-oss-120b-medium`) references.
- **Progressive Disclosure Refactor of `AGENTS.md` (-46% Size):** Moved the full 2-Pool Swarm Model+Effort Matrix into [.agents/rules/agents-and-handoff.md](./.agents/rules/agents-and-handoff.md) §5 and pruned duplicated prose across §0/§6/§9 while keeping all `12` Hard Constraints, `5` Agent links, `6` Skill links, and `30` unique placeholders intact (`20,872 B` -> `11,261 B`).
- **Verification & Self-Tests:** Updated `verify_workflow.py` to recursively validate JSON templates under `.agents/templates/` (`rglob("*.json")`), and expanded `test_workflow_ops_and_hooks.py` to verify all `4` profiles (`coding`, `visual-video`, `docs-data`, `all-in-one`) pass `verify_workflow.audit_workspace()` with `0` errors alongside `save_diff` toggle and checkpoint persistence tests.

---

### [v1.5.0] — 2026-12-18 — Source Conversation ID in `/handoff`, `> 450K` Trigger & Auto Checkpoint Docs (`4aad674` .. `9913e0c`)
- Added `--conversation-id` / `source_conversation_id` support to `workflow_ops.py` (`handoff`, `log-turn`, `save_checkpoint`) and `SessionStart` hook (`workflow_hooks.py`) so new chat windows reference only the source conversation transcript (`conversation://<id>`).
- Added proactive `> 450K` Context Memory `/handoff` guidance and detailed **Auto Checkpoint** documentation in [README.md](./README.md), [MANUAL_EN.md](./manual/MANUAL_EN.md), and [MANUAL_TH.md](./manual/MANUAL_TH.md).

---

### [v1.4.0] — 2026-12-17 — Customization Guide & Turbo Mode Tip (`f5727c9`)
- Added Section 6 to [MANUAL_EN.md](./manual/MANUAL_EN.md) and [MANUAL_TH.md](./manual/MANUAL_TH.md) covering how to add custom Agents (10-element schema), Rules, Restrictions (prompt-level vs. deterministic `workflow_hooks.py` guards), and Skills.
- Added the **Turbo Mode** recommendation in [README.md](./README.md) and manuals to cut repetitive terminal-approval popups while keeping `/approve` and `PreToolUse` safety hooks active.

---

### [v1.3.0] — 2026-12-16 — Zero-Dependency Auto-Installer (`install.py`) & Governance Upgrades (`e207de9`, `1dd951b`, `c5e0e0e`)
- Added zero-dependency [install.py](./install.py) (Pure Python 3.10+ Stdlib, Zip-Slip protection, safe non-overwrite guard for `AGENTS.md`/`.agents/`, preserves existing `README.md`/`LICENSE`/`.git`, updates `.gitignore`, auto-adjusts `python3` in `hooks.json` on macOS/Linux, runs `verify_workflow.py`) and 1-step Antigravity chat auto-install prompt.
- Removed duplicate schedule template (`33` -> `30` placeholders) in favor of native `/schedule` and `/automation`.
- Strengthened 4 governance rules: Command Intake Review & Operational Efficiency Alert, Strict Reuse-First / Consolidate-Before-Create & Redundant Code Alert, Anti-Reward Hacking, and `> 3` Failures Collaboration Escalation.

---

### [v1.2.0] — 2026-11-27 — 2-Pool Auto-Swarm Alignment, Expanded CLI (`rollback`/`prune`/`inspect`) & Safety Hooks (`8413a7c`, `4a80ed8`)
- Added `rollback` (`dry-run` + `SHA-256` verification), `prune` (auto-deletes `backup/` older than `30` days; never touches `artifacts/`), and `inspect` (`quick` / `full` / `tools-only` + `--tool`) to `workflow_ops.py`.
- Added deterministic `PreToolUse` guards in `workflow_hooks.py` blocking unauthorized Git branch creation, destructive Git commands (`reset --hard`, `clean -f`, `checkout -- .`), and automatic deletion of `artifacts/`.
- Standardized Tier 2 Auto-Swarm threshold at `>= 11` modified files or `>= 2` disjoint workstreams with Dirty-Tree `workspace:"inherit"` safety, and clarified native `/compact` usage (`Enter`).

---

### [v1.1.0] — 2026-11-25 — Task-Based Rules, Clickable Menus, Bug Reminders & First-Time Language Setup (`84e8991`, `c604dce`)
- Split `.agents/rules/` into `4` task-based rule files (`rules.md`, `coding-and-safety.md`, `commands-and-tools.md`, `agents-and-handoff.md`).
- Added clickable `ask_question` menus for `/approve`, `/handoff` vs. `/compact`, and command recommendations, plus `SessionStart` `3–7` day unresolved bug reminders and `set-language` onboarding.
- Added plain-language overview, Mini Glossary, and Goal-to-Command cheat sheet for non-programmers in [README.md](./README.md) and manuals.

---

### [v1.0.0] — 2026-11-20 — Initial Starter Kit Release (`50e7407` .. `7cbd836`)
- Launched the portable Antigravity Agent Workflow starter kit with `AGENTS.md`, `4` core agents, `4` skills, `hooks.json`, pure-Python `workflow_ops.py`/`workflow_hooks.py`/`verify_workflow.py`, Rolling `15` Checkpoints with monotonic ISO 8601 / RFC 3339 UTC microsecond timestamps, `/handoff`, GitHub Actions CI, bilingual docs (`README.md`, `CONTRIBUTING.md`, `MANUAL_EN.md`, `MANUAL_TH.md`), and sponsor links.

---

## ภาษาไทย

บันทึกการเปลี่ยนแปลงสำคัญทั้งหมดของโปรเจกต์ **Antigravity Agent Workflow with Auto-Swarm** เรียงจากรุ่นล่าสุดลงไปครับ

### [v1.18.1] — 2027-01-01 — ปรับสัดส่วนกล่อง Context Memory & Quota Usage เท่ากัน 50/50 พอดีกรอบ

#### ปรับปรุง
- **แบ่งความสูงกล่อง Context Memory และ Quota Usage เท่ากัน 50/50 (`.agents/templates/plugins/context-meter/sidecars/context_bar/styles.css`, `index.html`):** ปรับ `.ctx-card` และ `.quota-card` เป็น `flex: 1 1 0` (คง `min-height: auto` ไม่บีบเนื้อหาเมื่อหดจอ), จัด `.ctx-grid` และ `.q-pie-item` กึ่งกลางอย่างสมดุลใน `.q-group`, เติมพื้นที่ว่างเหนือแถบ Footer พอดีไม่ล้นขอบ และอัปเดต cache-busting เป็น `?v=10` (ผ่านเทสต์ Node `11/11`)

---

### [v1.18.0] — 2027-01-01 — สถาปัตยกรรม SSOT กะทัดรัด, ซับเอเจนต์ Least-Privilege, ขันน็อตฮุค U1–U4 (AST Diff Gate & ถามสร้าง Branch รันไทม์) และหน้าปัด Context Meter 5 หมวด 2 ภาษา

#### เพิ่มเติมและอัปเกรด
- **ปลั๊กอิน Context Memory Usage แยก 5 หมวด 2 ภาษา & Quota Usage กะทัดรัด (`.agents/templates/plugins/context-meter/`, `workflow_ops.py`):** แยกการใช้ความจำเป็น `5` หมวดสี (*สนทนา*, *เครื่องมือ*, *ซับเอเจนต์*, *การคิด AI*, *ฐานระบบและกฎ*) พร้อมปุ่มสลับโหมดสีวงแหวน (`สี: ประเภท` / `สี: ระดับ`), ซิงค์ภาษาหน้าปัดไทย/อังกฤษอัตโนมัติ (`ui_config.json` ผ่าน `setup`, `set-language`, หรือ `install-context-plugin --language`), รองรับ `.agents/ck/context_capacity.json` และ `CONTEXT_METER_CAPACITY_MAP`, กรอง `PLANNER_RESPONSE` แม่นยำ, รีเซ็ต `aria-valuenow`, ย้ายป้าย `Weekly`/`5h` เหนือวงแหวนพร้อมสีเวลารอรีเซ็ต (`<25%`/`Full` เขียว, `25–50%` ส้ม, `>50%` แดง), และลดความสูงกล่อง Quota Usage ตาม Option A (`~245px`, `?v=9`) ให้พอดีขอบล่างพร้อมแถบ Footer ครบไม่ล้นจอ (ผ่านเทสต์ Node `11/11`)
- **ลด Prompt Bloat แบบ SSOT, นโยบาย Swarm 2 พูลไดนามิก และตารางลำดับการแสดงชื่อไฟล์ (`AGENTS.md`, `.agents/rules/`, `.agents/agents/`, 4 โปรไฟล์, `verify_workflow.py`):** ลดขนาดไฟล์ Markdown ที่โหลดซ้ำซ้อนและล็อกความตรงกัน 100% ของทั้ง `4` โปรไฟล์, เพิ่มตาราง Output Mode & Filename Precedence, รวม Retry Ladder เป็นเส้นเดียว, เปลี่ยนตารางโมเดลเป็นนโยบายไดนามิก 2 พูล (`swarm action:"models"`), และเพิ่ม `[WARN]` กัน Bloat รวมถึงข้าม Fenced Code Block และ `OSError` guard ใน `verify_workflow.py`
- **ซับเอเจนต์แบบ Least-Privilege และล้าง Domain Leak (`.agents/agents/`, 4 โปรไฟล์):** ตั้ง `mainAgent: false` สำหรับซับเอเจนต์สายอ่าน/เฉพาะทาง, คุม `sandbox`, และล้างข้อมูลข้ามโดเมนพร้อมเทสต์ Parity อัตโนมัติ
- **อัปเดตภาพ Flowcharts `v1.18.0` EN/TH และคู่มือทั้งหมด (`.github/assets/workflow-flowchart-{en,th}.jpg`, `README.md`, `manual/`):** เรนเดอร์แผนภาพความละเอียดเต็ม `2688x1512` ใหม่ทั้งภาษาอังกฤษและภาษาไทย พร้อมซิงค์คู่มือครบ `6` ไฟล์, `README.md` และ `CHANGELOG.md` เป็นรุ่น `v1.18.0`

#### ขันน็อตและแก้ไข
- **ปรับปรุงความปลอดภัยและลดแรงเสียดทานฮุค U1–U4 (`workflow_hooks.py`, `workflow_risk.py`, `test_workflow_ops_and_hooks.py`):**
  - **U1 (`_has_today_backup`):** เปลี่ยนเป็นตรวจ integrity ของ Pre-Action Backup ล่าสุดของวันนั้นแบบ Fail-Closed (`backup_sha == expected_sha`, `size`, `timestamp`, `st_nlink == 1`, เดินตรวจ symlink/junction ทุกชั้น) อนุญาตแก้ไฟล์ Protected ซ้ำในวันเดียวกันได้โดยไม่สร้าง backup กลางทางซ้ำซ้อน และคง `status == "absent"` แบบ Fail-Safe
  - **U2 (`_is_session_artifact_path`):** ขยายสิทธิ์เขียนนอกโปรเจกต์เฉพาะ Session Artifact ที่ปลอดภัย (`.html,.htm,.md,.png,.jpg,.jpeg,.webp,.svg,.json,.txt,.csv,.pdf`), `scratch/`, และ `browser_sandbox/{uploads,references}/` พร้อมบังคับ absolute path, ตรวจ symlink/junction ก่อน `resolve()`, บล็อก hardlink และบล็อกไฟล์ executable 100%
  - **U3 (`AMBER-git-branch-create` ถามรันไทม์ `ask`):** เปลี่ยนการสร้าง Git Branch (`checkout -b/-B`, `switch -c`, `worktree -b`, `branch <name>`) จาก hard-deny เป็นถามยืนยันรันไทม์เสมอ (`decision: "ask"`/`"force_ask"` แม้ `amber_policy=off`) โดยรันหลังตรวจ Tier Red ครบทุกชั้น (กัน short-circuit downgrade บนคำสั่งต่อโซ่) และอุด alias/config injection (`GIT_CONFIG_COUNT`/`GIT_CONFIG_KEY_*`, `git config alias.*`, `include.path`) รวมถึงแฟล็กรวม (`-vC`, `-fc`, `-fM`)
  - **U4 (`test_expectation_tampering` ด้วย Python `ast` แบบ Fail-Closed):** เพิ่มการหักล้าง 1:1 ด้วย canonical AST `(func_name, core_args, non_msg_keywords)` บนไฟล์ `.py` (เพิ่มเฉพาะ `msg` ไม่ติด false positive แต่การเปลี่ยนค่า, `msg` ที่มี side-effect, เปลี่ยน `places` ใน `assertAlmostEqual` หรือ `SyntaxError` ยังจับ `[MAJOR]` ครบ)
- **เร่งความเร็ว, `learn recall` อ่านอย่างเดียว และปิดจุดบกพร่อง Sibling Re-check (`verify_workflow.py`, `workflow_learning.py`, `workflow_hooks.py`, `workflow_ops.py`):** เร่ง `audit_workspace` (`6.6s` → `2.4s`), ปรับ `learn recall` เป็น Read-Only โดยค่าเริ่มต้น (`--record-telemetry` แบบ opt-in), ซ่อม `PostToolUse` จับ non-zero exit + early return, ปิดจุดบกพร่องจริง `21` รายการ และขยายชุดทดสอบเป็น `87` Python tests + `11` Node tests

---

### [v1.17.0] — 2026-12-30 — ระบบเรียนรู้เชิงวิวัฒนาการ, สกิล `auto-swarm` & `check-swarm`, ฮุคบังคับเตือน Tier Red/Amber, PostToolUse ดักจับ/นับรอบ/ค้นคืนอัตโนมัติ, ด่านกันแก้ขอไปที, คลังบั๊ก `/bug-hunt`, ตัวแนะนำเครื่องมือ 4 ชั้น และศูนย์รวมคู่มือ `manual/`

#### แก้ไขและเพิ่มประสิทธิภาพ
- **แก้ False-Positive `2>&1`, อุดช่องโหว่ Zero-Space Redirect & ขันน็อตความปลอดภัย (`workflow_hooks.py`, `workflow_risk.py`, `workflow_ops.py`):** รวมตรรกะตรวจการเขียนทับไฟล์ไว้ที่ `_FILE_REDIRECT_PAT` ให้คำสั่งอ่านอย่างเดียวที่ใช้ FD redirect (`2>&1`, `1>&2`, `>&2`, `*>&1`, `>&-`) ผ่านได้ปกติ ขณะที่ยังคงบล็อกการเขียนทับจริง (`>`, `>>`, `2>`, `&>`, รวมถึงกรณีไม่เว้นวรรคเช่น `>AGENTS.md`, `>.agents/ck/context.json`, `>Ref/note.txt`, `>backup/a.txt`) 100%; ขันน็อต `workflow_risk.py` ให้จับแฟล็กสั้น (`git push -fu`/`-fv`), `git -C.`/`--git-dir`, `rm -r -f` / PowerShell `Remove-Item`/`ri` ลบดิสก์หลัก, `sudo`/`env` shell pipes, `HEAD:+main`, `except` คั่นด้วยคอมเมนต์ และใช้ multiset cancellation ใน `test_expectation_tampering` (กัน false-positive เมื่อเพิ่ม assertion ใหม่ข้าง assertion เดิม); เพิ่มตัวสแกน quote-state `_inline_pem_continues_multiline` แยกสตริง PEM บรรทัดเดียว/คอมเมนต์ออกจากบล็อกหลายบรรทัดจริง; และลบ `.agents/ck/last_alert.log` อัตโนมัติเมื่อแก้ `artifacts/**/*.md` แล้วตรวจผ่าน `0` errors
- **แก้ตัวกรองรายการเรียนรู้ซ้ำ, ความแม่นยำ `stats`/`wontfix`, ตรวจความลับตอน `--save-solution` และ `--failed-approach` หลายค่า (`workflow_learning.py`, `workflow_hooks.py`, `workflow_ops.py`):** ให้ `learn list --candidates-only` แสดงรายการ `PROMOTED_RECURRING` ตรงกับ `SessionStart`, แยกสถานะ `wontfix` (`⚪` `[WONTFIX]`) ออกจาก `resolved` (`✅`) และให้ `stats` อ่านยอดหลักจาก `.agents/ck/bugs.json` รวมรายการ Markdown ที่ไม่ซ้ำ, บังคับตรวจความลับ (`assert_no_secrets`) ก่อนบันทึก `artifacts/solutions/`, และรองรับส่ง `--failed-approach` หลายค่าต่อคำสั่งเดียว (`action="append"`)
- **เร่งความเร็ว `inspect --mode quick` + `--test-filter` + `--audit-diff` (`workflow_ops.py`, `workflow_risk.py`):** ปรับ `--mode quick` ให้รัน `verify_workflow` + ชุด Fast Smoke Tests (จบภายใน `< 15s` เร็วขึ้น `>90%`) พร้อมเพิ่มแฟล็ก `--test-filter` และ `--audit-diff` / `--audit-diff-base` ใน `inspect`
- **ซิงค์ 4 โปรไฟล์, ตัวตรวจหัวข้อ `SKILL.md §N`, ด่านกันเอกสารหลุดซิงค์ และความสอดคล้องเรื่อง `RETIRED` (`verify_workflow.py`, 4 โปรไฟล์, `.agents/rules/`, `.agents/skills/`):** แก้คำอ้างอิง `verify-and-debug/SKILL.md §4` → `§5`, เชื่อม `learn recall` และ `auto-swarm`/`check-swarm` ครบทั้ง `4` โปรไฟล์พร้อมตรวจอัตโนมัติใน `verify_workflow.py` (รวมเช็กหัวข้อ `SKILL.md §N`, `PostToolUse` `run_command`, และตัวตรวจ Doc/CLI Drift `7 Skills` กับ `check-swarm` ใน `workflow-ops/SKILL.md`, `commands-and-tools.md`, `manual/MANUAL_{EN,TH}.md` และ Starter-Kit `README.md`), และระบุชัดว่าไม่มีการปลดระวางกฎเป็น `RETIRED` อัตโนมัติโดยไม่มี `/approve`

#### เพิ่มเติม
- **สกิลเฉพาะ Tier 2 `auto-swarm` (`7` สกิล), คำสั่ง `check-swarm` และจุดสังเกต `Auto-Triage` (`.agents/skills/auto-swarm/SKILL.md`, `AGENTS.md`, `rules.md`, 4 โปรไฟล์, `workflow_ops.py`):** เพิ่มสกิล `auto-swarm/SKILL.md` เพื่อเปิดใช้งานเครื่องมือ `swarm` ของ Antigravity Harness อย่างถูกกติกาหลัง `/approve` (เคารพ `auto_features.auto_swarm`, `swarm_pool` `gemini-first`/`claude-first`/`gemini-only`, `swarm_criteria`, กฎ Dirty-Tree `workspace:"inherit"` และการสลับพูลด้วย `swarm action:"model"`), เพิ่มสรุป `Auto-Triage / Auto-Boost / Auto-Swarm` ใน `AGENTS.md` ที่โหลดทุกเทิร์น, ต่อสาย CLI `workflow_ops.py check-swarm --files <f...> [--streams N] [--quota N] [--json]` (ค่าเริ่มต้น `default=False` แบบ opt-in ตรงกับ `Balanced` preset) และเพิ่มคำแนะนำ `check-swarm` ใน `suggest-tools` สำหรับงานขนาดใหญ่/หลายสาย
- **`PostToolUse (run_command)` ดักจับคำสั่งล้มเหลว, ค้นคืนแบบ One-Shot และตัวนับล้มเหลวต่อเนื่อง `N=2`/`N>=3` (`hooks.json`, `workflow_hooks.py`):** ผูก `run_command` ใต้ `workflow-hygiene-postcheck` `PostToolUse` พร้อมกรอง probe/diagnostic/user-cancel, ย่อคำสั่งแบบ Zero-Secrets, บันทึกความผิดพลาดลง `learning_memory.json`, ส่ง `[Auto-Recall on Command Failure]` แบบ One-Shot ผ่าน `PreInvocation`, และติดตามจำนวนครั้งที่คำสั่งเดียวกันพังต่อเนื่อง (`N=2` คิว `[Auto-Boost Trigger]` เมื่อเปิด `auto_features.auto_boost` พร้อม symlink guard, `N>=3` คิว `[Circuit Breaker]` แนะนำ `/boost`, และรีเซ็ตเฉพาะเมื่อ skeleton เดิมรันผ่านโดยไม่ให้คำสั่ง probe มาล้างตัวนับ)
- **เครื่องยนต์เรียนรู้เชิงวิวัฒนาการและค้นคืนออฟไลน์ (`workflow_learning.py`, `learning_memory.json` `v1.2.0`):** แยกโมดูล Pure Python Stdlib (อัปเกรดจาก `v1.1.0` อัตโนมัติ), ลายนิ้วมือแบบตัดค่าผันแปร, ฟิลด์ใหม่ `--root-cause`, `--tags`, `--files`, `--failed-approach` (ซ้ำได้), `--verify-cmd`, `--severity` (ผ่าน Zero-Secrets 100%), คำสั่งค้นคืน `learn recall` ข้าม 4 แหล่งข้อมูล (`learning_memory.json`, `artifacts/solutions/`, `artifacts/bug-reports/` + `bugs.json`, ADR), ขยาย `learn mine`, คำเตือนความรู้ล้าสมัยใน `verify_workflow.py` และตัวชี้วัด `recall_hits`/`useful_rate`/`recurrence_rate` ใน `stats`
- **ระบบเตือนความเสี่ยงคำสั่ง 3 ระดับ, บังคับเตือน Tier Amber ที่ Runtime & Anti-Quick-Fix Diff Gate (`workflow_risk.py`, `workflow_hooks.py`, `workflow_ops.py`):** เพิ่ม `check-command "<cmd>"` และฮุค `PreToolUse` แยก Red (`deny`), Amber (`decision: "ask"` ค่าเริ่มต้น หรือ `"force_ask"` / `"off"` ผ่าน `setup --amber-policy` พร้อมคำเตือน 4 ส่วน, สถิติ `amber_command_warn`, เกราะกันแอบลดค่าใน `context.json` และข้อยกเว้นปลอดภัยสำหรับคำสั่งเดี่ยว `workflow_ops.py check-command`), Green (`allow`); และเพิ่ม `audit-diff` ตรวจจับการแก้แบบขอไปทีครบ 5 รูปแบบ
- **คลังบั๊กเชิงโครงสร้าง, `/bug-hunt` 6 ขั้นตอน, ชี้จุดบอด 7 มิติ, ตัวแนะนำเครื่องมือ 4 ชั้น และศูนย์รวมคู่มือ `manual/` (`workflow_learning.py`, `workflow_ops.py`, `install.py`, `manual/`, `.github/`):** เพิ่ม `bug <add|list|update|close|summary>` (`.agents/ck/bugs.json` ซิงค์ `artifacts/bug-reports/README.md` บังคับ `--root-cause` + `--verify-cmd` ก่อนปิดบั๊ก `Critical`/`Major`), `/bug-hunt` 6 ขั้นตอน, กรอบชี้จุดบอด 7 มิติ, `suggest-tools --task "<งาน>" [--check-env]` ครบ 4 ชั้น, และย้ายคู่มือสองภาษาทั้งหมดรวมเข้า `manual/` (`manual/README.md`, `MANUAL_{EN,TH}.md`, `QUICK_GUIDE_{EN,TH}.md`, `CAPABILITIES_GUIDE_{EN,TH}.md`) พร้อมระบบสำรองและล้างไฟล์คู่มือเก่าที่ราก (`LEGACY_ROOT_MANUALS`) อัตโนมัติใน `install.py --upgrade` รวมถึงอัปเดต `README.md`, `CONTRIBUTING.md`, เทมเพลต PR/Issue และแผนภาพเวิร์กโฟลว์

---

### [v1.16.2] — 2026-12-27 — แก้ปัญหา Checksum ถาวร (ชี้ Release Asset ตรงกับ `SHA256SUMS.txt`, แฟล็ก `--verify-release`, ด่าน Smoke-Test ใน CI & ล็อก `LF` ด้วย `.gitattributes`)

#### แก้ไขและขันน็อต (Fixed & Hardened)
- **ชี้แหล่งดาวน์โหลดตรงกับ `SHA256SUMS.txt` (`install.py`):** เปลี่ยน `REPO_ZIP_URL` เริ่มต้นให้ดาวน์โหลดไฟล์ Release Asset ถาวร (`.../releases/download/v1.16.2/Antigravity-Agent-Workflow-with-Auto-Swarm-v1.16.2.zip`) ตรงกับไฟล์ที่ `SHA256SUMS.txt` คำนวณแฮชจริง 100%, เพิ่มแฟล็ก `--verify-release` ดึง `SHA256SUMS.txt` มาตรวจ SHA-256 อัตโนมัติแบบ Fail-Closed, และเพิ่ม fallback เมื่อเจอ HTTP 404 เฉพาะกรณีติดตั้งปกติที่ไม่ได้บังคับตรวจแฮช
- **เพิ่มด่าน Checksum Smoke-Test ใน CI (`.github/workflows/release.yml`):** อัปเดตการตรวจ URL ของ Release Asset/`SHA256SUMS.txt` และเพิ่มขั้นทดสอบอ่าน `dist/SHA256SUMS.txt` แล้วรันตัวติดตั้งตรวจแฮชกับไฟล์ ZIP จริงลงโฟลเดอร์ชั่วคราวก่อนอัปโหลดขึ้น GitHub Release ทุกรอบ
- **ล็อกมาตรฐานขึ้นบรรทัดใหม่ `LF` ข้ามแพลตฟอร์ม (`.gitattributes`, `workflow_ops.py`, `workflow_hooks.py`, `test_workflow_ops_and_hooks.py`):** เพิ่ม `.gitattributes` บังคับ `eol=lf` สำหรับโค้ด/เอกสาร/JSON/YAML และ `binary` สำหรับภาพ/ไฟล์บีบอัดเพื่อป้องกัน Windows แปลง `LF <-> CRLF` จนค่า `SHA-256` เพี้ยน, เพิ่ม `.gitattributes` ในรายการยกเว้นของตัวสแกนโปรเจกต์, และเพิ่มชุดทดสอบ Regression ครบทุกเคส

---

### [v1.16.1] — 2026-12-27 — แพตช์แก้ปัญหา Windows 8.3 Short Path ใน `inspect --domain-check`

#### แก้ไข (Fixed)
- **รองรับ Windows 8.3 Short Path (`workflow_ops.py`):** เพิ่ม `root = root.resolve()` ที่ต้นฟังก์ชัน `_run_domain_check` เพื่อให้การตรวจพาธใน `assets/manifest.json` ทำงานถูกต้องบน Windows ที่ใช้ชื่อโฟลเดอร์แบบย่อ 8.3 (เช่น `<TempDir>/RUNNER~1/...` บน GitHub Actions `windows-latest`) โดยไม่เกิด false positive `path outside repo root`

---

### [v1.16.0] — 2026-12-27 — ยกระดับความสามารถทั้ง 3 เวิร์กโฟลว์, ช่องว่างตั้งค่าตามสายงาน, ตรวจความพร้อมเครื่องมือ และตัวตรวจความสอดคล้องโปรไฟล์

#### เพิ่มเติมและปรับปรุง
- **ช่องว่างตั้งค่าตามสายงาน, คำสั่ง `preflight` แยกเดี่ยว, ตัวเลือกเสริม และขันน็อตความปลอดภัยข้ามโมดูล (`workflow_ops.py`, `workflow_hooks.py`, `install.py`, `project_fanout.py`):** ซิงค์ `PROFILE_OPTIONAL_PLACEHOLDERS` ให้ตรงกัน 100% ทั้ง 3 ไฟล์พร้อมเทสต์กัน Drift, เพิ่มตัวอย่าง `--guide` ครบทุกสาย (`TASK_1–3` + `all-in-one`), เพิ่มคำสั่ง `preflight [--profile] [--python] [--json]` แบบอ่านอย่างเดียว (ใช้ `PathFinder.find_spec` ไม่รัน `__init__.py`, กรอง CWD ใน `_safe_which`, ตรวจ `.venv`/`venv` อัตโนมัติ, แยกตรวจตาม Stack สายโค้ด, และเช็ก `GEMINI_API_KEY` แบบ boolean เท่านั้น), เพิ่ม `setup --protect-dir` (ซ้ำได้) + `--dry-run` + คง `placeholder_values` เมื่อสลับสายงาน + คุ้มครอง allowlist/junction, เพิ่ม `scan-project --profile` + `--exclude` + `confidence`/`signals`, เพิ่ม `inspect --domain-check` (ตรวจ Asset Manifest, PII และสูตร Excel `.xlsx` ผิดพลาดใน `output/` ด้วย Stdlib ล้วน), เซ็นเซอร์ความลับใน `diff`, Fail-Closed เมื่อ `context.json` เสียหาย, ลด False Positive ของ `ref_protection`, และกัน Symlink ใน `project_fanout.py`
- **ยกระดับสาย Coding (`coding.json`, ไฟล์ active `.agents/`, `rules.md` §5):** แก้คำอ้างอิง `browser_preview` ที่ไม่มีจริงให้ตรงระบบจริง (`@lead` เรียก `browser` subagent สำหรับตรวจ UI สด และ `@builder`/`@verifier` รัน Playwright ผ่าน `run_command`), เพิ่มการตรวจช่องโหว่แพ็กเกจ (Dependency Audit) และสแกนความลับหลุดใน Diff, เพิ่มเกณฑ์ Backward Compatibility/Rollback สำหรับ DB/API Migration และ Benchmark ก่อน-หลังสำหรับงานประสิทธิภาพ พร้อมซิงค์ `Working-Example Proposals` และ `4-Pillar ADR Check` เข้า `coding.json`
- **ยกระดับสาย Visual & Video (`visual-video.json`, `rules.md` §5):** แก้จุดขัดแย้ง `commandExecutionPolicy` ของ `@verifier` ให้ตรงกัน (`sandbox` อ่านอย่างเดียวสำหรับ `ffprobe`/`ffmpeg`), เพิ่มเกราะ **Proxy/Draft-First** และด่าน `/approve` ต้นทุน/จำนวนชิ้นงานก่อนยิง API แบบกลุ่ม, เพิ่ม **Asset Manifest**, ตรวจ **Platform Safe Zone**, ตรวจระดับเสียง/Clipping ด้วย `ffmpeg`, และใช้ Multimodal `read_file` ตรวจภาพ/เฟรมวิดีโอ/เสียงจริง
- **ยกระดับสาย Docs & Data Analysis (`docs-data.json`, `rules.md` §5):** เพิ่มเกราะ **PII & Data Privacy** และการจำกัดการดึงตารางใหญ่เข้าแชต, เพิ่ม **Reproducible Audit Trail** (สคริปต์คำนวณ + แหล่งที่มา/จำนวนแถว/กฎปัดเศษ), แยกส่วน **ข้อเท็จจริง / สมมติฐาน / ข้อเสนอแนะ** ในบทสรุปผู้บริหาร, และใช้ Multimodal `read_file` (`formulas`/`visual`/`page_image`) ตรวจสูตรและหน้าตาไฟล์ `.xlsx`/`.pdf`/`.docx`/`.png`
- **คู่มือเลือกโมเดลแชตหลักระดับ `Neon` ขึ้นไป และสูตร `Neon+ -> /handoff -> Helium` (`MANUAL_EN.md`, `MANUAL_TH.md`, `QUICK_GUIDE_EN.md`, `QUICK_GUIDE_TH.md`):** เพิ่มคำแนะนำการเลือกโมเดลแชตหลักระดับ **`Neon` ขึ้นไป** (`Gemini Neon`, `Orchestrator (Neon)`, หรือ `Gemini Carbon`) เพื่อให้ด่าน `/approve` และเมนูคลิก `ask_question` ทำงานเสถียร พร้อมขั้นตอน **`Neon+` (วางแผนและอนุมัติ) -> `/handoff` -> `Helium` (ลงมือทำไวและประหยัดโควตา)** โดยคงเกราะความปลอดภัยระดับฮุคครบ `100%` และระบุจังหวะสลับกลับ `Neon+`
- **ซิงค์ `all-in-one.json`, ทางเลือกตรวจซ้ำแบบ 2 ขั้น, ตัวตรวจโปรไฟล์และคู่มือ (`all-in-one.json`, `coding.json`, `visual-video.json`, `docs-data.json`, `workflow_ops.py`, `verify_workflow.py`, `test_workflow_ops_and_hooks.py`, `CAPABILITIES_GUIDE_*.md`, `MANUAL_*.md`, `README.md`):** ซิงค์ความสามารถใหม่ครบเข้า `all-in-one.json`, อัปเกรด **Optional Similar Root-Cause / Sibling Re-check** เป็น **เมนูคลิก 2 ขั้น** ครบทั้ง `4` โปรไฟล์และคำเตือน `[SiblingRecheck]` (หลังเลือก Sibling Re-check ให้เลือกต่อระหว่าง **`Perform standard verification`** แบบอ่านอย่างเดียว หรือ **`Continue fixing until the bug count reaches 0 and the pass rate reaches 100%`** พร้อม Pre-Action Backup, รันเทสต์ใหม่ทุกรอบ, Circuit Breaker $N \ge 3$ ต่อต้นตอเดิม และ Checkpoint Pause), ขยาย `verify_workflow.py` ตรวจ Schema 10 องค์ประกอบและความขัดแย้งภายในไฟล์โปรไฟล์ JSON ทั้งหมด, เพิ่มชุดทดสอบยืนยันความตรงกันกับ `coding.json`, และอัปเดตคู่มือ 2 ภาษาให้ตรงกัน

---

### [v1.15.3] — 2026-12-27 — แพตช์ซิงค์ตัวติดตั้งและแก้ไขลิงก์คู่มือความสามารถสำหรับโปรเจกต์ปลายทาง

#### แก้ไข (Fixed)
- **ซิงค์ตัวติดตั้งและรายชื่อไฟล์ของระบบ (`install.py`, `workflow_ops.py`, `workflow_hooks.py`):** เพิ่ม `CAPABILITIES_GUIDE_EN.md` และ `CAPABILITIES_GUIDE_TH.md` ลงใน `WORKFLOW_ITEMS`, `PROTECTED_EXISTING`, `WORKFLOW_OWNED_TOP_FILES` และ `EXISTING_PROJECT_IGNORED_FILES` เพื่อให้การติดตั้งใหม่ การอัปเกรด และการสแกนโปรเจกต์คัดลอกและรับรู้คู่มือใหม่ทั้ง 2 ไฟล์ครบถ้วน
- **แก้ลิงก์ในหัวเอกสารคู่มือใหม่ (`CAPABILITIES_GUIDE_EN.md`, `CAPABILITIES_GUIDE_TH.md`):** เปลี่ยนลิงก์ `./README.md` เป็น `./AGENTS.md` (ซึ่งติดตั้งลงในโปรเจกต์ปลายทางเสมอ) เพื่อไม่ให้ตัวตรวจเวิร์กโฟลว์แจ้งลิงก์ขาดหลังติดตั้ง
- **อัปเดตชุดทดสอบอัตโนมัติ (`test_workflow_ops_and_hooks.py`):** เพิ่มการคัดลอกและตรวจสอบคู่มือใหม่ทั้ง 2 ไฟล์ในเคสทดสอบติดตั้งและเคสทดสอบ 4 โปรไฟล์ (ผ่านครบ `56/56` Python tests และ `5/5` Node tests)

---

### [v1.15.2] — 2026-12-27 — คู่มือความสามารถและฟีเจอร์แยกตามสายงาน (EN/TH) และปรับปรุงสารบัญเอกสาร

#### เพิ่มเติมและปรับปรุง
- **คู่มือความสามารถแยกตามสายงาน (`CAPABILITIES_GUIDE_EN.md`, `CAPABILITIES_GUIDE_TH.md`):** เพิ่มคู่มือฉบับเข้าใจง่ายทั้งภาษาอังกฤษและภาษาไทย ครอบคลุมภาพรวมความสามารถ, ประโยชน์, กลุ่มเป้าหมาย, ประเภทงานที่เหมาะสม, ความสามารถแยกตามสายงาน/บทบาทหน้าที่, ฟีเจอร์แยกตามประเภทผู้ใช้ และคำแนะนำเฉพาะสายงาน (เครื่องมือที่ควรติดตั้ง, สกิลที่ควรเสริม, แนวทางวางแผนเชิงกลยุทธ์ และ Best Practices) สำหรับ `Coding`, `Visual & Video`, `Docs & Data Analysis`, และ `All-in-one`
- **คู่มือฉบับย่อภาษาง่าย (`QUICK_GUIDE_EN.md`, `QUICK_GUIDE_TH.md`):** เพิ่มหัวข้อที่ 7 *"เหมาะกับใคร & เคล็ดลับเลือกใช้ให้ตรงสายงาน / Who Is This For?"* พร้อมลิงก์เชื่อมต่อไปยังคู่มือความสามารถแยกตามสายงาน
- **อัปเดตสารบัญเอกสาร (`README.md`, `MANUAL_EN.md`, `MANUAL_TH.md`):** เพิ่มลิงก์เข้าถึง `CAPABILITIES_GUIDE_EN.md` และ `CAPABILITIES_GUIDE_TH.md` ในแถบหัวเรื่อง ตาราง Documentation Hub และส่วนหัวของ `MANUAL` โดยคงรายละเอียดทางเทคนิคเดิมไว้ครบถ้วน

---

### [v1.15.1] — 2026-12-27 — แพตช์ความเข้ากันได้ย้อนหลัง (กัน `KeyError` ใน `tasks.json` รุ่นเก่า, เติมภาษาอัตโนมัติ `--upgrade` รุ่นก่อน `v1.11.0` & CI Ubuntu)

#### แก้ไขและขันน็อต (Fixed & Hardened)
- **กัน `KeyError` กับ `tasks.json` รุ่นเก่า (`workflow_ops.py`):** เปลี่ยนการอ้างคีย์ตรง (`t['id']`, `t['status']`, `t['progress']`, `t['title']`) เป็น `.get(...)` ใน `run_task` (`list`, `update`, `done`) เพื่อให้ไฟล์งานรุ่นเก่าหรือที่แก้เองซึ่งไม่มีคีย์ `progress` ทำงานได้ไม่แครช
- **รองรับการเติมภาษาอัตโนมัติหลัง `--upgrade` สำหรับรุ่น `v1.8.0`–`v1.10.0` (`install.py`):** เพิ่มเงื่อนไข fallback แบบปลอดภัยใน `_reapply_saved_setup_on_upgrade()` เพื่อรัน `set-language --no-backup` เมื่อ `context.json` ยังไม่มีคีย์ `setup_completed` แต่มี `chat_language` ที่ถูกต้องและ `AGENTS.md` ถูกเติมภาษาไว้แล้ว โดยยังคงข้ามโปรเจกต์ใหม่ที่ยังไม่ตั้งค่า
- **ความเข้ากันได้บน Ubuntu CI & ชุดทดสอบ Regression (`test_workflow_ops_and_hooks.py` — `56` Python tests + `5` Node tests):** ครอบเคสทดสอบ Windows trailing-dot ด้วย `if os.name == "nt":` ให้ผ่านครบทั้ง Ubuntu/macOS/Windows (Python `3.10`/`3.12`/`3.14`) และเพิ่มชุดทดสอบย้อนหลังสำหรับ `tasks.json` ที่ไม่มี `progress` และการอัปเกรดจากรุ่นก่อน `v1.11.0`

---

### [v1.15.0] — 2026-12-27 — ระบบเรียนรู้ตัวเองมีขอบเขต (`learn` v1.1.0), คำสั่ง `adr` & ตรวจ ADR Drift, Timeout `240s` & ขันน็อตความปลอดภัยครบชุด

#### เพิ่มเติมและเปลี่ยนแปลง (Added & Changed)
- **ระบบเรียนรู้ตัวเองแบบมีขอบเขต (`learn` v1.1.0), โปรไฟล์ผู้ใช้ & ตัวนับชนเกราะ (`workflow_ops.py`, `workflow_hooks.py`, `auto-learn/SKILL.md`, `AGENTS.md`, `MANUAL_EN.md`, `MANUAL_TH.md`):** เพิ่มคำสั่ง `workflow_ops.py learn` (`record-error`, `record-correction`, `mine`, `list`, `promote [--save-solution]`, `dismiss`, `verify-outcome`, `profile`, `prune`) บนสคีมา `v1.1.0` `.agents/ck/learning_memory.json` พร้อมตัวกรองความลับ (Zero-Secrets); แสดงโปรไฟล์สไตล์การทำงานของผู้ใช้ (`<= 10` ข้อ) และรายการเสนอปรับกฎที่ควบคุมด้วย `auto_features.auto_learn` ใน `SessionStart`; เพิ่มตัวนับ `guardrail_blocks` แบบ Fail-Safe ใน `PreToolUse` ที่เก็บเฉพาะรหัสกฎที่อนุญาต (ไม่เก็บคำสั่งดิบ)
- **คำสั่งบันทึก ADR (`workflow_ops.py adr`), `[ADR Reminder]` & เตือน ADR Drift (`workflow_ops.py`, `verify_workflow.py`, `plan-and-build/SKILL.md`, `commands-and-tools.md`):** เพิ่มคำสั่ง `workflow_ops.py adr` สำหรับสร้างบันทึกการตัดสินใจเชิงสถาปัตยกรรมและอัปเดตสารบัญ `artifacts/project-memory/README.md` อัตโนมัติ, เพิ่ม `[ADR Reminder]` ใน `log-turn` กับสถิติ ADR/การเรียนรู้ใน `stats`, และเพิ่มคำเตือน ADR Drift แบบไม่บล็อกใน `verify_workflow.py`
- **ขยายค่า Timeout เริ่มต้นของ `inspect` (`120s` → `240s`) & ละเว้นไฟล์ `.lock` (`workflow_ops.py`, `install.py`, `.gitignore`):** ปรับค่า Timeout เริ่มต้นต่อด่านเป็น `240` วินาทีเพื่อรองรับการรันชุดทดสอบเต็มบน Windows/OneDrive ได้เสถียร (ยังคงกำหนดเองด้วย `--timeout` ได้) และเพิ่ม `.agents/ck/*.lock` ลงใน `.gitignore` กับ `install.py`

#### แก้ไขและขันน็อตความปลอดภัย (Fixed & Hardened)
- **อุดช่องโหว่ `PreToolUse` ทั้ง Shell, Script และ Config (`workflow_hooks.py`, `workflow_ops.py`):** ย้าย `backup/` เข้ากลุ่ม Protected, ป้องกันการลักลอบแก้ `protected_prefixes` ใน `.agents/ck/context.json`, บังคับ `argparse(allow_abbrev=False)` และตรวจเส้นทาง `--output`/`--report`/`--repo-root` + NTFS ADS (`:stream`), พร้อมอุดทางลัดปฏิบัติจริงทั้งขีด Unicode, backtick หน้าตัวคั่นพาธ, cmd caret, การตัดคำด้วยเครื่องหมายคำพูด, `/./` และจุด/ช่องว่างท้ายชื่อบน Windows, การติดตามโฟลเดอร์ปัจจุบันผ่าน `cd`/`pushd`/`popd`, การย้อนพาธ `..`/`.`, คำสั่ง `git` (`switch --orphan`, `--config=alias.*`/`--config-env=alias.*`, `worktree -b`, quoted pathspecs), การเรียกทางอ้อม (`Start-Process`/`subprocess`), `sed` แบบรวมแฟล็ก (`-ni`/`-Ei`/`--in-place`), `Path.rename`/`replace`, `os.truncate` และรูปแบบโหมดเขียนของ `open()` ใน Python โดยไม่เกิด false positive กับ `mode='r'`
- **ขันน็อตความสมบูรณ์ข้อมูล, Concurrency, ตัวกรองความลับ & `--upgrade` (`workflow_ops.py`, `install.py`, `verify_workflow.py`):** เพิ่มการเขียนแบบ Atomic (`temp + os.replace` พร้อม retry 5 ครั้งบน Windows `PermissionError`), ระบบ File Lock ข้ามแพลตฟอร์ม (`msvcrt`/`fcntl`), ตรวจ NTFS Junction, ตรวจการชนกันของไฟล์/โฟลเดอร์ภายใน manifest ก่อน `run_rollback`, ตรวจชื่อโฟลเดอร์และสคีมา manifest ใน `run_prune`, ตรวจ SHA-256 หลังคัดลอกใน `run_backup`/`install.py`, ตรวจค่าล่วงหน้า + escape JSON/Python + บล็อก `\r\n\x00` ใน `setup`/`set-language`/`set-placeholders`, ใช้ตัวกรองความลับชุดเดียวกันครบทุก CLI และ `scan-project` (กรองก่อนตัดความยาว), ใช้ `errors="replace"` ใน `verify_workflow.py`, ปรับการจัดอันดับเครื่องหมายบั๊กและการลดระดับ `context-meter` หลัง compact, และอุดช่องโหว่ `install.py --upgrade` (คง `SRC_DIR`, ห่อขั้นตอน re-apply ใน rollback, ตรวจ `setup_completed`, คง YAML frontmatter, คงค่า boolean ของ `alert-stop-gate`, รองรับ `UnicodeDecodeError`, และลบโฟลเดอร์แบบปลอดภัยต่อ junction)
- **ชุดทดสอบ Regression (`55` Python tests + `5` Node tests):** ผ่านครบ 100% (`test_workflow_ops_and_hooks.py` `55/55` OK, `meter_core.test.mjs` `5/5` OK, `verify_workflow.py` `Exit 0`, และ `check-placeholders` ครบ `30` ช่อง)

---

### [v1.14.3] — 2026-12-25 — ปิดครบ 100% ของ Issue #13 & #12, อุด Sibling Risks & อัปเดตภาพประกอบ Context Memory Usage

#### เพิ่มเติมและเปลี่ยนแปลง (Added & Changed)
- **อัปเดตภาพประกอบ `Context Memory Usage` (`.github/assets/memory-context-usage.jpg`):** แทนที่ภาพตัวอย่างปลั๊กอินที่อ้างอิงใน `README.md` ทั้งส่วนภาษาอังกฤษและภาษาไทยด้วยภาพหน้าจอ Context & Quota รุ่นล่าสุด
- **ปรับความสอดคล้องเอกสารและ 4 โปรไฟล์ครบถ้วน (`MED-01`, `LOW-01`):** อัปเดตการอ้างอิงเลขหัวข้อเดิมของ `AGENTS.md` (`§6`/`§7`/`§8`/`§9`/`§10`) ครบทุกไฟล์ใน `.agents/rules/`, `.agents/skills/`, `.agents/agents/`, โปรไฟล์ทั้ง `4` ชุด (`coding.json`, `visual-video.json`, `docs-data.json`, `all-in-one.json`), `MANUAL_EN.md` และ `MANUAL_TH.md` พร้อมอัปเดต docstring และจำนวนสกิล (`4 Skills` → `6 Skills`)

#### แก้ไขและขันน็อตความปลอดภัย (ปิด Issue #13 & #12 + Sibling Re-check)
- **ขันน็อต `PreToolUse` & Windows Case/Junction (`CRIT-02`, `HIGH-01`, `HIGH-02`, `HIGH-05`, `HIGH-06`):** ล้าง PowerShell backtick escapes (`` g`it ``), บล็อก PowerShell encoded command (`-e`/`-en`/`-enc`..`-encodedcommand`/`-ec` โดยไม่เกิด false positive กับ `pwsh -c "pip install -e ."`), เพิ่มตัวกัน `chdir` และ `Move-Item`/`mv artifacts` (ไม่เกิด false positive กับ `grep -ri foo artifacts/` และ `mv a b ; ls artifacts/`), ใช้ `_is_junction_or_symlink()` ครบใน `_has_today_backup()` และ `run_install_context_plugin()`, ปรับ `_resolve_safe_output_path()` เป็น case-insensitive บน Windows/macOS, แก้ `_has_today_backup()` ให้ตรวจโฟลเดอร์อื่นของวันนี้ต่อแทน short-circuit, และไม่กลืน `PermissionError` ใน `run_install_context_plugin()`
- **ปรับเสถียรภาพ Installer, Verifier & Operations (`HIGH-03`, `HIGH-04`, `MED-02`..`MED-09`, `LOW-02`..`LOW-05`):** เพิ่ม `import Sequence` + `Optional[str]` ใน `install.py`, รวม `.gitignore` ใน upgrade rollback, เพิ่ม per-placeholder fallback พร้อม `encoding="utf-8"` ใน `_reapply_saved_placeholders_on_upgrade()`, เพิ่ม 6 Harness tools ใน `VALID_TOOLS`, เข้มงวดการตรวจ `hooks.json` แบบ active same-group + ข้าม code fence + link containment + ตัด YAML `#` comment ใน `verify_workflow.py`, ปรับ `_META_LANG_DOC_RE` ให้สมมาตรทั้ง `set-language`/`set-placeholders`/`scan_placeholders()`/`install.py`, ให้ `run_scan_project` บันทึกเฉพาะ `validated_placeholders` และเดินแบบ BFS, ตรวจ `setup_completed: false` ใน `SessionStart`, แก้ UTF-8 chunk boundary แบบ bytes ใน `_extract_latest_planner_usage()`, ใช้ word-boundary bug markers (`"unfixed"` ไม่แมตช์ `"fixed"`), เรียง `_find_latest_backup()` ตาม timestamp, escape link labels, สร้าง `context.json` ที่ขาดใน `run_set_language()`, เพิ่ม `sys.path` guard ใน `run_context_usage()`, และแก้ Windows drive casing + `readTailTextBounded` ใน `meter_core.mjs`
- **ชุดทดสอบ Regression (`47` Python tests + `5` Node tests):** ผ่านครบ 100% (`test_workflow_ops_and_hooks.py` `47/47` OK, `meter_core.test.mjs` `5/5` OK, `verify_workflow.py` `Exit 0`)

---

### [v1.14.2] — 2026-12-25 — เพิ่ม Parallel Guardrails 3 ข้อ, ขยายเพดาน `AGENTS.md` 10KB & ขันน็อตความปลอดภัยครบชุด

#### เพิ่มเติมและเปลี่ยนแปลง (Added & Changed)
- **Parallel Guardrails 3 ข้อ (`rules.md` §4 & `lead.md`):** ปล่อย AI เลือกใช้ Parallel Tool Calls vs Sub-agent เองตาม Triage โดยล็อกเฉพาะเส้นแดง 3 ข้อ: `(1)` `invoke_subagent` คู่ขนานไม่เกิน `3` ตัว/เทิร์น, `(2)` ห้ามแก้ไฟล์เดียวกัน/โมดูลผูกกันพร้อมกัน, และ `(3)` บังคับทำตามลำดับเมื่อมี Dependency หรือ Stateful Mutation (คง Role Separation)
- **ขยายเพดาน `AGENTS.md` (`8,000` -> `10,000` bytes):** ปรับ `AGENTS_MD_BYTE_BUDGET = 10000` ใน `verify_workflow.py` และซิงค์ครบทุกจุดใน `AGENTS.md`, `.agents/rules/`, `.agents/skills/`, `MANUAL_EN.md`, และ `MANUAL_TH.md` (ช่วงเป้าหมาย `4.5–9.5 KB`)

#### แก้ไขและขันน็อตความปลอดภัย (Fixed & Hardened)
- **ปิด Placeholder Injection ในไฟล์ `.py` & รองรับ Top-Level `await` (`workflow_ops.py`):** Escape ค่าก่อนแทนลงไฟล์ `.py` (`_escape_placeholder_for_file`) และตรวจ Syntax ด้วย `compile()` ก่อนเขียน (`_validate_python_syntax_if_py` พร้อม `ast.PyCF_ALLOW_TOP_LEVEL_AWAIT` สำหรับ `.agents/workflows/*.py`) รวมถึงกรอง Symlink/Junction ใน `_placeholder_target_files()`
- **อุดช่องโหว่ `PreToolUse`, Case-Insensitive Path & Fail-Closed (`workflow_hooks.py`):** ปิดช่องโหว่ `run_command` (`git.exe`, `& "git"`, `-C`/`-c`/`-p`/`-P`/`--attr-source`, `-bevil`/`-cevil`, `git reset HEAD --hard`, `git checkout .`, quoted git subcommands, `cmd /c`/`$(...)` `git branch` wrappers, `Push-Location`/piped `artifacts/` delete และ shell แก้/ลบ `hooks.json`); เพิ่ม `.casefold()` บน Windows/macOS, ตรวจ Windows NTFS Junction บนโฟลเดอร์ Backup, บังคับ `sha256` และคืน `deny` แบบ Fail-Closed เมื่อ `FORBIDDEN_COMMAND_PATTERNS` มี `re.error` หรือเกิด Exception
- **ความปลอดภัย NTFS Junction, Prune & `install.py --force` (`workflow_ops.py`, `install.py`, `verify_workflow.py`):** ใช้ `lstat()` กันแครชจาก Broken Symlink, จำกัด `run_prune` เฉพาะโฟลเดอร์ Backup ที่มี Timestamp/`manifest.json`, เพิ่มการตรวจ Windows Reparse Point (Python 3.10–3.11), เพิ่ม Preflight + Automatic Rollback ให้ `install.py --force`, ป้องกันการรันสคริปต์อัตโนมัติจาก custom `--url` ที่ไม่มี `--sha256` (`--allow-unverified-scripts`), และกันแครชจาก null byte/invalid link ใน `verify_workflow.py`
- **ชุดทดสอบ Regression (`test_workflow_ops_and_hooks.py` — `46` เคส):** เพิ่มชุดทดสอบครอบคลุม `.py` escaping, `project_fanout.py` top-level `await`, safe prune, `PreToolUse` bypasses, casefold protection, fail-closed regex/null-byte/no-SHA และการบล็อก custom-URL `--upgrade`

---

### [v1.14.1] — 2026-12-25 — อัปเดตแผนภาพ Flowchart EN/TH แบบ Hub-and-Spoke, อนุญาต Session `scratch/` & ตัวตรวจลืม `ask_question`

#### เพิ่มเติมและเปลี่ยนแปลง (Added & Changed)
- **แผนภาพ Flowchart EN ฉบับปรับปรุง & TH ฉบับใหม่ (`.github/assets/workflow-flowchart-en.jpg`, `.github/assets/workflow-flowchart-th.jpg`, `README.md`):** ออกแบบแผนภาพอังกฤษใหม่ (`2688×1512`) แบบ Hub-and-Spoke รอบ `@lead` (รวม Dynamic Routing, `Tier 0`, ค่าเริ่มต้น Swarm `gemini-first`, Auto Presets, แถบ Context 4 ระดับสี และ `QA Verdict & Retry Gate`), เพิ่มแผนภาพภาษาไทย (`workflow-flowchart-th.jpg`), และอัปเดตลิงก์ส่วนภาษาไทยใน `README.md`
- **อนุญาตเขียนใต้ `<artifactDirectoryPath>/scratch/` ใน `PreToolUse` (`workflow_hooks.py`):** เพิ่ม `_is_session_scratch_path()` แบบ Fail-Closed ให้ `edit_file`/`write_file` เขียนเฉพาะใต้ `scratch/` ของเซสชันนั้นเมื่อ payload ส่ง `artifactDirectoryPath` มา (ยังบล็อกพาธนอก repo อื่นและ path traversal ทั้งหมด)
- **ตัวตรวจลืมแนบ `ask_question` & กฎ Pre-Send Self-Check (`workflow_hooks.py`, `agents-and-handoff.md`):** เพิ่ม `_detect_missing_ask_question()` ใน `post-invocation` (Debounce ตาม `step_index`) แจ้งเตือนทันทีเมื่อข้อความชวนคลิกเลือกโดยไม่มี `ask_question` tool call พร้อมกฎตรวจสอบก่อนส่ง 1 บรรทัด
- **ชุดทดสอบ Regression (`test_workflow_ops_and_hooks.py` — `45` เคส):** เพิ่มเคสทดสอบการกักบริเวณ `scratch/` และการตรวจจับ/Debounce กรณีลืมแนบ `ask_question`

---

### [v1.14.0] — 2026-12-25 — เมนูคลิกแนะนำการกรอก Placeholder หลังอัปเกรด (`--upgrade`), จำค่า Re-apply อัตโนมัติ & อุดบั๊ก JSON-Escape

#### เพิ่มเติม (Added)
- **เมนูคลิกแนะนำการกรอก Placeholder หลังอัปเกรด (`workflow_hooks.py`, `agents-and-handoff.md`, `lead.md`, โปรไฟล์ทั้ง `4` ชุด, `README.md`, `QUICK_GUIDE_*.md`, `MANUAL_*.md`):** หลังรัน `install.py --upgrade` หากยังมี `{{PLACEHOLDER}}` ที่ใช้งานจริงค้างอยู่ ระบบจะบันทึก `post_upgrade_placeholders_pending` + `post_upgrade_version` ลง `.agents/ck/context.json` เพื่อให้ฮุค `SessionStart` (`[Post-Upgrade Placeholder Guide]`) สั่ง `@lead` เปิดเมนูคลิก `ask_question` แนะนำการกรอกค่าทันที (`scan-project --apply` / กรอกทีละขั้นผ่าน `set-placeholders` / ดูคู่มือ `check-placeholders --guide` / ข้ามและปิดแจ้งเตือนด้วย `--dismiss-upgrade-notice`) โดยไม่ชนกับ First-Time Setup Wizard
- **คำสั่งดูคู่มือและเติม Placeholder แบบปลอดภัย (`workflow_ops.py` & `workflow-ops/SKILL.md`):** เพิ่ม `PLACEHOLDER_GUIDE` (`30` รายการพร้อมหมวดหมู่ คำอธิบาย และตัวอย่าง), แฟล็ก `check-placeholders --guide [--active-only] [--json]`, และคำสั่ง `set-placeholders --set KEY=VALUE [...] [--dismiss-upgrade-notice]` (พร้อม Pre-Action Backup, ตรวจกัน Secret/Drive Letter/Brace, Escape ค่าในไฟล์ `.json`, และจำค่าไว้ใน `placeholder_values` แบบคีย์ไร้ปีกกาภายใต้ `PERSISTENT_CONTEXT_KEYS`)
- **Re-apply ค่า Placeholder ที่เคยบันทึกไว้อัตโนมัติระหว่างอัปเกรด (`install.py`):** โหมด `--upgrade` จะตรวจสอบและนำ `placeholder_values` จาก `.agents/ck/context.json` กลับมาเติมลงเทมเพลต `.agents/` รุ่นใหม่ให้อัตโนมัติก่อนตรวจหาช่องที่ยังค้าง
- **ชุดทดสอบ Regression (`test_workflow_ops_and_hooks.py` — `43` เคส):** เพิ่มเคสทดสอบ Re-apply หลังอัปเกรด, `SessionStart` guide, การคงสถานะข้าม `log-turn`, `--dismiss-upgrade-notice`, การบล็อก Secret/Drive Letter, การ Escape JSON ที่มีเครื่องหมายคำพูด/Backslash, และการไม่ชน First-Time Setup Wizard

#### แก้ไขและขันน็อตความปลอดภัย (Fixed & Hardened)
- **JSON-Escape และสำรอง `context.json` ใน `scan-project --apply` (`workflow_ops.py`):** Escape ค่าก่อนแทนลงไฟล์ `.json` เพื่อป้องกันไฟล์ `.agents/ck/context.json` เสียหายเมื่อชื่อโปรเจกต์มี `"` หรือ `\` และรวม `context.json` เข้า Pre-Action Backup ทุกครั้งที่มีการบันทึก `placeholder_values`
- **ดัก Windows NTFS Junction ใน `SessionStart` (`workflow_hooks.py`):** เพิ่ม `_is_link_or_junction()` ให้ `_find_remaining_active_placeholders()` ข้ามทั้ง Symlink และ Windows NTFS Junction สอดคล้องกับ `install.py`

---

### [v1.13.4] — 2026-12-25 — โหมดอัปเกรดอย่างปลอดภัย (`install.py --upgrade`), เกราะป้องกันความปลอดภัย & คู่มือวิธีอัปเกรด

#### เพิ่มเติม (Added)
- **โหมดอัปเกรดอย่างปลอดภัยไม่ทำข้อมูลเดิมหาย (`install.py --upgrade`):** เพิ่มแฟล็ก `--upgrade` (แยกชัดเจนจาก `--force`) สำหรับอัปเดตสคริปต์ กฎ ฮุค เทมเพลต `version.json`, `QUICK_GUIDE_*.md`, และ `MANUAL_*.md` โดยคง `.agents/ck/`, `artifacts/`, `AGENTS.md` เดิมของผู้ใช้ *(ซิงค์หรือแทรกแถบเวอร์ชัน `vX.Y.Z` อัตโนมัติรองรับตั้งแต่รุ่นเก่า `v1.0.0–v1.8.x` พร้อมล้าง UTF-8 BOM)*, `project-tasks/SKILL.md`, กฎ/เอเจนต์/สกิลที่เพิ่มเอง, ค่า `alert-stop-gate`, และสืบทอด `FORBIDDEN_COMMAND_PATTERNS` / `CUSTOM_PROTECTED_PREFIXES` จาก `workflow_hooks.py` เดิมด้วย `ast.parse()` แบบปลอดภัย (พร้อมแจ้งเตือนเมื่อพบกฎแบบ non-literal) และ Re-apply ภาษา โปรไฟล์ และ `protected_prefixes` ที่ผ่านการตรวจสอบจาก `.agents/ck/context.json` ให้อัตโนมัติ (ส่ง `--no-backup` เพื่อไม่สร้าง Backup ซ้ำ)
- **คู่มือและลิงก์วิธีอัปเกรด (`README.md`, `QUICK_GUIDE_EN.md`, `QUICK_GUIDE_TH.md`, `MANUAL_EN.md`, `MANUAL_TH.md`):** เพิ่มบรรทัดลิงก์ **Upgrade / วิธีอัปเกรด** ไว้ใต้ **Installation / วิธีติดตั้ง** และลิงก์ข้ามในส่วนติดตั้งทั้ง EN/TH พร้อมข้อความสำหรับวางในแชต Antigravity และคำสั่ง Terminal บรรทัดเดียว (`python - --upgrade` / `python3 - --upgrade`)
- **ชุดทดสอบ End-to-End และ Security Regression (`test_workflow_ops_and_hooks.py` — `41` เคส):** เพิ่มการทดสอบโหมด `--upgrade`, ความเข้ากันได้กับ `workflow_ops.py rollback` (`SHA-256`), การสืบทอดกฎใน `workflow_hooks.py`, การอัปเกรด `AGENTS.md` รุ่นเก่าที่มี BOM, การทนทานต่อ `protected_prefixes` ที่ผิดรูปแบบ, การกัน ZIP เสีย/โฟลเดอร์ชนชื่อไฟล์/รากดิสก์, การดัก symlink/junction และ Auto-Rollback เมื่อแครชกลางคัน

#### ความปลอดภัยและการป้องกันความเสียหาย (Security & Hardening)
- **Pre-Flight กัน Symlink / Windows NTFS Junction & Auto-Rollback (`install.py`):** ตรวจความถูกต้องของ ZIP ก่อนแตะดิสก์, ปฏิเสธการติดตั้งลงรากดิสก์ (`/` หรือ `C:\`), ดักทั้ง symlink และ Windows NTFS Junction (`_is_link_or_junction()`) ครอบคลุม `backup/`, `.gitignore`, `artifacts/`, และทุกชั้นใน `.agents/`, ปฏิเสธไฟล์ชนโฟลเดอร์ก่อนสร้าง Backup, สำรองแบบ `SHA-256` ลง `backup/<เวลา>_workflow_upgrade/` ที่ใช้ร่วมกับ `workflow_ops.py rollback` และ `prune` ได้ 100%, และย้อนกลับอัตโนมัติหากเกิดข้อผิดพลาดระหว่างอัปเดตไฟล์ `.gitignore` หรือ `hooks.json`

---

### [v1.13.3] — 2026-12-25 — คู่มือฉบับย่อ 3 นาทีสำหรับคนทั่วไป & แก้ชื่อปลั๊กอินเป็น `Context Memory Usage`

#### เพิ่มเติม (Added)
- **คู่มือฉบับย่อ 3 นาทีสำหรับผู้ใช้ทั่วไป ([QUICK_GUIDE_TH.md](./manual/QUICK_GUIDE_TH.md) และ [QUICK_GUIDE_EN.md](./manual/QUICK_GUIDE_EN.md)):** สกัดและย่อคู่มือฉบับเต็ม (`491` บรรทัด) ลงเหลือ `112` บรรทัดต่อภาษา ตัดศัพท์เทคนิคที่เข้าใจยากออก ครอบคลุมการเริ่มต้นใน 3 ขั้นตอน, วงจรทำงานปลอดภัย 4 ขั้น, 7 คำสั่งลัดที่ใช้จริง 90%, ทีมผู้ช่วย 5 บทบาท, สัญญาณไฟจราจรความจำแชต 4 สี และ FAQ ภาษาคน พร้อมลิงก์นำทางจาก `README.md`, `MANUAL_EN.md`, และ `MANUAL_TH.md`
- **ซิงค์ตัวติดตั้งและระบบตรวจจับโปรเจกต์เดิม (`install.py`, `workflow_ops.py`, `workflow_hooks.py`, `test_workflow_ops_and_hooks.py`):** เพิ่ม `QUICK_GUIDE_EN.md` และ `QUICK_GUIDE_TH.md` ลงใน `WORKFLOW_ITEMS` / `PROTECTED_EXISTING`, `WORKFLOW_OWNED_TOP_FILES`, `EXISTING_PROJECT_IGNORED_FILES` และชุดทดสอบเพื่อให้โปรเจกต์ปลายทางได้รับคู่มือฉบับย่อทันทีโดยไม่เกิด false-positive ตอนตรวจจับโปรเจกต์เดิม

#### แก้ไข (Fixed)
- **แก้ชื่อปลั๊กอินให้ถูกต้อง (`Context Memory Usage`):** เปลี่ยนชื่อปลั๊กอิน ป้ายหน้าจอ Sidecar, manifest, สคริปต์ฮุค/CLI, กฎ, สกิล และเอกสารใช้งานจริงทั้งหมดจาก `"Memory Context Usage"` / `"Memory Context"` เป็น **`"Context Memory Usage"`** / **`"Context Memory"`** (คงรหัสปลั๊กอิน `context-meter` และ URL `sidecar://context-meter/context_bar/` เดิมเพื่อไม่ให้เกิด Breaking Change)

---

### [v1.13.2] — 2026-12-24 — แก้บั๊กชุดทดสอบ `workflow_unittest` ใน `workflow_ops.py inspect --mode quick` บนโปรเจกต์ที่ติดตั้งผ่าน `install.py`

#### แก้ไข (Fixed)
- **แก้ชุดทดสอบที่อ้างอิง `install.py` ล้มเหลวในโปรเจกต์ปลายทาง (`test_workflow_ops_and_hooks.py`):** โปรเจกต์ที่ติดตั้งผ่าน `install.py` จะไม่คัดลอกไฟล์ `install.py` ไปด้วยตามการออกแบบ ทำให้คำสั่ง `workflow_ops.py inspect --mode quick` ตก `3` จุดด้วย `ModuleNotFoundError: No module named 'install'` จึงเพิ่ม `_has_workflow_installer()` (ตรวจทั้งการมีไฟล์และลายเซ็นตัวติดตั้งโดยไม่ `import` เพื่อกันชนกับ `install.py` ของโปรเจกต์ผู้ใช้เอง), ใส่ `@unittest.skipUnless(_has_workflow_installer(), ...)` ครอบ `TestAutoInstaller` และแยกการตรวจ `_HttpsOnlyRedirectHandler` ออกจาก `test_v192_security_hardening_regressions` เป็น `test_v192_installer_https_only_redirect_regression` เพื่อให้การตรวจ Security อื่นๆ ยังรันครบ 100% ในโปรเจกต์ปลายทาง
- **จำกัดขอบเขตการคัดลอกในเทสต์ `setup` (`test_workflow_ops_and_hooks.py`):** ปรับ `test_setup_deploys_all_four_profiles_and_passes_verify_workflow` ให้คัดลอกเฉพาะ `5` รายการของเวิร์กโฟลว์ (`AGENTS.md`, `MANUAL_EN.md`, `MANUAL_TH.md`, `.agents`, `artifacts`) แทนการคัดลอกทั้งโฟลเดอร์โปรเจกต์ผู้ใช้ (ป้องกันการคัดลอก `node_modules/` หรือ `.venv/` ซ้ำ 4 รอบ)
- **เพิ่ม Regression Test จำลองติดตั้งลงโปรเจกต์ปลายทางจริง (`test_workflow_ops_and_hooks.py` — `39` เคส):** เพิ่ม `test_installed_target_project_inspect_quick_passes_without_install_py` จำลองติดตั้ง `WORKFLOW_ITEMS` ลงโปรเจกต์ที่ไม่มี `install.py` แล้วยืนยันว่า `workflow_ops.py inspect --mode quick --json` คืนค่า `Exit 0` (`PASS`, `OK (skipped=4)`) ขณะที่ใน Template Repo รันครบ `39/39` โดย `0` skipped

---

### [v1.13.1] — 2026-12-24 — กรองเอกสารของตัว Starter Kit ในระบบตรวจจับโปรเจกต์เดิม (`workflow_hooks.py` & `workflow_ops.py`)

#### แก้ไข (Fixed)
- **แก้การตรวจจับเท็จในตัว Starter Repo เอง (`workflow_hooks.py`, `workflow_ops.py`, `test_workflow_ops_and_hooks.py`):** เพิ่มตัวตรวจลายเซ็นหัวไฟล์แบบจำกัดขนาด (`_is_starter_kit_doc()`, อ่านสูงสุด `1,024` ไบต์) เพื่อไม่ให้ `SessionStart` (`[Existing Project Detected]`) และ `workflow_ops.py scan-project` นับไฟล์ `README.md`, `CHANGELOG.md`, `CONTRIBUTING.md` ของชุดคิทเองว่าเป็นโปรเจกต์เดิม ขณะที่ยังคงตรวจจับโปรเจกต์จริงที่มี `README.md` ของผู้ใช้ได้แม่นยำตามปกติ พร้อมเพิ่มเคสทดสอบยืนยัน (รวม `37` เคส)

---

### [v1.13.0] — 2026-12-24 — กั้น Tier 2 Swarm Pool ใต้ `auto_swarm`, เงื่อนไขกระตุ้น Swarm แบบกำหนดเอง และเครื่องมือสแกนโปรเจกต์เดิม (`scan-project`)

#### เพิ่มเติม (Added)
- **เงื่อนไขกระตุ้น Tier 2 Auto-Swarm แบบกำหนดเอง (`workflow_ops.py`, `workflow_hooks.py`, `agents-and-handoff.md`, `rules.md`, สกิล `plan-and-build`/`workflow-ops`, `@lead`, โปรไฟล์ทั้ง `4` แบบ, `AGENTS.md`, `install.py`):** เพิ่ม `SWARM_TRIGGER_PRESETS` (`standard`: `>= 11` ไฟล์ หรือ `>= 2` สายงาน, `conservative`: `>= 20` หรือ `>= 3`, `aggressive`: `>= 6` หรือ `>= 2`), แฟล็กรายตัว (`--swarm-trigger`, `--swarm-min-files`, `--swarm-min-streams`, `--swarm-min-quota`) และฟังก์ชัน `should_trigger_swarm()` บันทึกถาวรใน `swarm_criteria` ของ `.agents/ck/context.json` พร้อมซิงค์เกณฑ์ตรงกันครบทั้ง `4` โปรไฟล์
- **เครื่องมือสแกนโปรเจกต์เดิมอัตโนมัติ (`workflow_ops.py scan-project [--apply] [--json]` และ `SessionStart` Auto-Detection):** เพิ่มสแกนเนอร์ Python 3.10+ (Stdlib ล้วน) สำหรับตรวจจับ Tech Stack, โฟลเดอร์โค้ด, คำสั่ง Test/Lint และโครงสร้างเดิมของโปรเจกต์ (พรีวิวแบบปลอดภัยเป็นค่าเริ่มต้น และกรอกค่า Placeholder พร้อม Pre-Action Backup เมื่อระบุ `--apply`) โดย `SessionStart` จะตรวจจับและแจ้ง `[Existing Project Detected]` ให้อัตโนมัติ
- **ชุดทดสอบเพิ่มเติม (`test_workflow_ops_and_hooks.py` — `36` เคส):** เพิ่มการทดสอบกั้น `swarm_pool`/`swarm_criteria`, เกณฑ์ `should_trigger_swarm()` และการทำงานของ `scan-project` + `SessionStart` detection

#### เปลี่ยนแปลง (Changed)
- **กั้นการถามและบันทึก Tier 2 Swarm Pool / Criteria ไว้เฉพาะเมื่อเปิด `auto_swarm=true`:** ทั้ง `workflow_ops.py setup`, `workflow_hooks.py` (`SessionStart`), `@lead` และ Setup Wizard วันแรกจะไม่ถาม ไม่บันทึก และไม่แสดงคอนฟิก Swarm เมื่อ `auto_swarm=false` เพื่อความกระชับในโปรไฟล์ `minimal`/`balanced` พร้อมอัปเดต `MANUAL_EN.md`, `MANUAL_TH.md` และ `README.md` ครบถ้วน

---

### [v1.12.0] — 2026-12-24 — ตัวเลือก Tier 2 Auto-Swarm Model Pool (`3` โหมด: `gemini-first` / `claude-first` / `gemini-only`)

#### เพิ่มเติม (Added)
- **ตัวเลือกพูลโมเดลสำหรับ Tier 2 Auto-Swarm (`workflow_ops.py`, `workflow_hooks.py`, `agents-and-handoff.md`, `rules.md`, สกิล `plan-and-build`/`workflow-ops`, `@lead`, โปรไฟล์ทั้ง `4` แบบ, `install.py`, `AGENTS.md`):** เพิ่ม `--swarm-pool <gemini-first|claude-first|gemini-only>` ใน `workflow_ops.py setup` และ Initial Setup Wizard (บันทึกถาวรใน `.agents/ck/context.json` ข้ามรอบ `log-turn`/`handoff`/`setup` และส่งสถานะเข้า `SessionStart` ทุกเซสชัน):
  - **`gemini-first` *(ค่าเริ่มต้น)*:** ใช้ **`Gemini Models`** (`Gemini Neon` + `Gemini Helium`) จนหมด `0%` ก่อน แล้วจึงสลับไป **`Claude Models`** เป็นพูลสำรอง
  - **`claude-first`:** ใช้ **`Claude Models`** จนหมด `0%` ก่อน แล้วจึงสลับไป **`Gemini Models`** เป็นพูลสำรอง
  - **`gemini-only`:** **ไม่ใช้ `Claude Models` โดยเด็ดขาด** — ใช้เฉพาะ **`Gemini Models`** เท่านั้น
- **อัปเดตคู่มือ, README และชุดทดสอบ (`MANUAL_EN.md`, `MANUAL_TH.md`, `README.md`, `test_workflow_ops_and_hooks.py`):** อัปเดตตารางโมเดล Tier 2 Swarm, คำสั่งตั้งค่า และเพิ่มเคสทดสอบครบทั้ง `3` โหมด, การคงค่า, คำกำกับ `Do NOT use Claude models` ใน `SessionStart` และการปฏิเสธค่าไม่ถูกต้อง

---

### [v1.11.0] — 2026-12-24 — ตัวเลือกเปิด/ปิดระบบ "Auto" ใน Initial Setup Wizard, คำแนะนำตามกลุ่มผู้ใช้ และอัปเกรด GitHub Actions รองรับ Node.js 24

#### เพิ่มเติม (Added)
- **ตัวเลือกเปิด/ปิดระบบ "Auto" ทั้ง `5` ระบบใน Initial Setup Wizard (`workflow_ops.py`, `workflow_hooks.py`, `agents-and-handoff.md`, สกิล `plan-and-build`/`auto-boost`/`auto-learn`/`verify-and-debug`/`workflow-ops`, `@lead`, โปรไฟล์ทั้ง `4` แบบ, `install.py`):** ขยายเมนูตั้งค่าวันแรกเป็น `4` คำถามให้เลือกเปิด/ปิดระบบอัตโนมัติที่อาจดู Over-engineering ในงานทั่วไปได้แก่ `auto_swarm`, `auto_boost`, `auto_learn`, `auto_fix`, และ `auto_sibling_recheck` ผ่าน `--auto-preset <minimal|balanced|full>` หรือแฟล็กรายตัว `--auto-* on|off` บันทึกถาวรใน `.agents/ck/context.json`, ส่งสถานะเข้า `SessionStart` ทุกเซสชัน และบังคับใช้จริงใน `workflow_ops.py diff` โดยคงเกราะความปลอดภัยแกนหลักไว้เสมอและยังสั่งคำสั่งด้วยมือได้ตลอดเวลา
- **ตารางคำแนะนำตามประเภทผู้ใช้ `4` กลุ่ม (`MANUAL_EN.md`, `MANUAL_TH.md`, `README.md`, `agents-and-handoff.md`):** แนะนำ **`minimal`** (มือใหม่/งานสั้น/ประหยัดโควตา), **`balanced`** *(แนะนำสำหรับงานทั่วไป: เปิดเฉพาะ `auto_boost` + `auto_fix`)*, **`full`** (โปรเจกต์ใหญ่ `>= 11` ไฟล์/ทีม), และ **`custom`** (งานคุมเข้มที่ปิด `auto_fix`/`auto_swarm`)
- **ชุดทดสอบเพิ่มเติม (`test_workflow_ops_and_hooks.py` — `35` เคส):** เพิ่ม `test_setup_auto_feature_presets_overrides_persistence_and_session_start` และตรวจการปิด `[SiblingRecheck]` ใน `run_diff()`

#### เปลี่ยนแปลง (Changed)
- **อัปเกรด GitHub Actions รองรับ Node.js 24 (`.github/workflows/ci.yml`, `.github/workflows/release.yml`, `7e3ba43`):** อัปเกรด `actions/checkout` และ `actions/setup-python` เป็น `@v6` ล้างคำเตือน Node.js 20 deprecation ออกทั้งหมด

---

### [v1.10.0] — 2026-12-24 — ทางเลือก Optional Similar Root-Cause / Sibling Re-check, กฎการตั้งหมายเลขเวอร์ชัน, ซิงค์ครบ 4 โปรไฟล์ และภาพประกอบ README

#### เพิ่มเติม (Added)
- **ทางเลือก Optional Similar Root-Cause / Sibling Re-check (`plan-and-build`, `verify-and-debug`, `@lead`, `@verifier`, โปรไฟล์ทั้ง `4` แบบ, `MANUAL_EN/TH`, `README.md`):** ก่อนปิดงานที่ซับซ้อนหรือแก้ไขไฟล์จริง `>= 11` ไฟล์ (ไม่นับ `artifacts/`/`.agents/ck/`) ตัว `@lead` จะเปิดเมนูคลิก `ask_question` เสนอทางเลือกให้สแกนหาปัญหาแนวเดียวกันในจุดอื่นนอก Diff แบบอ่านอย่างเดียว (แยกรายงานเป็น `Sibling Risks` และต้องขอ `/approve` ใหม่ก่อนแก้จุดนอก Scope)
- **ตัวนับแจ้งเตือน `[SiblingRecheck]` อัตโนมัติใน `workflow_ops.py diff` (+ Unit Tests):** เพิ่ม `should_suggest_sibling_recheck()` พิมพ์คำเตือน `[SiblingRecheck]` ทาง `stderr` เมื่อมีไฟล์จริงเปลี่ยนครบ `>= 11` ไฟล์ โดยไม่ปนเปื้อนเนื้อหา `.diff` และยังคงนับเตือนแม้ตั้งค่า `save_diff=false`
- **กฎการตั้งหมายเลขเวอร์ชัน (`.agents/rules/commands-and-tools.md` §4 & `plan-and-build/SKILL.md` §5):** กำหนดมาตรฐานการขยับเลขรุ่น (`Z` Patch สำหรับแก้ย่อยไม่กระทบฟังก์ชัน, `Y` Minor สำหรับเพิ่มฟีเจอร์ใหม่หรือแก้บั๊กวิกฤต, `X` Major สำหรับ Breaking Change) พร้อม Zero-Drift ทุกไฟล์
- **ภาพประกอบ README (`.github/assets/` & `README.md`, `36fa709`):** เพิ่มแผนภาพขั้นตอนการทำงานตั้งแต่ต้นจนจบ (`workflow-flowchart-en.jpg`) และภาพตัวอย่างปลั๊กอิน Memory Context Usage & Quota (`memory-context-usage.jpg`)

#### แก้ไข (Fixed)
- **ความสอดคล้องของเทมเพลตโปรไฟล์ทั้ง `4` แบบ (`.agents/templates/profiles/{coding,all-in-one,docs-data,visual-video}.json`):** ซิงค์ `coding.json` ตรงไฟล์จริงครบ `7/7` และเติมกฎ `Never Inherit a Pass Across Changes`, `Behavior > Performance > Size` (`all-in-one`), และ `Anti-Reward Hacking` ในโปรไฟล์อื่นให้สมมาตรกัน

---

### [v1.9.2] — 2026-12-23 — ยกระดับความปลอดภัยและแก้บั๊กซ่อนเร้นครบ 8 รายการ (`#1`–`#8`)

#### แก้ไข (Fixed)
- **ป้องกันลบโฟลเดอร์ผิดและตรวจ Symlink ก่อน `.resolve()` (`workflow_ops.py`):** แก้ `run_install_context_plugin()` ให้ตรวจ `is_symlink()` ก่อน `.resolve()`, บล็อกปลายทางที่เป็น root/home/repo หรือไฟล์ปกติ และปฏิเสธการลบโฟลเดอร์ที่ไม่ว่างเว้นแต่มี `plugin.json` ของ `context-meter` เดิม
- **ยกระดับความปลอดภัย `run_diff()`, `run_backup()`, `run_setup()` และ `run_log_turn()` (`workflow_ops.py`):** กัก `backup_dir` และตรวจทุก `rel_path` ใน `manifest.json` ของ `run_diff()` ป้องกันอ่านไฟล์นอกโปรเจกต์; ปฏิเสธโฟลเดอร์/symlink ใน `run_backup()` และ `run_setup()`; ตรวจ `conversation_id` และใช้วันที่ UTC ให้ตรงกันใน `run_log_turn()`
- **ป้องกัน Symlink, HTTPS Redirect Downgrade และรองรับ `py -3` บน Windows (`install.py`):** บล็อก symlink ระหว่าง merge `artifacts/` และ `.gitignore`; บังคับ HTTPS ตลอดห่วงโซ่ redirect; ปรับ `hooks.json` เป็น `py -3` อัตโนมัติบน Windows ที่ไม่มี `python`
- **อุดช่องหลุด `PreToolUse` (`&` เดี่ยว) และอ่าน `transcript.jsonl` แบบจำกัดขอบเขต (`workflow_hooks.py`, `meter_core.mjs`):** แยกคำสั่งด้วย `&` เดี่ยวของ `cmd.exe` และรองรับ `Set-Location -Path` / พาธมีช่องว่าง; เปลี่ยน Sidecar และ Hook เป็นการอ่าน tail chunk แบบจำกัดเพดาน (`256 KB` → สูงสุด `4 MB`) กันค้าง/กิน RAM ในแชตยาว พร้อมเพิ่มพาธค้นหา `agy` บน macOS/Linux
- **ขยายการตรวจของ Verifier และ GitHub CI (`verify_workflow.py`, `ci.yml`, `release.yml`):** รองรับลิงก์ `sidecar://`, ตรวจ BOM/hardcoded path ในไฟล์โค้ดปลั๊กอิน, เพิ่ม `node --test` ใน `ci.yml`/`release.yml`, และตรวจรูปแบบแท็ก `vX.Y.Z` ใน `release.yml`

---

### [v1.9.1] — 2026-12-23 — แก้ไขปัญหา Windows `cp1252` Console Encoding สำหรับคำสั่ง `context-usage`

#### แก้ไข (Fixed)
- **การพิมพ์ผลลัพธ์อย่างปลอดภัยต่อ Encoding (`workflow_ops.py`):** เพิ่ม `_safe_print()` ใน `run_context_usage()` เพื่อป้องกัน `UnicodeEncodeError` เมื่อเรียกฟังก์ชันตรงภายใต้ stdout แบบ `cp1252` ของ Windows (รวมถึง `windows-latest` GitHub Actions CI) โดยยังคงแสดง emoji และแถบสีเต็มรูปแบบบนเทอร์มินัล UTF-8

---

### [v1.9.0] — 2026-12-23 — แถบ Memory Context Usage 4 ระดับสี, ปลั๊กอินแผงข้างกราฟวงกลม Context & Quota และข้อมูลเวอร์ชันมาตรฐาน (`.agents/version.json`)

#### เพิ่มเติม (Added)
- **ฮุคและคำสั่ง CLI วัด Memory Context Usage 4 ระดับสี (`workflow_hooks.py`, `hooks.json`, `workflow_ops.py`):** เพิ่มฮุค `PreInvocation`/`PostInvocation` (`context-usage-meter`) อ่านค่า Token จริง (`input_tokens + cache_read_tokens`) จาก `transcript.jsonl` แยกเกณฑ์ 4 สี (`🟢 เขียว <45% & <450K`, `🟡 เหลือง ≥450K หรือ ≥45%` เตือนเข้าใกล้ระดับส้ม, `🟠 ส้ม ≥60%`, `🔴 แดง ≥80%`) แสดงแถบในแชตผ่าน `metadata.user_markdown` โดยไม่กิน Token โมเดล พร้อม Debounce ใน `scratch/.context_meter_state.json`, ป้องกันแครช `cp1252` บน Windows ด้วย ASCII JSON stdout, และเพิ่มคำสั่ง `workflow_ops.py context-usage [--conversation-id "<id>"] [--json]`
- **ปลั๊กอินแผงข้างกราฟวงกลม Context & Quota (`.agents/templates/plugins/context-meter/` และ `workflow_ops.py install-context-plugin`):** แพ็ก Sidecar Web UI สำหรับ `aux_pane` แบบพอดีหน้าจอ `100vh` ไม่มี Scrollbar แสดงวงแหวน Memory Context (พร้อมขีดเกณฑ์ 45%/60%/80%, ป้ายสถานะมุมขวาบน และยอด `In`/`Cache`/`Out`/โมเดล) คู่กับวงแหวน Quota Usage 2×2 (Gemini และ Claude & GPT ทั้ง Weekly/5h พร้อมนับถอยหลังรีเซ็ตจากคำสั่งทางการ `agy usage --json`, `Cache-Control: no-store` และชุดทดสอบ Node) ติดตั้งระดับ Global ได้ในคำสั่งเดียวด้วย `python .agents/scripts/workflow_ops.py install-context-plugin`
- **ข้อมูลชื่อและเวอร์ชันศูนย์กลางพร้อมตรวจ Zero-Drift (`.agents/version.json`, `AGENTS.md`, `verify_workflow.py`, `workflow_ops.py`, `release.yml`):** เพิ่ม `.agents/version.json`, ป้ายชื่อและเวอร์ชันที่บรรทัดหัวของ `AGENTS.md`, คำสั่ง `workflow_ops.py version [--json]`, แนบ metadata รุ่นในผล `inspect`, และตรวจความตรงกันอัตโนมัติระหว่าง `.agents/version.json` ↔ `AGENTS.md` ↔ `install.py` (`REPO_VERSION`) ↔ Git Tag ใน `release.yml`

---

### [v1.8.0] — 2026-12-23 — ย่อ `AGENTS.md` (-57%), ระบบ Task Following, เกราะ AI Safety 9 ด้าน และยกระดับความปลอดภัยครบ Issues #1–#11

#### เพิ่มเติม (Added)
- **ระบบติดตามงานข้ามเซสชัน (`workflow_ops.py task` & `SessionStart`):** เพิ่มคำสั่ง `workflow_ops.py task <add|update|list|done>` บันทึกสถานะ เปอร์เซ็นต์ความคืบหน้า ตัวติดขัด และขั้นถัดไปลง `.agents/ck/tasks.json` พร้อมให้ฮุค `SessionStart` แจ้งงานค้าง (`in_progress`/`blocked`) อัตโนมัติ ทำงานร่วมกับ `update_steps`/`update_focus` ของ Antigravity Harness โดยไม่ซ้ำซ้อน
- **เกราะป้องกันความเสี่ยง AI ครบ `9` ด้าน (`.agents/rules/ai-safety-guardrails.md`):** เพิ่มตารางป้องกัน Hallucinations, Harmful Bias, Data Leakage, Prompt Injection (ถือข้อมูลภายนอกเป็น Data ไม่ใช่ Instructions), Data Poisoning, Model Drift, Over-Reliance, Excessive Agency และ Resource Overuse โดยแยกชัดระหว่างสิ่งที่บังคับด้วย Hook/Code กับกฎ Prompt
- **เวิร์กโฟลว์ตรวจและสร้าง SHA-256 Checksums อัตโนมัติเมื่อออก Release (`.github/workflows/release.yml`):** ทำงานเมื่อ push แท็ก `v*` เพื่อยืนยันว่า `REPO_VERSION` ใน `install.py` ตรงกับแท็กรุ่น, รัน `verify_workflow.py` + Unit Tests, และสร้างไฟล์ ZIP + `SHA256SUMS.txt` แนบกับ GitHub Release อัตโนมัติ

#### เปลี่ยนแปลง (Changed)
- **ย่อ `AGENTS.md` (`14,063 B` -> `<= 6,500 B`, ลดลงกว่า `55%`):** ลดเพดาน `AGENTS_MD_BYTE_BUDGET` ใน `verify_workflow.py` จาก `24,000` เหลือ `8,000` bytes โดยย้ายสารบัญ `5` Agents, `6` Skills, Directory Map, Triage และ Default Tech Stacks ไปไว้ใน `.agents/rules/rules.md` (โหลดเฉพาะเมื่อต้องใช้) โดยคง Placeholder `{{...}}` และการทำงานของโปรไฟล์ทั้ง `4` แบบครบ 100%
- **อัปเกรด `auto-learn` (`.agents/skills/auto-learn/SKILL.md`):** รองรับครบ `3` โหมด (`Test/Linter`, `Rule Draft`, และ `New Skill Scaffold` พร้อมผูก Agent YAML กัน `orphan_skills`) ตรวจ Zero-Redundancy กับไฟล์เดิมและ Harness และบังคับขอ `/approve` ผ่าน `ask_question` ทุกครั้ง

#### แก้ไขบั๊กและยกระดับความปลอดภัย (Fixed — Issues #1–#11)
- **ความปลอดภัยตัวติดตั้งและตรึงรุ่น Release (`install.py` — `#1`, `#8`):** เปลี่ยนการติดตั้ง `artifacts/` เป็น Non-Destructive Merge (ไม่ลบไฟล์เดิมของผู้ใช้แม้ใส่ `--force`), ขยายการตรวจไฟล์ชนครอบคลุมทุก `WORKFLOW_ITEMS`, จัดการ symlink อย่างปลอดภัย, ตรึง `REPO_ZIP_URL` ไปที่แท็ก `refs/tags/v1.8.0.zip` (`REPO_VERSION = "v1.8.0"`), บังคับลิงก์ `https://`, จำกัดขนาดดาวน์โหลด/แตก ZIP และปฏิเสธ zip symlink, เพิ่ม `--sha256`, และเปลี่ยนการแพตช์ `hooks.json` เป็น JSON parser + ตรวจ Python `>= 3.10`
- **ความถูกต้องของ Backup/Rollback และขอบเขตไฟล์ผลลัพธ์ (`workflow_ops.py` — `#3`, `#4`, `#6`, `#10`):** แยกไฟล์สำรองไว้ใต้ `backup_dir/files/<rel_path>` กันชนชื่อ `manifest.json`, บังคับตรวจ SHA-256 64-hex และกัก `backup_file`/symlink ใน `rollback`, กัก `diff --output` และ `inspect --report` ให้อยู่ใน `repo_root` และห้ามทับไฟล์ Protected, ตรวจรูปแบบ `--conversation-id`, และแก้ `setup --lang` รันซ้ำไม่ desync พร้อมเพิ่ม `--src-dir`
- **เกราะฮุคและการกัน Prompt Injection (`workflow_hooks.py` — `#5`, `#7`, `#2`):** Normalize Git global flags และ command chains, ปรับ `pre-tool` เป็น fail-closed เมื่อ JSON พัง/arg หาย/path ออกนอก repo, เพิ่ม `.agents/templates/` และ `protected_prefixes` จาก `context.json`, ตรวจความสดใหม่ด้วย SHA-256/`absent` ใน `_has_today_backup`, sanitize ข้อมูลจาก `context.json`/`bug-reports/README.md`/`tasks.json` พร้อมกรอบ `<repo_context_data untrusted="true">` และกัก `active_handoff`, รวมถึงปรับคำอธิบายขอบเขต `PreToolUse`/Turbo Mode ในเอกสารให้ตรงความจริง
- **ตัวตรวจเวิร์กโฟลว์และเทมเพลต Fan-out (`verify_workflow.py`, `project_fanout.py` — `#6`, `#9`, `#11`):** รองรับลิงก์ `conversation://`, จับลิงก์ `file://` และ POSIX absolute path, ตรวจ BOM/JSON ใน `install.py` และ `.agents/ck/*.json`, บังคับตรวจ `.agents/hooks.json` และ guard hook, รวมถึงตรวจขอบเขต `max_items`/`model_tier`/`target_glob` และกันแครช non-dict ใน `project_fanout.py`

#### ตารางรุ่นที่ได้รับผลกระทบและรุ่นที่แก้ไข (`#1`–`#11`)
| Issue | Release ต้นกำเนิด | ช่วงรุ่นที่ได้รับผลกระทบ | แก้ไขในรุ่น |
| :---: | :--- | :--- | :---: |
| `#1`, `#8` | `v1.3.0` (`e207de9`) | `v1.3.0` – `v1.7.0` | **`v1.8.0`** |
| `#2` | `v1.0.0` (`8ecfe08`), `v1.4.0` (`f5727c9`) | `v1.0.0` – `v1.7.0` | **`v1.8.0`** |
| `#3`, `#11` | `v1.0.0` (`8ecfe08`) | `v1.0.0` – `v1.7.0` | **`v1.8.0`** |
| `#4` | `v1.2.0` (`4a80ed8`) | `v1.2.0` – `v1.7.0` | **`v1.8.0`** |
| `#5` | `v1.0.0` (`F-06/08/09`), `v1.2.0` (`F-05`) | `v1.0.0` – `v1.7.0` | **`v1.8.0`** |
| `#6` | `v1.5.0` (`4aad674`) | `v1.5.0` – `v1.7.0` | **`v1.8.0`** |
| `#7` | `v1.0.0` (`8ecfe08`/`c649b95`), `v1.1.0` (`c604dce`) | `v1.0.0` – `v1.7.0` | **`v1.8.0`** |
| `#9` | `v1.0.0` (`8ecfe08`), `v1.3.0` (`e207de9`) | `v1.0.0` – `v1.7.0` | **`v1.8.0`** |
| `#10` | `v1.0.0` (`run_diff`), `v1.2.0` (`run_inspect`), `v1.6.0` (`run_setup`) | `v1.0.0` – `v1.7.0` | **`v1.8.0`** |

---

### [v1.7.0] — 2026-12-20 — ยกระดับเกณฑ์ย่อโค้ดและการทดสอบรอบใหม่ + กฎแนบ `ask_question` ทุกครั้งที่เสนอทางเลือก

#### ปรับปรุง (Changed)
- **เกณฑ์ย่อโค้ดและตรวจการผูกโยงซ่อนเร้น (`plan-and-build/SKILL.md`):** เสริมกฎใน `/simplify` ห้ามย้ายตรรกะไปซ่อนใน Config/JSON/DSL ปลอมเพื่อหลอกว่าโค้ดสั้นลง, ให้ตรวจการผูกโยงซ่อนเร้น (`import` side-effects, runtime registration, ไฟล์ config/data ที่อ้างผ่านสตริง) ก่อนลบ Dead Code, ยึดลำดับความสำคัญ **`Behavior > Performance > Size`** (ยอมให้โค้ดยาวขึ้นเฉพาะจุดระหว่างแก้บั๊กได้โดยไม่ตัดฟีเจอร์ และหยุด size-only optimization ทันทีเมื่อพฤติกรรมผ่านครบ), และรันตรวจใหม่หลังย่อโค้ดทุกครั้ง
- **ห้ามสืบทอดผลผ่านข้ามรอบแก้และนับ Timeout เป็น `FAIL` (`verify-and-debug/SKILL.md`):** เพิ่มกฎ **`Never Inherit a Pass Across Changes`** ใน `/test` (หลังแก้หรือย่อโค้ดรอบใหม่ต้องรันชุดตรวจในขอบเขตใหม่ทั้งหมด และนับคำสั่ง Timeout หรือเอาต์พุตถูกตัดเป็น `FAIL` ไม่ใช่ `PARTIAL`/`SKIP`) พร้อมเพิ่มการตรวจยืนยันหลักฐานรันใหม่ใน `/audit`
- **กฎแนบ `ask_question` เสมอเมื่อเสนอทางเลือก (`agents-and-handoff.md`, `@lead` ครบ `4` โปรไฟล์, `MANUAL_EN.md` & `MANUAL_TH.md`):** ปรับถ้อยคำจากเชิงห้ามเดิมเป็นเชิงบังคับทุกครั้งที่เสนอทางเลือก (*"Whenever an option is suggested, an `ask_question` tool call must always be included in the same turn."*)
- **กฎอธิบายก่อน รอการอนุมัติ และแนะนำการพับป๊อปอัป (`agents-and-handoff.md`, `@lead` ครบ `4` โปรไฟล์, `MANUAL_EN.md` & `MANUAL_TH.md`):** เพิ่มข้อกำหนดให้อธิบายก่อนและรอการอนุมัติก่อนลงมือทำ (ห้ามทำก่อนแล้วค่อยถามทีหลัง), เรียก `ask_question` ต่อท้ายคำอธิบายได้ทันที และแนะนำให้ผู้ใช้พับ (collapse) หน้าต่างป๊อปอัปหากข้อความยาวหรืออ่านยาก

---

### [v1.6.0] — 2026-12-19 — ตัวช่วยตั้งค่าเริ่มต้น (4 สายงาน + ตัวเลือก `.diff`), เอเจนต์ `@planner`, สกิล `auto-boost` & `auto-learn`, โมเดล `Gemini Helium` และลดขนาด `AGENTS.md`

#### เพิ่มเติม (Added)
- **ตัวช่วยตั้งค่าเริ่มต้นแบบโต้ตอบ (`workflow_ops.py setup` & `SessionStart`):** ขยายเมนูต้อนรับครั้งแรกให้เป็น **1 เมนูคลิก `ask_question` ครบ 3 คำถาม**:
  1. เลือกภาษาที่ใช้คุยและบันทึก `artifacts/` (`English`, `Thai`, `Japanese`, `Chinese` หรือภาษาอื่น)
  2. **เลือกโปรไฟล์เวิร์กโฟลว์ตามลักษณะงาน** (`1. Coding` | `2. Visual & Video` | `3. Docs & Data Analysis` | `4. All-in-one`) จาก `.agents/templates/profiles/{coding,visual-video,docs-data,all-in-one}.json` — ปรับใช้ `5` เอเจนต์ สิทธิ์เครื่องมือแบบ Least-Privilege และสกิลให้ตรงงานอัตโนมัติ (`visual-video` ปิดสิทธิ์ shell ของ `@builder`/`@verifier` และรองรับ `image-generator`; `docs-data` บังคับคำนวณและทวนตัวเลขด้วย Python; `all-in-one` ตรวจจับสายงานอัตโนมัติในแต่ละคำสั่ง)
  3. **ตัวเลือกบันทึกเอกสาร `.diff` (`save_diff: true|false`):** เก็บค่าถาวรใน `.agents/ck/context.json` ข้ามทุกเทิร์น (`save_checkpoint()` รักษา `chat_language`, `workflow_profile`, `save_diff`, `setup_completed` อัตโนมัติ) และบังคับจริงใน `workflow_ops.py diff` (ข้ามการสร้างไฟล์ `.diff` เมื่อ `save_diff=false`; ใส่ `--force` เพื่อบังคับสร้าง)
- **เอเจนต์ `@planner` (`.agents/agents/planner.md` — ขยายจาก `4` → `5` บทบาท):** ผู้เชี่ยวชาญวางกลยุทธ์ ออกแบบเวิร์กโฟลว์ แตกเช็กลิสต์ Input/Output และพิมพ์เขียว (`U-IDs`) พร้อมแนะนำ `/grill-me` (สัมภาษณ์แตกความต้องการทีละขั้น) หรือ `/plan` (เมื่อมีแผนคร่าวๆ อยู่แล้ว) เติมเต็มวงจร 5 บทบาท (`@lead -> @researcher -> @planner -> @builder -> @verifier`)
- **สกิล `auto-boost` (`.agents/skills/auto-boost/SKILL.md`):** ไปป์ไลน์คิดลึกและสืบสวนคู่ขนาน 3 ช่วงอัตโนมัติ (แยกสายสืบสวน `2` ทางด้วย `invoke_subagent` + ตัวหลักสังเคราะห์แผน + วน Build/Verify สูงสุด `3` รอบ) แทนการพิมพ์ `/boost` ในงานซับซ้อนทั่วไปหรือบั๊กที่แก้ไม่ตก
- **สกิล `auto-learn` (`.agents/skills/auto-learn/SKILL.md`):** แทนที่ `/learn` และยุบรวม `/compound` — แนะนำเมื่อแก้ข้อผิดพลาดที่เกิดซ้ำหรือผู้ใช้ให้คำสั่งเพิ่มเติมเพื่อปรับกฎ (จำแนกปลายทาง `Test/Lint -> Rule -> Skill -> Solution Doc`, ตรวจไฟล์เดิมเพื่อไม่สร้างซ้ำ, และร่าง Proposal รอคลิก `/approve` ทุกครั้ง)
- **หมวดที่ 7 ในคู่มือ — การทำงานและหน้าที่ของ Agents และ Agent Skills (`MANUAL_EN.md` & `MANUAL_TH.md`):** เพิ่มหมวดที่ `7` ลงในสารบัญและเนื้อหาของคู่มือทั้ง 2 ภาษา อธิบายวงจรการทำงานและข้อห้ามของ `5` Agents, กลไกโหลดตามงาน (`Progressive Disclosure`) ของ `6` Agent Skills และความสามารถพื้นฐาน `3` สายงาน พร้อมอัปเดตตารางหมวด `3C` ให้ตรงกับสิทธิ์คำสั่งของ `Visual & Video`
- **ชุด Default Tech Stack และ Foundational Skills ครบทั้ง 3 สายงาน (`AGENTS.md` §10 และโปรไฟล์ทั้ง 4 แบบ):** เพิ่มชุดเครื่องมือพื้นฐานและเกณฑ์ตรวจรับมาตรฐานสำหรับ `Coding` (Python 3.11+/`uv`/`pytest`/`ruff` หรือ TypeScript/Node.js/`pnpm`/`vitest`/`eslint`/`prettier` + `browser_preview`/`playwright`), `Visual & Video` (`FFmpeg`/`FFprobe`, `Remotion`+`TailwindCSS`, Python `google-genai`/`pillow`/`moviepy`, Gemini API + ตรวจ `assets/ > 0KB` และซิงค์/ตรวจด้วย `ffprobe`), และ `Docs & Data Analysis` (Python `pandas`/`numpy`/`openpyxl`/`duckdb`, `matplotlib`/`seaborn`/`plotly`, `pypdf`/`pdfplumber`/`python-docx`/`reportlab`/`weasyprint` + ห้ามคิดเลขในใจและส่งออกลง `output/`) พร้อมเปิดสิทธิ์ `run_command` ใน `visual-video` (`@builder: auto`, `@verifier: sandbox`), ขยาย Unit Tests และคง `30` Placeholders สำหรับกรอกข้อมูลตั้งต้นครบเหมือนเดิม
- **คำแนะนำ `/plan` และ `/grill-me` หลังติดตั้งเสร็จ:** เพิ่มคำแนะนำใน `install.py`, `workflow_ops.py setup`, `AGENTS.md`, `@lead` (ครบ `4` โปรไฟล์), `README.md`, `MANUAL_EN.md` และ `MANUAL_TH.md` ให้ใช้ `/plan` (เริ่มวางแผนโปรเจกต์) หรือ `/grill-me` (ซักถามเก็บความต้องการทีละขั้น) ทันทีเมื่อติดตั้งเสร็จ
- **กฎล็อกภาษาเคร่งครัดและการเปลี่ยนภาษาถาวร (`workflow_ops.py set-language`):** บังคับให้คำตอบและเอกสาร `artifacts/` ทั้งหมดใช้ภาษาที่เลือกไว้ตอนแรกเสมอไม่ว่าผู้ใช้จะพิมพ์ภาษาใด หากขอเปลี่ยนภาษา AI จะถามผ่าน `ask_question` ว่าจะเปลี่ยนแบบชั่วคราวหรือถาวร พร้อมอัปเกรด `run_set_language()` ให้รองรับการอัปเดต `AGENTS.md` รอบที่ 2 โดยไม่กระทบข้อความระบบหรือรายการตัวเลือก (พร้อม Unit Test)
- **กฎป้องกันการลืมเรียกเมนู `ask_question` (`Anti-Empty-Prompt Rule`):** เพิ่มข้อห้ามใน `agents-and-handoff.md` และ `@lead` (ครบ `4` โปรไฟล์) ห้ามเขียนประโยคชวนเลือกตัวเลือกด้านล่างโดยไม่ได้แนบ Tool Call `ask_question` ในเทิร์นเดียวกัน
- **เอกสาร `CHANGELOG.md` 2 ภาษา:** เพิ่มไฟล์บันทึกประวัติการเปลี่ยนแปลงภาษาอังกฤษและภาษาไทย พร้อมลิงก์ใน [README.md](./README.md)

#### ปรับปรุง (Changed)
- **เกณฑ์ Circuit Breaker หลังแก้ไม่ผ่านครบ `3` รอบ:** หากไม่สามารถแก้ปัญหาได้หลังลองครบ `3` รอบ เอเจนต์จะหยุดทันที สรุปจุดติดขัด และเปิดเมนูคลิก **แนะนำให้ผู้ใช้พิมพ์คำสั่งระบบ `/boost`** (`Enter`)
- **อัปเดตตารางโมเดล 2 พูล (`Claude Models` → `Gemini Models`):** แทนที่ `gemini-3.8-flash` ด้วย **`Gemini Helium`** (`gemini-helium-{low,medium,high,xhigh}`) ตามหน้าที่ของแต่ละเอเจนต์คู่กับ `Gemini Neon` / `Orchestrator (Neon)` และตัดการอ้างอิง `Argon` กับ `GPT` (`gpt-oss-120b-medium`) ออก 100%
- **ปรับโครงสร้าง `AGENTS.md` แบบ Progressive Disclosure (ลดขนาดลง 46%):** ย้ายตาราง 2-Pool Swarm Model+Effort Matrix ฉบับเต็มไปไว้ที่ [.agents/rules/agents-and-handoff.md](./.agents/rules/agents-and-handoff.md) §5 และตัดเนื้อหาซ้ำซ้อนใน §0/§6/§9 โดยคง Hard Constraints ครบ `12` ข้อ, ลิงก์ `5` เอเจนต์, ลิงก์ `6` สกิล และ `30` Placeholders ครบถ้วน (`20,872 B` → `11,261 B`)
- **ตัวตรวจและชุดทดสอบอัตโนมัติ:** ปรับ `verify_workflow.py` ให้ตรวจ JSON ซ้อนโฟลเดอร์ใต้ `.agents/templates/` (`rglob("*.json")`) และขยาย `test_workflow_ops_and_hooks.py` ให้ทดสอบครบทั้ง `4` โปรไฟล์ (`coding`, `visual-video`, `docs-data`, `all-in-one`) ผ่าน `verify_workflow.audit_workspace()` (`0` errors) พร้อมทดสอบ `save_diff` และการคงค่าข้ามเทิร์น

---

### [v1.5.0] — 2026-12-18 — แนบ Source Conversation ID ใน `/handoff`, เกณฑ์ `> 450K` และคู่มือ Auto Checkpoint (`4aad674` .. `9913e0c`)
- เพิ่ม `--conversation-id` / `source_conversation_id` ใน `workflow_ops.py` (`handoff`, `log-turn`, `save_checkpoint`) และฮุค `SessionStart` (`workflow_hooks.py`) เพื่อให้แชตใหม่อ้างอิงเฉพาะแชตต้นทาง (`conversation://<id>`)
- เพิ่มเกณฑ์แจ้งเตือนเริ่ม `/handoff` เมื่อ Context Memory เกิน `450K` และคำอธิบายระบบ **Auto Checkpoint** ใน [README.md](./README.md), [MANUAL_EN.md](./manual/MANUAL_EN.md) และ [MANUAL_TH.md](./manual/MANUAL_TH.md)

---

### [v1.4.0] — 2026-12-17 — คู่มือปรับแต่งเวิร์กโฟลว์และคำแนะนำเปิด Turbo Mode (`f5727c9`)
- เพิ่มหมวดที่ 6 ใน [MANUAL_EN.md](./manual/MANUAL_EN.md) และ [MANUAL_TH.md](./manual/MANUAL_TH.md) อธิบายวิธีเพิ่ม Agent (สคีมา 10 องค์ประกอบ), กฎ (Rules), ข้อห้าม (ระดับ Prompt และระดับฮุค `workflow_hooks.py`), และ Skill
- เพิ่มคำแนะนำเปิด **Turbo Mode** ใน [README.md](./README.md) และคู่มือเพื่อลดป๊อปอัปขออนุมัติซ้ำซ้อนโดยคง `/approve` และฮุค `PreToolUse` ไว้ครบ

---

### [v1.3.0] — 2026-12-16 — ตัวติดตั้งอัตโนมัติ `install.py` และยกระดับกฎกำกับดูแล 4 ข้อ (`e207de9`, `1dd951b`, `c5e0e0e`)
- เพิ่มตัวติดตั้งอัตโนมัติ [install.py](./install.py) (Pure Python 3.10+ Stdlib, กัน Zip-Slip, กันเขียนทับ `AGENTS.md`/`.agents/`, ไม่ทับ `README.md`/`LICENSE`/`.git` ของผู้ใช้, อัปเดต `.gitignore`, ปรับ `python3` ใน `hooks.json` บน Mac/Linux, รัน `verify_workflow.py`) และข้อความคัดลอกวางติดตั้งในแชต Antigravity
- ตัดเทมเพลตตั้งเวลาที่ซ้ำซ้อน (`33` → `30` Placeholders) โดยให้ใช้ `/schedule` และ `/automation` ของแอปโดยตรง
- ยกระดับกฎ 4 ข้อ: คัดกรองคำสั่งและเตือนลดประสิทธิภาพ, Reuse-First และแจ้งลบโค้ดซ้ำซ้อน, ห้าม Reward Hacking, และหยุดปรึกษาเมื่อพลาดครบ `3` รอบ

---

### [v1.2.0] — 2026-11-27 — จัดระเบียบ 2 พูล Swarm, คำสั่ง `rollback`/`prune`/`inspect` และฮุคป้องกันอันตราย (`8413a7c`, `4a80ed8`)
- เพิ่มคำสั่ง `rollback` (`dry-run` + ตรวจ `SHA-256`), `prune` (ล้าง `backup/` เกิน `30` วันอัตโนมัติ ไม่แตะ `artifacts/`), และ `inspect` (`quick` / `full` / `tools-only` + `--tool`) ใน `workflow_ops.py`
- เพิ่มฮุค `PreToolUse` ใน `workflow_hooks.py` บล็อกการสร้าง Git Branch โดยพลการ, คำสั่ง Git ล้างงานถาวร (`reset --hard`, `clean -f`, `checkout -- .`), และคำสั่งลบ `artifacts/` อัตโนมัติ
- กำหนดเกณฑ์ Tier 2 Auto-Swarm ที่ `>= 11` ไฟล์หรือ `>= 2` สายอิสระพร้อมกฎ Dirty Tree (`workspace:"inherit"`) และระบุชัดว่า `/compact` เป็นคำสั่งระดับ UI ที่ต้องพิมพ์แล้วกด `Enter`

---

### [v1.1.0] — 2026-11-25 — กฎแยกตามประเภทงาน, เมนูคลิก, เตือนบั๊กค้าง 3–7 วัน และเลือกภาษาครั้งแรก (`84e8991`, `c604dce`)
- แยก `.agents/rules/` เป็น `4` ไฟล์ตามประเภทงาน (`rules.md`, `coding-and-safety.md`, `commands-and-tools.md`, `agents-and-handoff.md`)
- เพิ่มเมนูคลิก `ask_question` สำหรับ `/approve`, `/handoff` คู่ `/compact`, และการแนะนำคำสั่ง พร้อมระบบเตือนบั๊กค้าง `3–7` วันตอน `SessionStart` และขั้นตอนเลือกภาษาครั้งแรก (`set-language`)
- ปรับ [README.md](./README.md) และคู่มือให้อ่านง่ายสำหรับคนไม่เขียนโค้ด พร้อม Mini Glossary และตารางลัด Goal-to-Command

---

### [v1.0.0] — 2026-11-20 — เผยแพร่ชุดเริ่มต้นรุ่นแรก (`50e7407` .. `7cbd836`)
- เปิดตัวชุด Starter Kit พร้อม `AGENTS.md`, เอเจนต์แกนหลัก `4` บทบาท, `4` สกิล, `hooks.json`, สคริปต์ Python มาตรฐาน, Rolling `15` Checkpoints ด้วยเวลา ISO 8601 / RFC 3339 UTC ระดับไมโครวินาที, `/handoff`, GitHub Actions CI, เอกสาร 2 ภาษา (`README.md`, `CONTRIBUTING.md`, `MANUAL_EN.md`, `MANUAL_TH.md`), และช่องทางสนับสนุนโปรเจกต์
