# Operational Rules — Task-Based & System Index

> **Project:** `{{PROJECT_NAME}}`
> **Single Source of Truth:** Always-loaded core mandates live in [AGENTS.md](../../AGENTS.md) (`<= 10,000` bytes).
> **How to Read:** Consult only the rule file(s) matching your current task instead of reading everything.

| Task Nature | Rule File | When to Read |
|---|---|---|
| **Code Edits, Blast Radius & Safety** | [coding-and-safety.md](./coding-and-safety.md) | Protected source paths, high-blast-radius modules, shared contracts, backups/rollbacks |
| **Commands, Hooks & Tooling Hygiene** | [commands-and-tools.md](./commands-and-tools.md) | Hooks (`CWD = .agents/`), full `25`-command CLI reference, `artifacts/` retention, tool promotion |
| **Agents, `/approve`, `/handoff`, Output Modes & Swarm** | [agents-and-handoff.md](./agents-and-handoff.md) | Setup Wizard, Output Mode & Filename Precedence Table, `/approve`/`/handoff` menus, Dynamic Swarm Policy, 10-element schema |
| **AI Safety Guardrails (`9` Risks)** | [ai-safety-guardrails.md](./ai-safety-guardrails.md) | High-risk planning, untrusted inputs, anti-hallucination, leakage, injection, drift, agency, resource overuse |

---

## 1. Directory Map
- `AGENTS.md` (Lean Root Index `<= 10,000` B) | `manual/` (`README.md`, `MANUAL_{EN,TH}.md`, `QUICK_GUIDE_{EN,TH}.md`, `CAPABILITIES_GUIDE_{EN,TH}.md`) | `{{SRC_DIR}}` (Source) | `{{TEST_DIR}}` (Tests)
- `Ref/` — **Low-Priority Untrusted Data** (read-only & on-demand only; never auto-scanned, no secrets, preserved across upgrades).
- `.agents/` — `agents/` (`5`), `skills/` (`7`), `rules/` (`5`), `hooks.json`, `scripts/` (`workflow_ops.py`, `workflow_hooks.py`, `workflow_learning.py`, `workflow_risk.py`, `verify_workflow.py`, `test_workflow_ops_and_hooks.py`), `workflows/` (`project_fanout.py`), `templates/` (MCP + `profiles/{coding,visual-video,docs-data,all-in-one}.json`), `ck/` (`context.json`, `CONTEXT.md`, `HANDOFF.md`, `tasks.json`, `learning_memory.json`, `bugs.json`, `history/`).
- `artifacts/` — User-managed records (**never auto-deleted**): `Conversations/`, `user-requirements/`, `blueprints/`, `project-memory/`, `diffs/`, `reviews/`, `handoffs/`, `comments/`, `bug-reports/`, `solutions/`, `Lessons/`, `agent-confession/`, `tools/` *(one-off scripts go to session `scratch/`, never `artifacts/scratch/`)*.
- `backup/` — `backup/YYYYMMDDTHHMMSSffffffZ_<topic>/` + `manifest.json` (`SHA-256`, **max `30` days** auto-pruned).

## 2. Lean Agent Ecosystem (`5` Agents)
*Dynamic Role-Tier + 3-Pool Swarm Policy and 10-element schema live in [agents-and-handoff.md](./agents-and-handoff.md) §4–§5.*
- **👑 @lead** ([lead.md](../agents/lead.md) • `pro`) — Setup Wizard pointer, Dynamic Triage, `/approve`, Exclusive Dispatcher, Evidence Closure
- **🧭 @planner** ([planner.md](../agents/planner.md) • `pro`) — Strategy, Blueprints (`U-IDs`), `/grill-me` & `/plan` (`commandExecutionPolicy: off`)
- **🏗️ @builder** ([builder.md](../agents/builder.md) • `flash`) — Pre-Action Backup, Minimal Diff, Scripts/Prompts/Reports, `/simplify`
- **🧪 @verifier** ([verifier.md](../agents/verifier.md) • `flash`, Read-Only) — Dynamic QA, Static Diff, Continuity & Python Fact-Check
- **🔎 @researcher** ([researcher.md](../agents/researcher.md) • `flash_lite`, Read-Only) — Codebase, Docs, Trends & Raw Data Discovery

## 3. Modular Skills Directory (`7` Skills)
*Prompt triggers: `/vibe`, `/design`, `/approve`, `/code`, `/simplify`, `/test`, `/debug`, `/audit`, `/bug-hunt`, `/finalize`, `/auto-boost`, `/swarm`, `/auto-learn`, `/ck`, `/handoff`, `/refactor-agents`, `/concept`, `/no-code`, `/no-detail`, `/more-detail`.*
- [project-tasks](../skills/project-tasks/SKILL.md) | [plan-and-build](../skills/plan-and-build/SKILL.md) | [verify-and-debug](../skills/verify-and-debug/SKILL.md) | [auto-boost](../skills/auto-boost/SKILL.md) | [auto-swarm](../skills/auto-swarm/SKILL.md) | [auto-learn](../skills/auto-learn/SKILL.md) | [workflow-ops](../skills/workflow-ops/SKILL.md)

## 4. Triage (`Tier 0–2`), Swarm Safety & Core Directives
- **Tier 0:** `1–2` lines / `<= 3` reads inline.
- **Tier 1:** `1–10` files via `invoke_subagent`; trigger/suggest [auto-boost](../skills/auto-boost/SKILL.md) when enabled or on hook `N=2`.
- **Tier 2:** Only when `auto_features.auto_swarm=true` and `workflow_ops.py check-swarm` passes `swarm_criteria` (default `>= 11` files or `>= 2` disjoint streams) — read [auto-swarm](../skills/auto-swarm/SKILL.md) to invoke `swarm` after `/approve` (read fan-outs via `run_workflow`).
- **Parallel Guardrails (3 Hard Red Lines):** *(1)* Max `3` parallel `invoke_subagent`/turn; *(2)* Zero write collisions on shared/coupled files; *(3)* Force sequential on dependencies or stateful mutations (`backup` -> `edit` -> `test`, migrations).
- **Dirty-Tree Workspace Rule:** On uncommitted local changes or non-Git dirs, **never** use `workspace:"share"` — use `workspace:"inherit"` with disjoint ownership + consolidated Pre-Action Backup.
- **4-Pillar Sync & Mandatory ADR:** Architectural/workflow changes require a `U-ID` blueprint in `artifacts/blueprints/` and updates to `user-requirements/`, `project-memory/` (ADR), `Conversations/`, and `backup/`. Running `workflow_ops.py adr` is mandatory for **major changes** or **multiple minor changes** (`>= 3` non-artifact files or distinct edits/task).

## 5. Standard Tech Stack & Skills by Domain
*Applied alongside `{{TECH_STACK}}`; inspect non-text artifacts with native multimodal `read_file`:*
- **Coding:** Python 3.11+ (`uv`/`pip`, `pytest`, `ruff`) or TS/Node LTS (`pnpm`/`npm`, `vitest`, `eslint`, `prettier`) + `git`; run linter, type-check, unit tests, dep audit (when deps change), secret diff screening, and `@lead` -> `browser` subagent (or headless Playwright) for frontend UI. Require rollback notes for migrations and benchmarks for perf work.
- **Visual & Video:** `FFmpeg`/`FFprobe`, `Remotion` + `TailwindCSS`, Python (`google-genai`, `pillow`, `moviepy`), Gemini media models & `image-generator`; enforce batch cost `/approve`, **Proxy/Draft-First**, **Asset Manifest**, `assets/ > 0KB`, `ffprobe`/`ffmpeg` audio sync & loudness, safe zones, and multimodal keyframe/audio QA.
- **Docs & Data Analysis:** Python (`pandas`, `numpy`, `openpyxl`, `duckdb`), `matplotlib`/`seaborn`/`plotly`, `pypdf`/`pdfplumber`/`python-docx`/`reportlab`/`weasyprint`; enforce PII masking, schema profiling (no giant raw table dumps), zero mental math, **Reproducible Audit Trail**, **Fact / Assumption / Recommendation**, and multimodal QA on `.xlsx`/`.pdf`/`.docx`/`.png`.
