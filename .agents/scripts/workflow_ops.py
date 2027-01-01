#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Portable Agent Workflow — Unified Operations CLI
Pure Python 3.10+ Standard Library only.
Commands:
  setup               Initial setup wizard: language, workflow profile, --protect-dir, --dry-run, optional .diff, Auto systems & gated Tier 2 swarm config
  scan-project        Analyze an existing project (profile, confidence, signals, stack, dirs, commands, Environment Preflight) & optionally populate placeholders (--apply)
  preflight           Read-Only Environment Preflight checking recommended tools/packages per profile (auto-detects .venv/venv)
  set-language        Configure {{CHAT_AND_ARTIFACTS_LANGUAGE}} for first-time setup (with backup)
  backup              Pre-Action microsecond backup with SHA-256 manifest.json (auto-prunes >30d backups)
  diff                Unified diff (-U1) against backup manifest with secret redaction (honors save_diff; pass --force to override)
  rollback            Preview or restore files & remove absent entries from a backup manifest (SHA-256 verified)
  prune               Preview or delete backup/ entries older than 30 days (never touches artifacts/)
  inspect             Run unified workflow health gates (+ optional --domain-check & --tool scripts under artifacts/tools/)
  log-turn            Append daily conversation log, update README, rotate Rolling 15 Checkpoints
  handoff             Generate new-window handoff packet (.agents/ck/HANDOFF.md + artifacts/handoffs/)
  check-placeholders  Scan workflow templates for remaining {{PLACEHOLDER}} tokens (profile-aware --active-only & --profile)
  set-placeholders    Safely fill one or more {{PLACEHOLDER}} tokens across workflow files
  task                Add, update, list, or complete cross-session tasks (.agents/ck/tasks.json)
  learn               Evolutionary learning & recall CLI (.agents/ck/learning_memory.json v1.2.0)
  bug                 Structured Bug Ledger CLI (.agents/ck/bugs.json + artifacts/bug-reports/README.md)
  check-command       Classify shell command risk (Red/Amber/Green) with 4-part plain guidance
  check-swarm         Evaluate Tier 2 Auto-Swarm criteria (auto_swarm, swarm_criteria, swarm_pool)
  audit-diff          Anti-Quick-Fix diff gate scanning 5 shortcut/weakening anti-patterns
  suggest-tools       Recommend and check tools across 4 layers (CLI/local helpers, Harness, Preflight stack, Plugins/MCP)
  adr                 Record an Architecture Decision Record (ADR-NNN) in artifacts/project-memory/
  stats               Show quantitative workflow telemetry (tasks, bugs, confessions, backups, ADR, learning, context)
  context-usage       Report 4-level context memory usage from transcript.jsonl
  install-context-plugin  Install bundled sidecar context-meter UI plugin
  version             Display current workflow name and version metadata
"""

import argparse
import ast
from collections import deque
import contextlib
import difflib
import hashlib
import importlib.machinery
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
import xml.etree.ElementTree as ET
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Sequence, Tuple, Union

REPO_ROOT = Path(__file__).resolve().parents[2]
_SCRIPT_DIR = Path(__file__).resolve().parent


def _import_workflow_learning() -> Any:
    sdir = str(_SCRIPT_DIR)
    if sdir not in sys.path:
        sys.path.insert(0, sdir)
    import workflow_learning

    return workflow_learning


def _import_workflow_risk() -> Any:
    sdir = str(_SCRIPT_DIR)
    if sdir not in sys.path:
        sys.path.insert(0, sdir)
    import workflow_risk

    return workflow_risk
MAX_CHECKPOINTS = 15
BACKUP_MAX_RETENTION_DAYS = 30
SIBLING_RECHECK_FILE_THRESHOLD = 11
SIBLING_RECHECK_IGNORED_PREFIXES: Tuple[str, ...] = ("artifacts/", ".agents/ck/")
PLACEHOLDER_RE = re.compile(r"\{\{[A-Z0-9_]+\}\}")
ALLOWED_INSPECT_SCRIPT_ROOTS: Tuple[Tuple[str, ...], ...] = (
    ("artifacts", "tools"),
    (".agents", "scripts"),
)
VALID_WORKFLOW_PROFILES: Tuple[str, ...] = ("coding", "visual-video", "docs-data", "all-in-one")
VALID_AMBER_POLICIES: Tuple[str, ...] = ("ask", "force_ask", "off")
DEFAULT_AMBER_POLICY = "ask"
PERSISTENT_CONTEXT_KEYS: Tuple[str, ...] = (
    "chat_language",
    "workflow_profile",
    "save_diff",
    "auto_features",
    "amber_policy",
    "swarm_pool",
    "swarm_criteria",
    "setup_completed",
    "protected_prefixes",
    "placeholder_values",
    "post_upgrade_placeholders_pending",
    "post_upgrade_version",
)
OPTIONAL_PLACEHOLDERS: Tuple[str, ...] = (
    "{{FORBIDDEN_COMMAND_REGEX}}",
    "{{MCP_SERVER_NAME}}",
    "{{MCP_STDIO_COMMAND}}",
    "{{MCP_HTTP_URL}}",
)
PROFILE_OPTIONAL_PLACEHOLDERS: Dict[str, Tuple[str, ...]] = {
    "coding": (),
    "all-in-one": (),
    "visual-video": (
        "{{INSTALL_COMMAND}}",
        "{{RUN_COMMAND}}",
        "{{BUILD_COMMAND}}",
        "{{TEST_COMMAND}}",
        "{{LINT_COMMAND}}",
        "{{TEST_DIR}}",
        "{{NAMING_CONVENTIONS}}",
    ),
    "docs-data": (
        "{{RUN_COMMAND}}",
        "{{BUILD_COMMAND}}",
        "{{LINT_COMMAND}}",
        "{{TEST_DIR}}",
        "{{NAMING_CONVENTIONS}}",
    ),
}
PROFILE_FILE_ALLOWLIST_RE = re.compile(
    r"^\.agents/(?:agents/[a-z0-9_-]+\.md|skills/[a-z0-9_-]+/SKILL\.md)$"
)
PROFILE_PLACEHOLDER_EXAMPLES: Dict[str, Dict[str, str]] = {
    "visual-video": {
        "{{PROJECT_NAME}}": "Product Launch Reels Campaign",
        "{{PROJECT_OBJECTIVE}}": "Produce a 60s 9:16 launch video with consistent brand visuals and voiceover",
        "{{TECH_STACK}}": "FFmpeg, Remotion, Gemini Media API, Python",
        "{{SRC_DIR}}": "scenes/ (or assets/)",
        "{{PROTECTED_PATHS}}": "scenes/, assets/, AGENTS.md, .agents/",
        "{{HIGH_BLAST_RADIUS_MODULES}}": "assets/manifest.json, brand_style_guide.md",
        "{{DOMAIN_CONSTRAINTS}}": "Keep 9:16 safe zones clear; lock protagonist wardrobe and brand palette",
        "{{NEVER_CUT_LIST}}": "Brand logo safe zone, audio loudness check, copyright-safe assets",
        "{{TASK_1_NAME}}": "Storyboard & Script Breakdown",
        "{{TASK_1_OBJECTIVE}}": "Create scene table with timing, visual anchors, and VO copy",
        "{{TASK_1_ACCEPTANCE}}": "Scene durations sum to target length with locked continuity anchors",
        "{{TASK_2_NAME}}": "Proxy Preview & Prompt Generation",
        "{{TASK_2_OBJECTIVE}}": "Generate low-res proxy stills, Asset Manifest, and scene prompts for approval",
        "{{TASK_2_ACCEPTANCE}}": "All assets > 0KB, manifest synced, and zero filter/continuity violations",
        "{{TASK_3_NAME}}": "Final Render & Media QA",
        "{{TASK_3_OBJECTIVE}}": "Render MP4 composition, sync audio via ffprobe, and inspect keyframes",
        "{{TASK_3_ACCEPTANCE}}": "Loudness clean, safe zones clear, and ffprobe stream/fps verified",
        "{{WORKFLOW_TARGET_GLOB}}": "scenes/**/*",
    },
    "docs-data": {
        "{{PROJECT_NAME}}": "Q4 Revenue & Churn Analysis",
        "{{PROJECT_OBJECTIVE}}": "Analyze quarterly sales CSV/Excel datasets and deliver an executive PDF/XLSX report",
        "{{TECH_STACK}}": "Python, Pandas, OpenPyXL, DuckDB, Matplotlib",
        "{{SRC_DIR}}": "data/ (or notebooks/)",
        "{{PROTECTED_PATHS}}": "data/, output/, AGENTS.md, .agents/",
        "{{HIGH_BLAST_RADIUS_MODULES}}": "scripts/metrics.py, data/master_kpi.xlsx",
        "{{DOMAIN_CONSTRAINTS}}": "Mask all customer PII; never compute figures without Python verification",
        "{{NEVER_CUT_LIST}}": "PII redaction, independent Python number re-check, source date attribution",
        "{{INSTALL_COMMAND}}": "pip install pandas openpyxl duckdb matplotlib pypdf",
        "{{TEST_COMMAND}}": "python scripts/verify_metrics.py",
        "{{TASK_1_NAME}}": "Clean & Analyze Quarterly Dataset",
        "{{TASK_1_OBJECTIVE}}": "Profile schema, mask PII, compute KPIs in Python, and export report",
        "{{TASK_1_ACCEPTANCE}}": "100% numeric parity with independent Python re-check and clean visual layout",
        "{{TASK_2_NAME}}": "Cross-Source Reconciliation",
        "{{TASK_2_OBJECTIVE}}": "Reconcile raw CSV/Excel tables and document row counts and null/rounding rules",
        "{{TASK_2_ACCEPTANCE}}": "Zero formula errors (#REF!/#VALUE!) and complete Reproducible Audit Trail",
        "{{TASK_3_NAME}}": "Executive Briefing & Export",
        "{{TASK_3_OBJECTIVE}}": "Generate executive summary separating Facts, Assumptions, and Recommendations",
        "{{TASK_3_ACCEPTANCE}}": "Charts legible, PII redacted, and PDF/XLSX verified via multimodal inspection",
        "{{WORKFLOW_TARGET_GLOB}}": "data/**/*",
    },
    "all-in-one": {
        "{{PROJECT_NAME}}": "Multi-Domain Product Workspace",
        "{{PROJECT_OBJECTIVE}}": "Coordinate software builds, media assets, and Python-verified analytics reports",
        "{{TECH_STACK}}": "Python 3.12, TypeScript, FFmpeg, Pandas, OpenPyXL",
        "{{SRC_DIR}}": "src/ (plus scenes/ or data/ as applicable)",
        "{{PROTECTED_PATHS}}": "src/, scenes/, data/, AGENTS.md, .agents/",
        "{{DOMAIN_CONSTRAINTS}}": "Preserve API/schema contracts, brand safe zones, and PII redaction across domains",
        "{{NEVER_CUT_LIST}}": "Real tests, Asset Manifest & safe zones, independent Python number checks",
        "{{TASK_1_NAME}}": "Build & Verify Feature",
        "{{TASK_1_OBJECTIVE}}": "Implement scoped code change with tests, lint, and diff hygiene",
        "{{TASK_1_ACCEPTANCE}}": "Unit tests, lint, and static diff audit pass with zero secrets leaked",
        "{{TASK_2_NAME}}": "Produce Campaign Media",
        "{{TASK_2_OBJECTIVE}}": "Create storyboard, Proxy-First assets, Asset Manifest, and verified MP4",
        "{{TASK_2_ACCEPTANCE}}": "Continuity anchors locked, safe zones clear, and audio synced via ffprobe",
        "{{TASK_3_NAME}}": "Publish Verified Analytics Report",
        "{{TASK_3_OBJECTIVE}}": "Run Python analysis with Audit Trail and export verified XLSX/PDF report",
        "{{TASK_3_ACCEPTANCE}}": "100% numeric parity, zero PII leakage, and clean visual layout",
    },
}
PROFILE_PREFLIGHT_SPECS: Dict[str, Dict[str, Tuple[Tuple[str, str], ...]]] = {
    "coding": {
        "binaries": (("git", "git"),),
        "python_binaries": (("ruff", "ruff"), ("pytest", "pytest"), ("uv", "uv")),
        "python_modules": (("pytest", "pytest"), ("ruff", "ruff")),
        "node_binaries": (("node", "node"), ("npm", "npm"), ("pnpm", "pnpm"), ("eslint", "eslint"), ("vitest", "vitest"), ("playwright", "playwright")),
    },
    "visual-video": {
        "binaries": (("ffmpeg", "ffmpeg"), ("ffprobe", "ffprobe"), ("node", "node")),
        "python_modules": (("PIL", "pillow"), ("moviepy", "moviepy"), ("google.genai", "google-genai")),
        "env_vars": (("GEMINI_API_KEY", "GEMINI_API_KEY"),),
    },
    "docs-data": {
        "binaries": (),
        "python_modules": (
            ("pandas", "pandas"),
            ("numpy", "numpy"),
            ("openpyxl", "openpyxl"),
            ("duckdb", "duckdb"),
            ("matplotlib", "matplotlib"),
            ("seaborn", "seaborn"),
            ("plotly", "plotly"),
            ("pypdf", "pypdf"),
            ("pdfplumber", "pdfplumber"),
            ("docx", "python-docx"),
            ("pptx", "python-pptx"),
            ("reportlab", "reportlab"),
        ),
    },
}
PLACEHOLDER_SECRET_RE = re.compile(
    r"(?:-----BEGIN [A-Z ]+PRIVATE KEY-----|(?<![A-Za-z0-9])(?:sk-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AIza[0-9A-Za-z_-]{20,}|AKIA[0-9A-Z]{16}))"
)
DRIVE_LETTER_RE = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/]")
PLACEHOLDER_GUIDE: Dict[str, Dict[str, str]] = {
    "{{PROJECT_NAME}}": {
        "group": "Identity & Language",
        "description": "Short project name",
        "example": "Acme Billing API",
    },
    "{{PROJECT_OBJECTIVE}}": {
        "group": "Identity & Language",
        "description": "1-2 sentence goal describing what the project does",
        "example": "Build a reliable invoice API that never double-charges",
    },
    "{{CHAT_AND_ARTIFACTS_LANGUAGE}}": {
        "group": "Identity & Language",
        "description": "Preferred language for chat replies and artifacts/",
        "example": "English (or Thai)",
    },
    "{{TECH_STACK}}": {
        "group": "Stack & Folders",
        "description": "Primary languages, frameworks, and databases",
        "example": "Python 3.12, FastAPI, PostgreSQL",
    },
    "{{SRC_DIR}}": {
        "group": "Stack & Folders",
        "description": "Main source directory (enables Pre-Action Backup guard)",
        "example": "src/",
    },
    "{{TEST_DIR}}": {
        "group": "Stack & Folders",
        "description": "Automated test directory",
        "example": "tests/",
    },
    "{{PROTECTED_PATHS}}": {
        "group": "Stack & Folders",
        "description": "Comma-separated folders/files requiring backup + /approve",
        "example": "src/, config/, AGENTS.md, .agents/",
    },
    "{{HIGH_BLAST_RADIUS_MODULES}}": {
        "group": "Stack & Folders",
        "description": "Core files where a bug impacts the whole project",
        "example": "src/config.py, src/auth/jwt.py",
    },
    "{{NAMING_CONVENTIONS}}": {
        "group": "Stack & Folders",
        "description": "File and code naming style",
        "example": "Python snake_case/PascalCase; TS camelCase/PascalCase",
    },
    "{{INSTALL_COMMAND}}": {
        "group": "Project Commands",
        "description": "Command to install project dependencies",
        "example": "pip install -r requirements.txt (or npm ci)",
    },
    "{{RUN_COMMAND}}": {
        "group": "Project Commands",
        "description": "Command to run the app locally",
        "example": "python main.py (or npm run dev)",
    },
    "{{BUILD_COMMAND}}": {
        "group": "Project Commands",
        "description": "Command to build/compile (or N/A if none)",
        "example": "npm run build (or N/A)",
    },
    "{{TEST_COMMAND}}": {
        "group": "Project Commands",
        "description": "Command to run automated tests",
        "example": "pytest (or npm test)",
    },
    "{{LINT_COMMAND}}": {
        "group": "Project Commands",
        "description": "Command to run linter/type checks",
        "example": "ruff check . (or npm run lint)",
    },
    "{{DOMAIN_CONSTRAINTS}}": {
        "group": "Guardrails",
        "description": "Hard business or regulatory rules never to break",
        "example": "Never round currency mid-calculation; keep PII encrypted",
    },
    "{{NEVER_CUT_LIST}}": {
        "group": "Guardrails",
        "description": "Critical checks, tests, or safeguards that must never be weakened",
        "example": "Auth middleware, input validation, audit logging",
    },
    "{{FORBIDDEN_COMMAND_REGEX}}": {
        "group": "Optional Extras",
        "description": "Optional extra regex of shell commands to block in workflow_hooks.py",
        "example": "drop\\s+database|terraform\\s+destroy",
    },
    "{{TASK_1_NAME}}": {
        "group": "Project Tasks",
        "description": "Name of recurring project task #1",
        "example": "Add API Endpoint",
    },
    "{{TASK_1_OBJECTIVE}}": {
        "group": "Project Tasks",
        "description": "Goal of project task #1",
        "example": "Implement route, schema validation, and unit test",
    },
    "{{TASK_1_ACCEPTANCE}}": {
        "group": "Project Tasks",
        "description": "Pass condition for project task #1",
        "example": "Tests pass with 200/400 coverage and zero lint warnings",
    },
    "{{TASK_2_NAME}}": {
        "group": "Project Tasks",
        "description": "Name of recurring project task #2",
        "example": "Fix Bug Safely",
    },
    "{{TASK_2_OBJECTIVE}}": {
        "group": "Project Tasks",
        "description": "Goal of project task #2",
        "example": "Reproduce failure, fix root cause, add regression test",
    },
    "{{TASK_2_ACCEPTANCE}}": {
        "group": "Project Tasks",
        "description": "Pass condition for project task #2",
        "example": "Regression test fails before fix and passes after",
    },
    "{{TASK_3_NAME}}": {
        "group": "Project Tasks",
        "description": "Name of recurring project task #3",
        "example": "Release Preparation",
    },
    "{{TASK_3_OBJECTIVE}}": {
        "group": "Project Tasks",
        "description": "Goal of project task #3",
        "example": "Verify build, changelog, and health checks before release",
    },
    "{{TASK_3_ACCEPTANCE}}": {
        "group": "Project Tasks",
        "description": "Pass condition for project task #3",
        "example": "All checks Exit 0 and version numbers stay synced",
    },
    "{{WORKFLOW_TARGET_GLOB}}": {
        "group": "Workflows & Optional MCP",
        "description": "File glob scanned by .agents/workflows/project_fanout.py",
        "example": "src/**/*.py",
    },
    "{{MCP_SERVER_NAME}}": {
        "group": "Optional Extras",
        "description": "Optional MCP server label in mcp_config.example.json",
        "example": "my-project-mcp",
    },
    "{{MCP_STDIO_COMMAND}}": {
        "group": "Optional Extras",
        "description": "Optional local stdio command in mcp_config.example.json",
        "example": "npx -y @example/mcp-server",
    },
    "{{MCP_HTTP_URL}}": {
        "group": "Optional Extras",
        "description": "Optional remote HTTP MCP URL in mcp_config.example.json",
        "example": "https://mcp.example.com/sse",
    },
}
VALID_SWARM_POOLS: Tuple[str, ...] = ("gemini-first", "claude-first", "gemini-only")
DEFAULT_SWARM_POOL = "gemini-first"
SWARM_TRIGGER_PRESETS: Dict[str, Dict[str, Any]] = {
    "standard": {
        "preset": "standard",
        "min_files": 11,
        "min_disjoint_streams": 2,
        "require_disjoint_ownership": True,
        "min_fallback_quota_pct": 20,
    },
    "conservative": {
        "preset": "conservative",
        "min_files": 20,
        "min_disjoint_streams": 3,
        "require_disjoint_ownership": True,
        "min_fallback_quota_pct": 30,
    },
    "aggressive": {
        "preset": "aggressive",
        "min_files": 6,
        "min_disjoint_streams": 2,
        "require_disjoint_ownership": True,
        "min_fallback_quota_pct": 20,
    },
}
IGNORED_SCAN_DIRS = {
    ".git",
    ".agents",
    "artifacts",
    "backup",
    "manual",
    "ref",
    "node_modules",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    "dist",
    "build",
    ".next",
    ".nuxt",
    "target",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "tmp",
    "temp",
    "logs",
    "coverage",
    "htmlcov",
    ".tox",
    ".conda",
    "vendor",
    "third_party",
}
WORKFLOW_OWNED_TOP_FILES = {
    "AGENTS.md",
    "QUICK_GUIDE_EN.md",
    "QUICK_GUIDE_TH.md",
    "MANUAL_EN.md",
    "MANUAL_TH.md",
    "CAPABILITIES_GUIDE_EN.md",
    "CAPABILITIES_GUIDE_TH.md",
    "install.py",
    ".gitignore",
    ".gitattributes",
    "LICENSE",
}
STARTER_KIT_DOC_FILES = {"README.md", "CHANGELOG.md", "CONTRIBUTING.md"}
STARTER_KIT_DOC_MARKER = "Antigravity Agent Workflow with Auto-Swarm"
AUTO_FEATURE_KEYS: Tuple[str, ...] = (
    "auto_swarm",
    "auto_boost",
    "auto_learn",
    "auto_fix",
    "auto_sibling_recheck",
)
AUTO_FEATURE_PRESETS: Dict[str, Dict[str, bool]] = {
    "minimal": {
        "auto_swarm": False,
        "auto_boost": False,
        "auto_learn": False,
        "auto_fix": False,
        "auto_sibling_recheck": False,
    },
    "balanced": {
        "auto_swarm": False,
        "auto_boost": True,
        "auto_learn": False,
        "auto_fix": True,
        "auto_sibling_recheck": False,
    },
    "full": {
        "auto_swarm": True,
        "auto_boost": True,
        "auto_learn": True,
        "auto_fix": True,
        "auto_sibling_recheck": True,
    },
}
SHA256_HEX_RE = re.compile(r"^[0-9a-fA-F]{64}$")
CONVERSATION_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
PROTECTED_OUTPUT_EXACT = {"AGENTS.md", ".agents/hooks.json", ".agents/version.json"}
PROTECTED_OUTPUT_PREFIXES: Tuple[str, ...] = (
    ".agents/rules/",
    ".agents/agents/",
    ".agents/skills/",
    ".agents/scripts/",
    ".agents/workflows/",
    ".agents/templates/",
    ".agents/ck/",
    "backup/",
    "Ref/",
)
SRC_DIR_PLACEHOLDER = "{{SRC_DIR}}"


_PROCESS_LOCK_GUARD = threading.Lock()
_PROCESS_LOCKS: Dict[str, threading.Lock] = {}


def _get_thread_lock(lock_path: Path) -> threading.Lock:
    key = str(lock_path.resolve())
    with _PROCESS_LOCK_GUARD:
        lock = _PROCESS_LOCKS.get(key)
        if lock is None:
            lock = threading.Lock()
            _PROCESS_LOCKS[key] = lock
        return lock


@contextlib.contextmanager
def _file_lock(lock_path: Path, timeout_sec: float = 10.0) -> Iterator[None]:
    if _is_junction_or_symlink(lock_path.parent) or _is_junction_or_symlink(lock_path):
        raise ValueError(f"Refusing file lock through symlink/junction: {lock_path}")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    thread_lock = _get_thread_lock(lock_path)
    with thread_lock:
        fh = None
        for attempt in range(5):
            try:
                fh = lock_path.open("a+b")
                break
            except PermissionError:
                if os.name != "nt" or attempt >= 4:
                    raise
                time.sleep(0.02 * (attempt + 1))
        assert fh is not None
        with fh:
            locked = False
            deadline = time.monotonic() + timeout_sec
            if os.name == "nt":
                import msvcrt

                while True:
                    try:
                        fh.seek(0)
                        msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                        locked = True
                        break
                    except OSError:
                        if time.monotonic() >= deadline:
                            raise
                        time.sleep(0.01)
            else:
                import fcntl

                while True:
                    try:
                        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                        locked = True
                        break
                    except OSError:
                        if time.monotonic() >= deadline:
                            raise
                        time.sleep(0.01)
            try:
                yield
            finally:
                if locked:
                    try:
                        if os.name == "nt":
                            import msvcrt

                            fh.seek(0)
                            msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
                        else:
                            import fcntl

                            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
                    except OSError:
                        pass


def _atomic_write_text(path: Path, content: str) -> None:
    if _is_junction_or_symlink(path.parent) or _is_junction_or_symlink(path):
        raise ValueError(f"Refusing atomic write through symlink/junction: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
            fh.flush()
            try:
                os.fsync(fh.fileno())
            except OSError:
                pass
        for attempt in range(5):
            try:
                os.replace(tmp_name, path)
                break
            except PermissionError:
                if os.name != "nt" or attempt >= 4:
                    raise
                time.sleep(0.02 * (attempt + 1))
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def _load_context_json(root: Path, strict: bool = False) -> Dict[str, Any]:
    ck_path = root / ".agents" / "ck" / "context.json"
    if _is_junction_or_symlink(ck_path) or _is_junction_or_symlink(ck_path.parent):
        if strict:
            raise ValueError(f"Refusing to access context.json through symlink/junction: {ck_path}")
        return {}
    if not ck_path.is_file():
        return {}
    try:
        loaded = json.loads(ck_path.read_text(encoding="utf-8"))
        if not isinstance(loaded, dict):
            if strict:
                raise ValueError(f"Invalid context.json schema in {ck_path}: expected JSON object.")
            return {}
        return loaded
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        if strict:
            raise ValueError(f"Corrupted or unreadable context.json ({ck_path}): {exc}") from exc
        return {}


def _is_save_diff_enabled(root: Path) -> bool:
    try:
        ck = _load_context_json(root, strict=True)
    except ValueError as exc:
        print(f"[Context Warning] Fail-closed save_diff=False: {exc}", file=sys.stderr)
        return False
    val = ck.get("save_diff")
    if isinstance(val, bool):
        return val
    return True


def _is_auto_feature_enabled(root: Path, key: str, default: bool = True) -> bool:
    try:
        ck = _load_context_json(root, strict=True)
    except ValueError as exc:
        print(f"[Context Warning] Fail-closed {key}=False: {exc}", file=sys.stderr)
        return False
    af = ck.get("auto_features")
    if isinstance(af, dict):
        if isinstance(af.get(key), bool):
            return bool(af[key])
        return bool(AUTO_FEATURE_PRESETS["balanced"].get(key, default))
    return default


def _resolve_auto_features(
    existing_ck: Dict[str, Any],
    auto_preset: Optional[str] = None,
    auto_overrides: Optional[Dict[str, Optional[bool]]] = None,
) -> Dict[str, bool]:
    if auto_preset is not None:
        preset_id = auto_preset.strip().lower()
        if preset_id not in AUTO_FEATURE_PRESETS:
            raise ValueError(
                f"Invalid auto preset '{auto_preset}'. Expected one of: {', '.join(AUTO_FEATURE_PRESETS)}"
            )
        resolved = dict(AUTO_FEATURE_PRESETS[preset_id])
    elif isinstance(existing_ck.get("auto_features"), dict):
        resolved = dict(AUTO_FEATURE_PRESETS["balanced"])
        for k in AUTO_FEATURE_KEYS:
            v = existing_ck["auto_features"].get(k)
            if isinstance(v, bool):
                resolved[k] = v
    else:
        resolved = dict(AUTO_FEATURE_PRESETS["balanced"])

    if auto_overrides:
        for k, v in auto_overrides.items():
            if k not in AUTO_FEATURE_KEYS:
                raise ValueError(f"Unknown auto feature key: {k}")
            if v is not None:
                resolved[k] = bool(v)
    return {k: bool(resolved[k]) for k in AUTO_FEATURE_KEYS}


def _resolve_swarm_pool(
    existing_ck: Dict[str, Any],
    swarm_pool: Optional[str] = None,
) -> str:
    if swarm_pool is not None:
        pool_id = swarm_pool.strip().lower()
        if pool_id not in VALID_SWARM_POOLS:
            raise ValueError(
                f"Invalid swarm pool '{swarm_pool}'. Expected one of: {', '.join(VALID_SWARM_POOLS)}"
            )
        return pool_id
    existing_pool = existing_ck.get("swarm_pool")
    if isinstance(existing_pool, str) and existing_pool.strip().lower() in VALID_SWARM_POOLS:
        return existing_pool.strip().lower()
    return DEFAULT_SWARM_POOL


def _resolve_swarm_criteria(
    existing_ck: Dict[str, Any],
    swarm_trigger: Optional[str] = None,
    min_files: Optional[int] = None,
    min_streams: Optional[int] = None,
    min_quota: Optional[int] = None,
) -> Dict[str, Any]:
    if swarm_trigger is not None:
        trig_id = swarm_trigger.strip().lower()
        if trig_id not in SWARM_TRIGGER_PRESETS:
            raise ValueError(
                f"Invalid swarm trigger preset '{swarm_trigger}'. Expected one of: {', '.join(SWARM_TRIGGER_PRESETS)}"
            )
        resolved = dict(SWARM_TRIGGER_PRESETS[trig_id])
    elif isinstance(existing_ck.get("swarm_criteria"), dict):
        resolved = dict(SWARM_TRIGGER_PRESETS["standard"])
        prev = existing_ck["swarm_criteria"]
        if isinstance(prev.get("preset"), str) and prev["preset"] in (*SWARM_TRIGGER_PRESETS.keys(), "custom"):
            resolved["preset"] = prev["preset"]
        for key in ("min_files", "min_disjoint_streams", "min_fallback_quota_pct"):
            val = prev.get(key)
            if isinstance(val, int) and not isinstance(val, bool):
                resolved[key] = val
        if isinstance(prev.get("require_disjoint_ownership"), bool):
            resolved["require_disjoint_ownership"] = prev["require_disjoint_ownership"]
    else:
        resolved = dict(SWARM_TRIGGER_PRESETS["standard"])

    overridden = False
    if min_files is not None:
        if min_files < 2:
            raise ValueError(f"swarm min_files must be >= 2 (got {min_files})")
        resolved["min_files"] = int(min_files)
        overridden = True
    if min_streams is not None:
        if min_streams < 2:
            raise ValueError(f"swarm min_disjoint_streams must be >= 2 (got {min_streams})")
        resolved["min_disjoint_streams"] = int(min_streams)
        overridden = True
    if min_quota is not None:
        if min_quota < 0 or min_quota > 90:
            raise ValueError(f"swarm min_fallback_quota_pct must be between 0 and 90 (got {min_quota})")
        resolved["min_fallback_quota_pct"] = int(min_quota)
        overridden = True
    if overridden:
        matched_preset = None
        for pname, pcfg in SWARM_TRIGGER_PRESETS.items():
            if (
                resolved["min_files"] == pcfg["min_files"]
                and resolved["min_disjoint_streams"] == pcfg["min_disjoint_streams"]
                and resolved["min_fallback_quota_pct"] == pcfg["min_fallback_quota_pct"]
            ):
                matched_preset = pname
                break
        resolved["preset"] = matched_preset or "custom"
    return resolved


def should_trigger_swarm(
    modified_files: Sequence[str],
    disjoint_streams: int = 1,
    fallback_quota_pct: Optional[int] = None,
    repo_root: Optional[Path] = None,
) -> Tuple[bool, str]:
    root = (repo_root or REPO_ROOT).resolve()
    if not _is_auto_feature_enabled(root, "auto_swarm", default=False):
        return False, "auto_swarm is disabled in .agents/ck/context.json"
    ck = _load_context_json(root)
    criteria = _resolve_swarm_criteria(ck)
    min_files = int(criteria["min_files"])
    min_streams = int(criteria["min_disjoint_streams"])
    min_quota = int(criteria["min_fallback_quota_pct"])
    if fallback_quota_pct is not None and fallback_quota_pct < min_quota:
        return (
            False,
            f"fallback/sole pool quota {fallback_quota_pct}% is below minimum threshold ({min_quota}%)",
        )
    meaningful = _collect_meaningful_paths(modified_files)
    if len(meaningful) >= min_files:
        return True, f"{len(meaningful)} non-artifact files >= min_files ({min_files})"
    if disjoint_streams >= min_streams:
        return True, f"{disjoint_streams} disjoint streams >= min_disjoint_streams ({min_streams})"
    return (
        False,
        f"below swarm criteria ({len(meaningful)}/{min_files} files, {disjoint_streams}/{min_streams} disjoint streams)",
    )


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _format_rfc3339_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _format_basic_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def _sanitize_slug(text: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", text.strip())
    return cleaned.strip("_") or "backup"


def _normalize_rel_path(file_path: str, target_root: Path) -> str:
    candidate = Path(file_path)
    if not candidate.is_absolute():
        candidate = target_root / candidate
    resolved = candidate.resolve()
    return resolved.relative_to(target_root.resolve()).as_posix()


def _validate_conversation_id(conversation_id: Optional[str]) -> str:
    conv_id = (conversation_id or "").strip()
    if conv_id and (
        conv_id in (".", "..")
        or ".." in conv_id
        or not CONVERSATION_ID_RE.match(conv_id)
    ):
        raise ValueError(
            f"Invalid conversation_id '{conv_id}': expected 1-128 characters matching [A-Za-z0-9._-] without '..'."
        )
    return conv_id


def _norm_case_path(path_str: str) -> str:
    if os.name == "nt" or sys.platform == "darwin":
        return path_str.casefold()
    return path_str


def _resolve_safe_output_path(raw_path: Path, repo_root: Path) -> Path:
    raw_str = str(raw_path).strip()
    after_drive = raw_str[2:] if re.match(r"^[A-Za-z]:", raw_str) else raw_str
    if ":" in after_drive or "\x00" in raw_str:
        raise ValueError(f"Refusing unsafe output path: {raw_path}")
    root = repo_root.resolve()
    candidate = raw_path if raw_path.is_absolute() else root / raw_path
    if _has_ancestor_link_or_junction(candidate, root):
        raise ValueError(f"Refusing symlink output path: {raw_path}")
    resolved = candidate.resolve()
    try:
        rel = resolved.relative_to(root).as_posix()
    except ValueError as exc:
        raise ValueError(f"Refusing output path outside repo root: {raw_path}") from exc
    if os.name == "nt":
        rel = "/".join(p if p in (".", "..") else p.rstrip(". ") for p in rel.split("/"))
    rel_cmp = _norm_case_path(rel)
    if rel_cmp in {_norm_case_path(p) for p in PROTECTED_OUTPUT_EXACT} or any(
        rel_cmp == _norm_case_path(p.rstrip("/")) or rel_cmp.startswith(_norm_case_path(p))
        for p in PROTECTED_OUTPUT_PREFIXES
    ):
        raise ValueError(f"Refusing to overwrite protected path: {rel}")
    if rel_cmp.startswith(_norm_case_path("artifacts/")) and resolved.name.lower() == "readme.md":
        raise ValueError(f"Refusing to overwrite artifacts catalog file: {rel}")
    return resolved


def _has_ancestor_link_or_junction(path: Path, base: Path) -> bool:
    cur = path
    while True:
        if _is_junction_or_symlink(cur):
            return True
        try:
            if cur == base or cur.parent == cur:
                break
        except OSError:
            return True
        cur = cur.parent
    return False


def _read_text_bounded(path: Path, max_bytes: int = 262144) -> str:
    try:
        with path.open("rb") as fh:
            raw = fh.read(max_bytes)
        return raw.decode("utf-8", errors="replace")
    except OSError:
        return ""


DIFF_CREDENTIAL_EQ_RE = re.compile(
    r"(?i)(\b[A-Za-z0-9_]*(?:password|passwd|pwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token|refresh[_-]?token|client[_-]?secret|private[_-]?key|token)['\"]?\s*=\s*)(?:\"([^\"\r\n]{4,})\"|'([^'\r\n]{4,})'|([^\s'\"`,;}{()\[\]]{8,}))"
)
DIFF_CREDENTIAL_COLON_QUOTED_RE = re.compile(
    r"(?i)(['\"]?[A-Za-z0-9_]*(?:password|passwd|pwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token|refresh[_-]?token|client[_-]?secret|private[_-]?key|token)['\"]?\s*:\s*)(?:\"([^\"\r\n]{4,})\"|'([^'\r\n]{4,})')"
)
DIFF_CREDENTIAL_COLON_UNQUOTED_RE = re.compile(
    r"(?i)^([ +-]?[ \t]*['\"]?[A-Za-z0-9_.-]*(?:password|passwd|pwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token|refresh[_-]?token|client[_-]?secret|private[_-]?key|token)['\"]?[ \t]*:[ \t]*)([^#\r\n]+)(#[^\r\n]*)?$"
)
DIFF_PEM_BEGIN_RE = re.compile(r"^([ +-]?)\s*-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")
DIFF_PEM_END_RE = re.compile(r"-----END [A-Z0-9 ]*PRIVATE KEY-----")
DIFF_PEM_HEADER_RE = re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")
DIFF_PEM_INLINE_RE = re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*")
DIFF_STRUCTURAL_HEADER_RE = re.compile(r"^(?:diff --git |--- |\+\+\+ |@@ )")
DIFF_MINUS_PATH_RE = re.compile(r"^--- (?:a/)?(.+)$")
DIFF_PLUS_PATH_RE = re.compile(r"^\+\+\+ (?:b/)?(.+)$")
DIFF_GIT_HEADER_RE = re.compile(r"^diff --git a/.+ b/(.+)$")


def _is_yaml_or_env_diff_path(path_str: str) -> bool:
    if not path_str:
        return True
    cleaned = path_str.strip().strip('"').strip("'").replace("\\", "/")
    name = cleaned.rsplit("/", 1)[-1].lower()
    if name == ".env" or name.startswith(".env.") or name.endswith(".env"):
        return True
    return name.endswith((".yml", ".yaml"))


def _inline_pem_continues_multiline(raw_line: str) -> bool:
    if DIFF_PEM_END_RE.search(raw_line):
        return False
    stripped_body = raw_line[1:].lstrip() if raw_line[:1] in ("+", "-", " ") else raw_line.lstrip()
    if stripped_body.startswith(("#", "//")):
        return False
    m_hdr = DIFF_PEM_HEADER_RE.search(raw_line)
    if not m_hdr:
        return False
    prefix = raw_line[: m_hdr.start()]
    after = raw_line[m_hdr.end() :]
    open_quote: Optional[str] = None
    idx = 0
    plen = len(prefix)
    while idx < plen:
        ch = prefix[idx]
        if open_quote is None:
            if prefix[idx : idx + 3] in ("'''", '"""'):
                open_quote = prefix[idx : idx + 3]
                idx += 3
                continue
            if ch in ('"', "'", "`"):
                open_quote = ch
                idx += 1
                continue
        else:
            if len(open_quote) == 3:
                if prefix[idx : idx + 3] == open_quote:
                    open_quote = None
                    idx += 3
                    continue
                if ch == "\\":
                    idx += 2
                    continue
            else:
                if ch == "\\":
                    idx += 2
                    continue
                if ch == open_quote:
                    open_quote = None
                    idx += 1
                    continue
        idx += 1
    if open_quote == "'''":
        return not bool(re.search(r"(?<!\\)(?:\\\\)*'''", after))
    if open_quote == '"""':
        return not bool(re.search(r'(?<!\\)(?:\\\\)*"""', after))
    if open_quote == "`":
        return not bool(re.search(r"(?<!\\)(?:\\\\)*`", after))
    if open_quote == '"':
        return not bool(re.search(r'(?<!\\)(?:\\\\)*"', after))
    if open_quote == "'":
        return not bool(re.search(r"(?<!\\)(?:\\\\)*'", after))
    return True


def _redact_secrets_in_diff(diff_text: str) -> Tuple[str, List[str]]:
    matched_kinds: List[str] = []

    def _mark(kind: str) -> None:
        if kind not in matched_kinds:
            matched_kinds.append(kind)

    out_lines: List[str] = []
    in_pem_block = False
    current_diff_path = ""
    pending_minus_path = ""
    for raw_line in diff_text.splitlines():
        m_git = DIFF_GIT_HEADER_RE.match(raw_line)
        if m_git:
            current_diff_path = m_git.group(1).strip()
            pending_minus_path = ""
        else:
            m_minus = DIFF_MINUS_PATH_RE.match(raw_line)
            if m_minus:
                minus_target = m_minus.group(1).strip()
                pending_minus_path = "" if minus_target == "/dev/null" else minus_target
            else:
                m_plus = DIFF_PLUS_PATH_RE.match(raw_line)
                if m_plus:
                    plus_target = m_plus.group(1).strip()
                    current_diff_path = pending_minus_path if plus_target == "/dev/null" else plus_target
                    pending_minus_path = ""
        if in_pem_block:
            if DIFF_STRUCTURAL_HEADER_RE.match(raw_line):
                in_pem_block = False
            else:
                prefix = raw_line[0] if raw_line[:1] in ("+", "-", " ") else ""
                out_lines.append(f"{prefix}[REDACTED_PRIVATE_KEY_LINE]")
                if DIFF_PEM_END_RE.search(raw_line):
                    in_pem_block = False
                continue
        m_begin = DIFF_PEM_BEGIN_RE.match(raw_line)
        if m_begin:
            _mark("private_key_block")
            in_pem_block = not bool(DIFF_PEM_END_RE.search(raw_line))
            out_lines.append(f"{m_begin.group(1)}[REDACTED_PRIVATE_KEY_BLOCK]")
            continue

        line = raw_line
        if not DIFF_STRUCTURAL_HEADER_RE.match(line):
            if DIFF_PEM_INLINE_RE.search(line):
                _mark("private_key_block")
                if _inline_pem_continues_multiline(raw_line):
                    in_pem_block = True
                line = DIFF_PEM_INLINE_RE.sub("[REDACTED_PRIVATE_KEY_INLINE]", line)
            for label, pattern in LEARNING_SECRET_PATTERNS:
                if label in ("private_key_block", "credential_assignment"):
                    continue
                if pattern.search(line):
                    _mark(label)
                    line = pattern.sub("[REDACTED_SECRET]", line)
            def _sub_cred_eq(m: re.Match[str]) -> str:
                raw_val = (m.group(2) or m.group(3) or m.group(4) or "").strip()
                if raw_val.lower() in ("none", "null", "true", "false", "undefined") or raw_val.startswith(("os.", "env.", "process.")):
                    return m.group(0)
                _mark("credential_assignment")
                return f"{m.group(1)}'[REDACTED_SECRET]'"
            def _sub_cred_colon(m: re.Match[str]) -> str:
                raw_val = (m.group(2) or m.group(3) or "").strip()
                if raw_val.lower() in ("none", "null", "true", "false", "undefined") or raw_val.startswith(("os.", "env.", "process.")):
                    return m.group(0)
                _mark("credential_assignment")
                return f'{m.group(1)}"[REDACTED_SECRET]"'
            def _sub_cred_colon_unquoted(m: re.Match[str]) -> str:
                val_full = m.group(2) or ""
                raw_val = val_full.strip()
                if (
                    len(raw_val) < 6
                    or raw_val[0] in ("'", '"', "$", "!", "&", "*", "{", "[", "<", "|", ">")
                    or any(ch in raw_val for ch in ("(", ")", "[", "]", "{", "}", "|", ";", "<", ">"))
                    or re.search(r"(?:\s==\s|\s=\s|!=)", raw_val)
                    or ("=" in raw_val and not re.fullmatch(r"[A-Za-z0-9+/._-]+={0,2}", raw_val))
                    or raw_val.lower() in ("none", "null", "true", "false", "undefined", "string", "number", "boolean", "object", "unknown", "never", "secret", "changeme", "placeholder", "example", "redacted")
                    or raw_val.startswith(("os.", "env.", "process."))
                    or "{{" in raw_val
                    or "${" in raw_val
                ):
                    return m.group(0)
                _mark("credential_assignment")
                trailing_ws = val_full[len(val_full.rstrip()):]
                comment_part = m.group(3) or ""
                return f"{m.group(1)}[REDACTED_SECRET]{trailing_ws}{comment_part}"
            line = DIFF_CREDENTIAL_EQ_RE.sub(_sub_cred_eq, line)
            line = DIFF_CREDENTIAL_COLON_QUOTED_RE.sub(_sub_cred_colon, line)
            if _is_yaml_or_env_diff_path(current_diff_path):
                line = DIFF_CREDENTIAL_COLON_UNQUOTED_RE.sub(_sub_cred_colon_unquoted, line)
        out_lines.append(line)
    return ("\n".join(out_lines) + ("\n" if diff_text.endswith("\n") else "")), matched_kinds


def _resolve_contained_backup_file(bdir: Path, backup_name: str, rel_path: str) -> Path:
    if not backup_name or Path(backup_name).is_absolute():
        raise ValueError(f"Invalid backup_file for {rel_path}: {backup_name}")
    bdir_resolved = bdir.resolve()
    raw_src = bdir / Path(backup_name)
    if _is_junction_or_symlink(raw_src):
        raise ValueError(f"Refusing symlink backup_file for {rel_path}: {backup_name}")
    src = raw_src.resolve()
    try:
        src.relative_to(bdir_resolved)
    except ValueError as exc:
        raise ValueError(f"Refusing backup_file outside backup directory for {rel_path}: {backup_name}") from exc
    return src


def _normalize_protected_prefix(raw_dir: str, repo_root: Path) -> str:
    cleaned = raw_dir.strip().replace("\\", "/").strip("/")
    if not cleaned or "{{" in cleaned or "}}" in cleaned:
        raise ValueError(f"Invalid protected directory prefix: {raw_dir}")
    cand_path = Path(cleaned)
    if cand_path.is_absolute() or ".." in cand_path.parts:
        raise ValueError(f"Refusing protected directory outside repo root: {raw_dir}")
    root = repo_root.resolve()
    try:
        (root / cand_path).resolve().relative_to(root)
    except ValueError as exc:
        raise ValueError(f"Refusing protected directory outside repo root: {raw_dir}") from exc
    return f"{cleaned}/"


def run_backup(
    topic: str,
    files: List[str],
    desc: Optional[str] = None,
    repo_root: Optional[Path] = None,
    auto_prune_days: Optional[int] = BACKUP_MAX_RETENTION_DAYS,
) -> Path:
    """Creates backup/YYYYMMDDTHHMMSSffffffZ_<topic>/ with RFC 3339 UTC manifest.json and prunes backups older than 30 days."""
    root = (repo_root or REPO_ROOT).resolve()
    now = _utc_now()
    ts_basic = _format_basic_utc(now)
    ts_iso = _format_rfc3339_utc(now)
    slug = _sanitize_slug(topic)
    backup_base = root / "backup"
    if _is_junction_or_symlink(backup_base):
        raise ValueError(f"Refusing backup directory through symlink/junction: {backup_base}")
    backup_base.mkdir(parents=True, exist_ok=True)
    backup_dir = backup_base / f"{ts_basic}_{slug}"
    seq = 1
    while backup_dir.exists():
        backup_dir = backup_base / f"{ts_basic}_{seq:02d}_{slug}"
        seq += 1
    backup_dir.mkdir(parents=True, exist_ok=True)

    manifest_files: Dict[str, Dict[str, object]] = {}

    for raw_path in files:
        raw_cand = Path(raw_path)
        if not raw_cand.is_absolute():
            raw_cand = root / raw_cand
        if _is_junction_or_symlink(raw_cand):
            raise ValueError(f"Refusing to back up symlink/junction path: {raw_path}")
        rel_path = _normalize_rel_path(raw_path, root)
        src_path = root / rel_path
        if src_path.is_dir():
            raise ValueError(f"Refusing to back up directory path (pass explicit files): {rel_path}")
        if src_path.is_file():
            backup_rel = f"files/{rel_path}"
            dest_path = backup_dir / "files" / Path(rel_path)
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_path, dest_path)
            data = dest_path.read_bytes()
            manifest_files[rel_path] = {
                "status": "backed_up",
                "backup_file": backup_rel,
                "sha256": hashlib.sha256(data).hexdigest(),
                "size": len(data),
            }
        else:
            manifest_files[rel_path] = {"status": "absent"}

    manifest = {
        "project": root.name,
        "timestamp": ts_iso,
        "description": desc or f"Pre-Action Backup ({slug})",
        "files": manifest_files,
    }
    (backup_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"[Backup] Created {backup_dir.relative_to(root).as_posix()} ({len(manifest_files)} entries)")
    if auto_prune_days is not None:
        run_prune(keep_days=auto_prune_days, apply=True, repo_root=root, quiet_if_empty=True)
    return backup_dir


def _find_latest_backup(repo_root: Path) -> Path:
    backup_base = repo_root / "backup"
    if not backup_base.is_dir() or _is_junction_or_symlink(backup_base):
        raise FileNotFoundError(f"No backup directory found under {repo_root}")
    candidates = [
        d
        for d in backup_base.iterdir()
        if d.is_dir() and not _is_junction_or_symlink(d) and (d / "manifest.json").is_file()
    ]
    if not candidates:
        raise FileNotFoundError(f"No backup manifest.json found under {backup_base}")
    candidates.sort(key=lambda d: (_parse_backup_utc(d), d.name))
    return candidates[-1]


def _normalize_sibling_path(path_str: str) -> str:
    norm = re.sub(r"/+", "/", str(path_str or "").strip().replace("\\", "/"))
    while norm.startswith("./"):
        norm = norm[2:]
    if norm in ("", "."):
        return ""
    return norm.casefold()


def _collect_meaningful_paths(
    paths: Sequence[str],
    extra_ignored: Tuple[str, ...] = (),
) -> List[str]:
    ignored_lower = tuple(
        prefix.casefold() for prefix in (*SIBLING_RECHECK_IGNORED_PREFIXES, *extra_ignored)
    )
    seen: set[str] = set()
    meaningful: List[str] = []
    for raw in paths:
        norm = _normalize_sibling_path(raw)
        if not norm or any(norm.startswith(prefix) for prefix in ignored_lower):
            continue
        if norm in seen:
            continue
        seen.add(norm)
        meaningful.append(str(raw).strip().replace("\\", "/"))
    return meaningful


def should_suggest_sibling_recheck(
    changed_paths: Sequence[str],
    threshold: int = SIBLING_RECHECK_FILE_THRESHOLD,
) -> Tuple[bool, List[str]]:
    meaningful = _collect_meaningful_paths(changed_paths)
    return len(meaningful) >= threshold, meaningful


def _emit_sibling_recheck_hint(meaningful_count: int) -> None:
    print(
        f"[SiblingRecheck] {meaningful_count} non-artifact files changed "
        f"(>= {SIBLING_RECHECK_FILE_THRESHOLD}): consider asking the user via ask_question "
        "for an optional Similar Root-Cause / Sibling Re-check before closure "
        "(if selected, offer: Perform standard verification OR Continue fixing until "
        "the bug count reaches 0 and the pass rate reaches 100%).",
        file=sys.stderr,
    )


def run_diff(
    backup_dir: Optional[Path] = None,
    output: Optional[Path] = None,
    repo_root: Optional[Path] = None,
    force: bool = False,
    allow_external_backup: bool = False,
    print_stdout: bool = True,
) -> str:
    """Generates unified diff (-U1) against a Pre-Action Backup manifest (honoring save_diff preference)."""
    root = (repo_root or REPO_ROOT).resolve()
    skip_write = output is not None and not force and not _is_save_diff_enabled(root)
    if skip_write:
        print("[Diff] Skipped saving .diff file (save_diff=false in .agents/ck/context.json; pass --force to override).")
    backup_base_raw = root / "backup"
    if not allow_external_backup and _is_junction_or_symlink(backup_base_raw):
        if skip_write:
            return ""
        raise ValueError(f"Refusing backup directory through symlink/junction: {backup_base_raw}")
    backup_base = backup_base_raw.resolve()
    try:
        raw_bdir = (backup_dir if backup_dir.is_absolute() else root / backup_dir) if backup_dir else None
        if raw_bdir is not None and _is_junction_or_symlink(raw_bdir):
            raise ValueError(f"Refusing symlink/junction backup directory: {raw_bdir}")
        bdir = raw_bdir.resolve() if raw_bdir is not None else _find_latest_backup(root)
    except FileNotFoundError:
        if skip_write:
            return ""
        raise
    if not allow_external_backup:
        try:
            bdir.relative_to(backup_base)
        except ValueError as exc:
            raise ValueError(f"Refusing backup directory outside {backup_base}: {bdir}") from exc
    manifest_path = bdir / "manifest.json"
    if _is_junction_or_symlink(manifest_path) or not manifest_path.is_file():
        raise FileNotFoundError(f"Backup manifest not found: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or not isinstance(manifest.get("files"), dict):
        raise ValueError(f"Invalid manifest structure in {manifest_path}")

    diff_lines: List[str] = []
    changed_paths: List[str] = []
    for raw_rel, entry in manifest.get("files", {}).items():
        rel_path = str(raw_rel).replace("\\", "/")
        rel_obj = Path(rel_path)
        if not rel_path or rel_obj.is_absolute() or ".." in rel_obj.parts:
            raise ValueError(f"Refusing manifest path outside repo root: {rel_path}")
        raw_cur = root / rel_obj
        if _is_junction_or_symlink(raw_cur):
            raise ValueError(f"Refusing symlink/junction target during diff: {rel_path}")
        cur_file = raw_cur.resolve()
        try:
            cur_file.relative_to(root)
        except ValueError as exc:
            raise ValueError(f"Refusing manifest path outside repo root: {rel_path}") from exc
        if not isinstance(entry, dict):
            continue
        status = entry.get("status")
        old_lines: List[str] = []
        from_label = f"a/{rel_path}"
        if status == "backed_up":
            backup_name = str(entry.get("backup_file") or "")
            if not backup_name:
                raise FileNotFoundError(f"Missing backup_file entry for {rel_path}")
            bf = _resolve_contained_backup_file(bdir, backup_name, rel_path)
            if not bf.is_file():
                raise FileNotFoundError(f"Missing backup file for {rel_path}: {bf}")
            old_lines = bf.read_text(encoding="utf-8", errors="replace").splitlines()
        elif status == "absent":
            from_label = "/dev/null"

        new_lines: List[str] = []
        to_label = f"b/{rel_path}"
        if cur_file.is_file():
            new_lines = cur_file.read_text(encoding="utf-8", errors="replace").splitlines()
        else:
            to_label = "/dev/null"

        file_diff = list(
            difflib.unified_diff(
                old_lines,
                new_lines,
                fromfile=from_label,
                tofile=to_label,
                n=1,
                lineterm="",
            )
        )
        if file_diff:
            changed_paths.append(rel_path)
            if not skip_write:
                diff_lines.extend(file_diff)

    suggest_recheck, meaningful_changed = should_suggest_sibling_recheck(changed_paths)
    suggest_recheck = suggest_recheck and _is_auto_feature_enabled(root, "auto_sibling_recheck", default=False)
    if skip_write:
        if suggest_recheck:
            _emit_sibling_recheck_hint(len(meaningful_changed))
        return ""

    diff_text = ("\n".join(diff_lines) + "\n") if diff_lines else ""
    if diff_text:
        diff_text, redacted_kinds = _redact_secrets_in_diff(diff_text)
        if redacted_kinds:
            print(
                f"[Diff Security Warning] Redacted potential secret(s) in diff output: {', '.join(redacted_kinds)}",
                file=sys.stderr,
            )
    if output is not None:
        out_path = _resolve_safe_output_path(output, root)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(diff_text, encoding="utf-8")
        _register_diff_in_readme(
            out_path=out_path,
            root=root,
            diff_line_count=len(diff_lines),
            changed_count=len(changed_paths),
            backup_name=bdir.name,
        )
        display_out = out_path.relative_to(root).as_posix()
        print(f"[Diff] Wrote {len(diff_lines)} lines to {display_out}")
    elif diff_text:
        if print_stdout:
            print(diff_text, end="")
    elif print_stdout:
        print(f"[Diff] No differences vs {bdir.name}")

    if suggest_recheck:
        _emit_sibling_recheck_hint(len(meaningful_changed))
    return diff_text


def generate_backup_diff_text(
    backup_dir: Optional[Path] = None,
    repo_root: Optional[Path] = None,
) -> str:
    """Returns unified diff text against a backup manifest without printing to stdout."""
    return run_diff(
        backup_dir=backup_dir,
        output=None,
        repo_root=repo_root,
        force=True,
        print_stdout=False,
    )


def _summarize_tasks_for_context(root: Path) -> Optional[str]:
    tasks_path = root / ".agents" / "ck" / "tasks.json"
    if not tasks_path.is_file() or _is_junction_or_symlink(tasks_path):
        return None
    try:
        data = json.loads(tasks_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    items = data.get("tasks") if isinstance(data, dict) else None
    if not isinstance(items, list) or not items:
        return None
    counts = {"in_progress": 0, "blocked": 0, "pending": 0, "done": 0}
    active_ids: List[str] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        st = str(item.get("status") or "").strip()
        if st in counts:
            counts[st] += 1
        if st in ("in_progress", "blocked"):
            tid = " ".join(str(item.get("id") or "T-?").splitlines()).replace("`", "'")
            active_ids.append(f"`{tid}` ({st})")
    summary = (
        f"in_progress={counts['in_progress']} | blocked={counts['blocked']} | "
        f"pending={counts['pending']} | done={counts['done']}"
    )
    if active_ids:
        summary += f" — active: {', '.join(active_ids[:5])}"
    return summary


def _render_context_markdown(
    history_items: List[Dict[str, Any]],
    updated_at: str,
    task_summary: Optional[str] = None,
) -> str:
    lines = [
        "# Durable Context Checkpoints (Rolling 15 Snapshots)",
        "",
        f"- **Last Updated:** {updated_at}",
        f"- **Architecture:** Rolling FIFO Ring Buffer (max {MAX_CHECKPOINTS} checkpoints)",
        "- **Active Pointer:** `.agents/ck/context.json` (always reflects $t_0$)",
        "- **History:** `.agents/ck/history/` (O(1) context rollback)",
    ]
    if task_summary:
        lines.append(f"- **Active Tasks (`tasks.json`):** {task_summary}")
    lines.extend([
        "",
        "---",
        "",
        "## Recent Trajectory (Latest 15 Turns)",
        "",
        "| Checkpoint | Time (UTC) | Active Objective | Files | Status |",
        "|---|---|---|---|---|",
    ])
    def _clean_cell(val: Any) -> str:
        return " ".join(str(val).splitlines()).replace("|", "\\|").replace("`", "'")

    for idx, item in enumerate(history_items):
        if not isinstance(item, dict):
            continue
        label = "**$t_0$ (Current)**" if idx == 0 else f"**$t_{{-{idx}}}$**"
        ts_raw = _clean_cell(item.get("saved_at", ""))
        time_part = ts_raw.split("T", 1)[1] if "T" in ts_raw else ts_raw
        obj = _clean_cell(item.get("active_objective", "-"))
        raw_touched = item.get("touched_files")
        touched = raw_touched if isinstance(raw_touched, list) else []
        if touched:
            first = f"`{_clean_cell(touched[0])}`"
            extra = f" (+{len(touched) - 1} more)" if len(touched) > 1 else ""
            files_col = f"{first}{extra}"
        else:
            files_col = "-"
        status = _clean_cell(item.get("status", "-"))
        lines.append(f"| {label} | `{time_part}` | {obj} | {files_col} | {status} |")
    lines.append("")
    return "\n".join(lines)


def save_checkpoint(
    objective: str,
    status: str = "COMPLETED",
    touched_files: Optional[List[str]] = None,
    key_decisions: Optional[List[str]] = None,
    pending_next_steps: Optional[List[str]] = None,
    active_handoff: Optional[str] = None,
    source_conversation_id: Optional[str] = None,
    repo_root: Optional[Path] = None,
) -> Path:
    """Saves a checkpoint snapshot using RFC 3339 UTC microsecond precision and Rolling 15 FIFO."""
    root = (repo_root or REPO_ROOT).resolve()
    ck_dir = root / ".agents" / "ck"
    history_dir = ck_dir / "history"
    if _has_ancestor_link_or_junction(history_dir, root):
        raise ValueError(f"Refusing checkpoint write through symlink/junction: {history_dir}")
    history_dir.mkdir(parents=True, exist_ok=True)

    with _file_lock(ck_dir / ".context.lock"):
        now = _utc_now()
        saved_at = _format_rfc3339_utc(now)
        stamp = _format_basic_utc(now)

        existing_ck = _load_context_json(root, strict=True)
        payload: Dict[str, Any] = {
            "schema_version": "1.2.0",
            "saved_at": saved_at,
            "project": root.name,
            "active_objective": objective,
            "status": status,
            "key_decisions": key_decisions or [],
            "touched_files": touched_files or [],
            "pending_next_steps": pending_next_steps or [],
        }
        for pref_key in PERSISTENT_CONTEXT_KEYS:
            if pref_key in existing_ck:
                payload[pref_key] = existing_ck[pref_key]
        if active_handoff:
            payload["active_handoff"] = active_handoff
        if source_conversation_id:
            payload["source_conversation_id"] = source_conversation_id.strip()

        # Monotonic ISO 8601 UTC microsecond + 4-digit sequence prevents collisions and FIFO self-deletion.
        prefix = f"context_{stamp}_"
        same_tick = sorted(history_dir.glob(f"{prefix}*.json"))
        next_seq = 0
        if same_tick:
            tail = same_tick[-1].stem.rsplit("_", 1)[-1]
            if tail.isdigit():
                next_seq = int(tail) + 1
        history_file = history_dir / f"{prefix}{next_seq:04d}.json"

        serialized_payload = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
        _atomic_write_text(history_file, serialized_payload)

        all_history = sorted(history_dir.glob("context_*.json"))
        while len(all_history) > MAX_CHECKPOINTS:
            drop_idx = 1 if all_history[0] == history_file else 0
            victim = all_history.pop(drop_idx)
            if not _is_junction_or_symlink(victim):
                victim.unlink(missing_ok=True)

        _atomic_write_text(ck_dir / "context.json", serialized_payload)

        recent_items: List[Dict[str, Any]] = []
        for path in reversed(all_history):
            try:
                recent_items.append(json.loads(path.read_text(encoding="utf-8")))
            except (OSError, json.JSONDecodeError):
                continue

        _atomic_write_text(
            ck_dir / "CONTEXT.md",
            _render_context_markdown(recent_items, saved_at, task_summary=_summarize_tasks_for_context(root)),
        )
        return history_file


def _insert_readme_bullet(readme_path: Path, bullet: str, default_heading: str = "# Conversations Vault") -> None:
    if _is_junction_or_symlink(readme_path) or _is_junction_or_symlink(readme_path.parent):
        raise ValueError(f"Refusing README update through symlink/junction: {readme_path}")
    readme_path.parent.mkdir(parents=True, exist_ok=True)
    if not readme_path.exists():
        _atomic_write_text(readme_path, f"{default_heading}\n\n{bullet}\n")
        return
    lines = readme_path.read_text(encoding="utf-8").splitlines()
    insert_idx = 0
    for idx, line in enumerate(lines):
        if line.lstrip().startswith("# "):
            insert_idx = idx + 1
            break
    new_lines = lines[:insert_idx] + ["", bullet]
    tail = lines[insert_idx:]
    if tail and tail[0].strip() != "":
        new_lines.append("")
    new_lines.extend(tail)
    _atomic_write_text(readme_path, "\n".join(new_lines).rstrip() + "\n")


def run_log_turn(
    title: str,
    summary: str,
    objective: Optional[str] = None,
    status: str = "COMPLETED",
    touched: Optional[List[str]] = None,
    decisions: Optional[List[str]] = None,
    next_steps: Optional[List[str]] = None,
    test_status: Optional[str] = None,
    role: str = "[👑 @lead]",
    conversation_id: Optional[str] = None,
    criteria: Optional[List[str]] = None,
    repo_root: Optional[Path] = None,
) -> Dict[str, str]:
    """Appends a turn record, updates Conversations/README.md, and saves a checkpoint."""
    root = (repo_root or REPO_ROOT).resolve()
    conv_id = _validate_conversation_id(conversation_id)
    now = _utc_now()
    date_str = now.strftime("%Y-%m-%d")
    ymd = now.strftime("%Y%m%d")

    conv_dir = root / "artifacts" / "Conversations" / date_str
    conv_file = conv_dir / f"{ymd}_conversations.md"
    if _has_ancestor_link_or_junction(conv_file, root):
        raise ValueError(f"Refusing conversation log write through symlink/junction: {conv_file}")
    conv_dir.mkdir(parents=True, exist_ok=True)

    touched_list = touched or []
    decisions_list = decisions or []
    next_list = next_steps or []
    criteria_list = [str(c).strip() for c in (criteria or []) if str(c).strip()]
    _assert_no_secrets(
        title,
        summary,
        objective,
        status,
        role,
        test_status,
        *touched_list,
        *decisions_list,
        *next_list,
        *criteria_list,
    )
    effective_test_status = test_status or "No tests executed in this turn"

    entry_lines = [
        f"## Topic: {title}",
        f"- **Primary Intake:** `{role}`",
        f"- **Test Status:** {effective_test_status}",
    ]
    if touched_list:
        entry_lines.append("- **Touched Files:**")
        for item in touched_list:
            entry_lines.append(f"  - `{item}`")
    entry_lines.extend(["", "### Summary", summary])
    if criteria_list:
        entry_lines.extend(["", "### Acceptance Criteria"])
        for crit in criteria_list:
            entry_lines.append(f"- {crit}")
    if decisions_list:
        entry_lines.extend(["", "### Key Decisions"])
        for dec in decisions_list:
            entry_lines.append(f"- {dec}")
    if next_list:
        entry_lines.extend(["", "### Next Steps"])
        for nxt in next_list:
            entry_lines.append(f"- {nxt}")

    entry_block = "\n".join(entry_lines) + "\n"
    if conv_file.exists():
        existing = conv_file.read_text(encoding="utf-8").rstrip()
        updated = f"{existing}\n\n---\n\n{entry_block}" if existing else entry_block
    else:
        updated = f"# Conversation Log ({date_str})\n\n{entry_block}"
    _atomic_write_text(conv_file, updated)

    readme_path = root / "artifacts" / "Conversations" / "README.md"
    safe_title = re.sub(r"[\r\n]+", " ", str(title)).strip().replace("[", r"\[").replace("]", r"\]")
    safe_summary = re.sub(r"[\r\n]+", " ", str(summary)).strip()
    bullet = f"- {date_str} — {role}: [{safe_title}](./{date_str}/{ymd}_conversations.md) — {safe_summary}"
    _insert_readme_bullet(readme_path, bullet)

    history_file = save_checkpoint(
        objective=objective or title,
        status=status,
        touched_files=touched_list,
        key_decisions=decisions_list,
        pending_next_steps=next_list,
        source_conversation_id=conv_id or None,
        repo_root=root,
    )
    adr_reminder = False
    if _touched_triggers_adr_reminder(touched_list):
        adr_summary = _summarize_adr_catalog(root)
        if adr_summary["latest_date"] != date_str:
            adr_reminder = True
            _safe_print(
                "[ADR Reminder] Major/architectural change or multiple minor changes (>=3 files) detected without a same-day ADR in artifacts/project-memory/. "
                'Run: python .agents/scripts/workflow_ops.py adr --title "<title>" --context "<why>" --decision "<what>"'
            )

    print(
        f"[LogTurn] Updated {conv_file.relative_to(root).as_posix()} "
        f"and {readme_path.relative_to(root).as_posix()}"
    )
    return {
        "conversation_file": str(conv_file),
        "readme_file": str(readme_path),
        "checkpoint_file": str(history_file),
        "adr_reminder": "true" if adr_reminder else "false",
    }


def _clean_handoff_inline(value: Any) -> str:
    cleaned = re.sub(r"[\r\n]+", " ", str(value or "")).strip()
    return cleaned.replace("```", "'''")


def _clean_handoff_block(value: Any) -> str:
    return str(value or "").replace("```", "'''")


def run_handoff(
    objective: str,
    summary: Optional[str] = None,
    completed: Optional[List[str]] = None,
    settled: Optional[List[str]] = None,
    next_steps: Optional[List[str]] = None,
    blockers: Optional[List[str]] = None,
    touched: Optional[List[str]] = None,
    conversation_id: Optional[str] = None,
    criteria: Optional[List[str]] = None,
    repo_root: Optional[Path] = None,
) -> Dict[str, str]:
    """Generates a new-window handoff packet (.agents/ck/HANDOFF.md + artifacts/handoffs/) and marks HANDOFF_READY."""
    root = (repo_root or REPO_ROOT).resolve()
    now = _utc_now()
    ts_iso = _format_rfc3339_utc(now)
    ts_basic = _format_basic_utc(now)
    date_str = now.strftime("%Y-%m-%d")

    completed_raw = completed or []
    settled_raw = settled or []
    next_raw = next_steps or ["Continue from the active objective after verifying disk state"]
    blockers_raw = blockers or []
    touched_raw = touched or []
    criteria_raw = [str(c).strip() for c in (criteria or []) if str(c).strip()]
    _assert_no_secrets(
        objective,
        summary,
        *completed_raw,
        *settled_raw,
        *next_raw,
        *blockers_raw,
        *touched_raw,
        *criteria_raw,
    )

    safe_objective = _clean_handoff_inline(objective)
    safe_summary = _clean_handoff_block(summary) if summary else None
    completed_list = [_clean_handoff_inline(item) for item in completed_raw]
    settled_list = [_clean_handoff_inline(item) for item in settled_raw]
    next_list = [_clean_handoff_inline(item) for item in next_raw]
    blockers_list = [_clean_handoff_inline(item) for item in blockers_raw]
    touched_list = [_clean_handoff_inline(item).replace("`", "'") for item in touched_raw]
    criteria_list = [_clean_handoff_inline(item) for item in criteria_raw]

    handoff_dir = root / "artifacts" / "handoffs" / date_str
    if _has_ancestor_link_or_junction(handoff_dir, root):
        raise ValueError(f"Refusing handoff write through symlink/junction: {handoff_dir}")
    handoff_dir.mkdir(parents=True, exist_ok=True)
    handoff_file = handoff_dir / f"{ts_basic}_handoff.md"
    seq = 1
    while handoff_file.exists():
        handoff_file = handoff_dir / f"{ts_basic}_{seq:02d}_handoff.md"
        seq += 1
    if _is_junction_or_symlink(handoff_file):
        raise ValueError(f"Refusing handoff write through symlink/junction: {handoff_file}")

    conv_id = _validate_conversation_id(conversation_id)
    lines: List[str] = [
        "# Session Handoff Packet",
        "",
        f"- **Generated (UTC):** `{ts_iso}`",
        f"- **Project:** `{root.name}`",
        f"- **Active Objective:** {safe_objective}",
        "- **Status:** `HANDOFF_READY` *(verify disk state before editing; handoff never equals `/approve`)*",
    ]
    if conv_id:
        lines.extend(
            [
                f"- **Source Conversation ID:** `{conv_id}` ([Open source conversation](conversation://{conv_id}))",
                f"- **Source Transcript Path:** `<appDataDir>/brain/{conv_id}/.system_generated/logs/transcript.jsonl` *(read only this transcript when deeper prior context is needed — no need to search unrelated chats)*",
            ]
        )
    lines.append("")
    if safe_summary:
        lines.extend(["## Context Summary", safe_summary, ""])
    lines.append("## Completed & Verified")
    lines.extend([f"- {item}" for item in completed_list] or ["- None recorded"])
    if criteria_list:
        lines.extend(["", "## Acceptance Criteria"])
        lines.extend([f"- {item}" for item in criteria_list])
    lines.extend(["", "## Key Touched Files"])
    lines.extend([f"- `{item}`" for item in touched_list] or ["- None recorded"])
    lines.extend(["", "## Session-Settled Decisions (`session-settled:`)"])
    lines.extend([f"- {item}" for item in settled_list] or ["- None recorded"])
    lines.extend(["", "## Pending Next Steps"])
    lines.extend([f"- {item}" for item in next_list])
    active_task_lines = _summarize_handoff_tasks(root)
    if active_task_lines:
        lines.extend(["", "## Active & Priority Tasks"])
        lines.extend([f"- {item}" for item in active_task_lines])
    lines.extend(["", "## Open Risks, Blockers & Untested Scope"])
    lines.extend([f"- {item}" for item in blockers_list] or ["- None recorded"])
    starter_lines = [
        "Resume from handoff: read `.agents/ck/HANDOFF.md`, `.agents/ck/context.json`, and the top 3 lines of `artifacts/Conversations/README.md`.",
        f"Active objective: {safe_objective}",
    ]
    if conv_id:
        starter_lines.append(
            f"Source Conversation ID: `{conv_id}` — inspect only this conversation's transcript if deeper context is needed."
        )
    starter_lines.append("Verify current files on disk before proposing edits (handoff status is not /approve).")
    lines.extend(
        [
            "",
            "## Ready-to-Paste New-Window Starter Prompt",
            "```text",
            *starter_lines,
            "```",
            "",
        ]
    )
    content = "\n".join(lines)
    _atomic_write_text(handoff_file, content)

    active_pointer = root / ".agents" / "ck" / "HANDOFF.md"
    if _has_ancestor_link_or_junction(active_pointer, root):
        raise ValueError(f"Refusing HANDOFF.md write through symlink/junction: {active_pointer}")
    active_pointer.parent.mkdir(parents=True, exist_ok=True)
    _atomic_write_text(active_pointer, content)

    handoffs_readme = root / "artifacts" / "handoffs" / "README.md"
    rel_from_cat = handoff_file.relative_to(root / "artifacts" / "handoffs").as_posix()
    safe_obj_label = safe_objective.replace("[", r"\[").replace("]", r"\]")
    bullet = f"- {date_str} (`{ts_iso}`) — [{safe_obj_label}](./{rel_from_cat})"
    _insert_readme_bullet(handoffs_readme, bullet, default_heading="# Session Handoffs Vault")

    root_art_readme = root / "artifacts" / "README.md"
    if root_art_readme.is_file() and not _has_ancestor_link_or_junction(root_art_readme, root):
        art_text = root_art_readme.read_text(encoding="utf-8")
        if "handoffs" not in art_text:
            art_text = art_text.rstrip() + "\n- [handoffs](./handoffs/README.md) — New-window session handoff packets (`/handoff`)\n"
            _atomic_write_text(root_art_readme, art_text)

    history_file = save_checkpoint(
        objective=safe_objective,
        status="HANDOFF_READY",
        touched_files=touched_list,
        key_decisions=settled_list,
        pending_next_steps=next_list,
        active_handoff=".agents/ck/HANDOFF.md",
        source_conversation_id=conv_id or None,
        repo_root=root,
    )
    rel_handoff = handoff_file.relative_to(root).as_posix()
    print(f"[Handoff] Created {rel_handoff} and updated .agents/ck/HANDOFF.md")
    return {
        "handoff_file": str(handoff_file),
        "active_handoff": str(active_pointer),
        "checkpoint_file": str(history_file),
    }


CHAT_LANG_PLACEHOLDER = "{{CHAT_AND_ARTIFACTS_LANGUAGE}}"


def _placeholder_target_files(root: Path) -> List[Path]:
    root_resolved = root.resolve()
    candidates: List[Path] = []
    agents_md = root / "AGENTS.md"
    if agents_md.is_file():
        candidates.append(agents_md)
    for folder, pattern in (
        (root / ".agents" / "rules", "*.md"),
        (root / ".agents" / "agents", "*.md"),
        (root / ".agents" / "skills", "*/SKILL.md"),
        (root / ".agents" / "workflows", "*"),
        (root / ".agents" / "templates", "*.json"),
    ):
        if folder.is_dir() and not _is_junction_or_symlink(folder):
            candidates.extend(sorted(p for p in folder.glob(pattern) if p.is_file()))
    hooks_py = root / ".agents" / "scripts" / "workflow_hooks.py"
    if hooks_py.is_file():
        candidates.append(hooks_py)
    for extra_file in (
        root / ".agents" / "ck" / "context.json",
        root / "artifacts" / "README.md",
    ):
        if extra_file.is_file():
            candidates.append(extra_file)
    targets: List[Path] = []
    for p in candidates:
        if _is_junction_or_symlink(p):
            continue
        try:
            p.resolve().relative_to(root_resolved)
        except (OSError, ValueError):
            continue
        targets.append(p)
    return targets


_META_LANG_DOC_RE = re.compile(
    r"(?:(?:where|when|if|spot\s+unfilled|unfilled|missing|check(?:s|ing)?|placeholder|token|replace|replacing)\s+[(`'\"]?\{\{CHAT_AND_ARTIFACTS_LANGUAGE\}\}[`'\"]?"
    r"|[(`'\"]?\{\{CHAT_AND_ARTIFACTS_LANGUAGE\}\}[`'\"]?\s+(?:is\s+(?:still\s+)?unfilled|unfilled|placeholder|token))",
    re.IGNORECASE,
)


def _replace_configured_language(
    text: str,
    old_lang: Optional[str],
    new_lang: str,
    target_path: Optional[Path] = None,
) -> str:
    protected: List[str] = []

    def _stash(m: re.Match[str]) -> str:
        protected.append(m.group(0))
        return f"\x00META_LANG_DOC_{len(protected) - 1}\x00"

    effective_new = _escape_placeholder_for_file(target_path, new_lang) if target_path is not None else new_lang
    effective_old = (
        _escape_placeholder_for_file(target_path, old_lang)
        if (old_lang and target_path is not None)
        else old_lang
    )
    masked = _META_LANG_DOC_RE.sub(_stash, text)
    updated = masked.replace(CHAT_LANG_PLACEHOLDER, effective_new)
    for idx, original in enumerate(protected):
        updated = updated.replace(f"\x00META_LANG_DOC_{idx}\x00", original)
    if effective_old and effective_old != effective_new:
        pattern = re.compile(
            r"(everyday \*\*`|accessible `|in `|Lang:\s*)"
            + re.escape(effective_old)
            + r"(`(?:\*\*)?|\b)"
        )
        updated = pattern.sub(lambda m: f"{m.group(1)}{effective_new}{m.group(2)}", updated)
    return updated


def run_set_language(
    language: str,
    repo_root: Optional[Path] = None,
    create_backup: bool = True,
    plugin_dest: Optional[Path] = None,
) -> Dict[str, Any]:
    """Configures or permanently updates chat/artifacts language across AGENTS.md and workflow files (with Pre-Action Backup)."""
    lang = _validate_placeholder_value(CHAT_LANG_PLACEHOLDER, language)

    root = (repo_root or REPO_ROOT).resolve()
    existing_ck = _load_context_json(root, strict=True)
    old_lang = (
        existing_ck["chat_language"].strip()
        if isinstance(existing_ck.get("chat_language"), str) and existing_ck["chat_language"].strip()
        else None
    )

    candidates: List[Tuple[Path, str]] = []
    for p in _placeholder_target_files(root):
        if p.name == "workflow_hooks.py":
            continue
        raw = p.read_text(encoding="utf-8", errors="replace")
        replaced = _replace_configured_language(raw, old_lang, lang, target_path=p)
        if replaced != raw:
            _validate_rendered_file_syntax(p, replaced)
            candidates.append((p, replaced))

    updated_rel = [p.relative_to(root).as_posix() for p, _ in candidates]
    backup_dir: Optional[Path] = None
    if updated_rel and create_backup:
        backup_dir = run_backup(
            topic="set_language",
            files=updated_rel,
            desc=f"Configure chat/artifacts language to {lang}",
            repo_root=root,
        )

    ck_path = root / ".agents" / "ck" / "context.json"
    ck_pending_text: Optional[str] = None
    for path, new_text in candidates:
        if path == ck_path:
            ck_pending_text = new_text
            continue
        _atomic_write_text(path, new_text)

    with _file_lock(ck_path.parent / ".context.lock"):
        if ck_pending_text is not None:
            _atomic_write_text(ck_path, ck_pending_text)
        ck = _load_context_json(root, strict=True)
        ck["chat_language"] = lang
        _atomic_write_text(ck_path, json.dumps(ck, indent=2, ensure_ascii=False) + "\n")

    try:
        sync_context_plugin_language(lang, dest=plugin_dest, repo_root=root)
    except OSError as exc:
        print(f"[Plugin] Skipped context-meter language sync: {exc}", file=sys.stderr)

    print(f"[Language] Set chat/artifacts language to '{lang}' across {len(updated_rel)} file(s).")
    return {
        "language": lang,
        "updated_files": updated_rel,
        "backup_dir": str(backup_dir) if backup_dir else None,
    }


def _parse_bool_toggle(value: str) -> bool:
    norm = value.strip().lower()
    if norm in ("on", "true", "yes", "1", "enable", "enabled"):
        return True
    if norm in ("off", "false", "no", "0", "disable", "disabled"):
        return False
    raise ValueError(f"Invalid boolean toggle '{value}' (expected on/off or true/false).")


def run_setup(
    language: Optional[str] = None,
    profile: Optional[str] = None,
    save_diff: Optional[bool] = None,
    src_dir: Optional[str] = None,
    protect_dirs: Optional[Sequence[str]] = None,
    auto_preset: Optional[str] = None,
    auto_features: Optional[Dict[str, Optional[bool]]] = None,
    swarm_pool: Optional[str] = None,
    swarm_trigger: Optional[str] = None,
    swarm_min_files: Optional[int] = None,
    swarm_min_streams: Optional[int] = None,
    swarm_min_quota: Optional[int] = None,
    amber_policy: Optional[str] = None,
    dry_run: bool = False,
    repo_root: Optional[Path] = None,
    create_backup: bool = True,
    plugin_dest: Optional[Path] = None,
) -> Dict[str, Any]:
    """Runs first-time or reconfiguration setup: language, workflow profile, protected dirs, optional .diff, auto-feature toggles, gated Tier 2 swarm pool/criteria, and --dry-run preview."""
    root = (repo_root or REPO_ROOT).resolve()
    existing_ck = _load_context_json(root, strict=True)
    old_lang = (
        existing_ck["chat_language"].strip()
        if isinstance(existing_ck.get("chat_language"), str) and existing_ck["chat_language"].strip()
        else None
    )

    lang: Optional[str] = None
    if language is not None:
        lang = _validate_placeholder_value(CHAT_LANG_PLACEHOLDER, language)
    elif old_lang:
        lang = old_lang

    profile_data: Optional[Dict[str, Any]] = None
    profile_id: Optional[str] = None
    if profile is not None:
        profile_id = profile.strip().lower()
        if profile_id not in VALID_WORKFLOW_PROFILES:
            raise ValueError(
                f"Invalid profile '{profile}'. Expected one of: {', '.join(VALID_WORKFLOW_PROFILES)}"
            )
        profile_path = root / ".agents" / "templates" / "profiles" / f"{profile_id}.json"
        if _has_ancestor_link_or_junction(profile_path, root):
            raise ValueError(f"Refusing symlink or junction workflow profile template: {profile_path}")
        if not profile_path.is_file():
            raise FileNotFoundError(f"Workflow profile template not found: {profile_path}")
        profile_data = json.loads(profile_path.read_text(encoding="utf-8"))
        if not isinstance(profile_data, dict) or not isinstance(profile_data.get("files"), dict):
            raise ValueError(f"Invalid workflow profile template structure: {profile_path}")

    effective_save_diff: bool
    if save_diff is not None:
        effective_save_diff = bool(save_diff)
    elif isinstance(existing_ck.get("save_diff"), bool):
        effective_save_diff = bool(existing_ck["save_diff"])
    elif profile_data is not None and isinstance(profile_data.get("default_save_diff"), bool):
        effective_save_diff = bool(profile_data["default_save_diff"])
    else:
        effective_save_diff = True

    existing_prefixes = [
        str(p) for p in existing_ck.get("protected_prefixes", [])
        if isinstance(p, str) and p.strip() and "{{" not in p
    ] if isinstance(existing_ck.get("protected_prefixes"), list) else []
    configured_src_prefix: Optional[str] = None
    if src_dir is not None:
        configured_src_prefix = _normalize_protected_prefix(src_dir, root)
        if configured_src_prefix not in existing_prefixes:
            existing_prefixes.append(configured_src_prefix)
    for raw_pdir in protect_dirs or ():
        norm_pdir = _normalize_protected_prefix(raw_pdir, root)
        if norm_pdir not in existing_prefixes:
            existing_prefixes.append(norm_pdir)
    if not existing_prefixes:
        if profile_id in ("coding", "all-in-one"):
            existing_prefixes.append("src/")
        elif profile_id == "visual-video":
            existing_prefixes.extend(["scenes/", "assets/"])
        elif profile_id == "docs-data":
            existing_prefixes.append("data/")

    profile_files_map: Dict[str, str] = {}
    if profile_data is not None:
        for raw_k, raw_v in profile_data["files"].items():
            if not isinstance(raw_k, str) or not isinstance(raw_v, str):
                raise ValueError(f"Invalid profile entry type for {raw_k!r}: key and content must be strings")
            if "\\" in raw_k or not PROFILE_FILE_ALLOWLIST_RE.fullmatch(raw_k):
                raise ValueError(
                    f"Refusing disallowed profile target path '{raw_k}' "
                    "(only .agents/agents/<name>.md and .agents/skills/<name>/SKILL.md allowed)"
                )
            profile_files_map[raw_k] = raw_v

    for rel_key in profile_files_map:
        raw_dest = root / rel_key
        if _has_ancestor_link_or_junction(raw_dest, root):
            raise ValueError(f"Refusing to overwrite symlink or junction during setup: {rel_key}")
        dest = raw_dest.resolve()
        try:
            dest.relative_to(root)
        except ValueError as exc:
            raise ValueError(f"Refusing profile path outside repo root: {rel_key}") from exc

    saved_placeholders: Dict[str, str] = {}
    raw_saved_ph = existing_ck.get("placeholder_values")
    if isinstance(raw_saved_ph, dict):
        for rk, rv in raw_saved_ph.items():
            if not isinstance(rk, str) or not isinstance(rv, str):
                continue
            try:
                tok = _normalize_placeholder_token(rk)
                if tok in OPTIONAL_PLACEHOLDERS:
                    continue
                saved_placeholders[tok] = _validate_placeholder_value(tok, rv)
            except ValueError:
                continue

    lang_updates: List[Tuple[Path, str]] = []
    for p in _placeholder_target_files(root):
        if p.name == "workflow_hooks.py":
            continue
        raw = p.read_text(encoding="utf-8", errors="replace")
        updated_text = _replace_configured_language(raw, old_lang, lang, target_path=p) if lang else raw
        if configured_src_prefix and SRC_DIR_PLACEHOLDER in updated_text:
            updated_text = updated_text.replace(
                SRC_DIR_PLACEHOLDER, _escape_placeholder_for_file(p, configured_src_prefix)
            )
        if updated_text != raw:
            _validate_rendered_file_syntax(p, updated_text)
            lang_updates.append((p, updated_text))

    rendered_profile_files: Dict[str, str] = {}
    for rel_key, content in profile_files_map.items():
        dest = root / rel_key
        rendered = _replace_configured_language(content, old_lang, lang, target_path=dest) if lang else content
        for tok, val in saved_placeholders.items():
            if tok == CHAT_LANG_PLACEHOLDER:
                continue
            if configured_src_prefix and tok == SRC_DIR_PLACEHOLDER:
                continue
            if tok in rendered:
                rendered = rendered.replace(tok, _escape_placeholder_for_file(dest, val))
        if configured_src_prefix and SRC_DIR_PLACEHOLDER in rendered:
            rendered = rendered.replace(
                SRC_DIR_PLACEHOLDER, _escape_placeholder_for_file(dest, configured_src_prefix)
            )
        _validate_rendered_file_syntax(dest, rendered)
        rendered_profile_files[rel_key] = rendered

    touched_rel_set = set(profile_files_map.keys())
    touched_rel_set.update(p.relative_to(root).as_posix() for p, _ in lang_updates)
    ck_path = root / ".agents" / "ck" / "context.json"
    ck_path_cmp = _norm_case_path(ck_path.resolve().as_posix())
    if ck_path.is_file():
        touched_rel_set.add(ck_path.relative_to(root).as_posix())
    touched_rel = sorted(touched_rel_set)

    pre_auto_features = _resolve_auto_features(
        existing_ck,
        auto_preset=auto_preset,
        auto_overrides=auto_features,
    )
    pre_swarm_pool: Optional[str] = None
    pre_swarm_criteria: Optional[Dict[str, Any]] = None
    if pre_auto_features.get("auto_swarm"):
        pre_swarm_pool = _resolve_swarm_pool(existing_ck, swarm_pool=swarm_pool)
        pre_swarm_criteria = _resolve_swarm_criteria(
            existing_ck,
            swarm_trigger=swarm_trigger,
            min_files=swarm_min_files,
            min_streams=swarm_min_streams,
            min_quota=swarm_min_quota,
        )

    effective_profile_name = profile_id or str(existing_ck.get("workflow_profile") or "coding")
    effective_amber_policy: str
    if amber_policy is not None:
        cleaned_ap = amber_policy.strip().lower()
        if cleaned_ap not in VALID_AMBER_POLICIES:
            raise ValueError(
                f"Invalid --amber-policy '{amber_policy}'. Expected one of: {', '.join(VALID_AMBER_POLICIES)}"
            )
        effective_amber_policy = cleaned_ap
    elif isinstance(existing_ck.get("amber_policy"), str) and existing_ck["amber_policy"].strip().lower() in VALID_AMBER_POLICIES:
        effective_amber_policy = existing_ck["amber_policy"].strip().lower()
    else:
        effective_amber_policy = DEFAULT_AMBER_POLICY
    if dry_run:
        enabled_auto = [k for k in AUTO_FEATURE_KEYS if pre_auto_features.get(k)]
        print(
            f"[Setup Dry-Run] lang='{lang or 'unset'}', profile='{effective_profile_name}', "
            f"save_diff={effective_save_diff}, amber_policy='{effective_amber_policy}', "
            f"auto=[{','.join(enabled_auto) or 'none'}], "
            f"protected={existing_prefixes}, would_update={len(touched_rel)} file(s)."
        )
        return {
            "dry_run": True,
            "language": lang,
            "profile": effective_profile_name,
            "save_diff": effective_save_diff,
            "amber_policy": effective_amber_policy,
            "auto_features": pre_auto_features,
            "swarm_pool": pre_swarm_pool,
            "swarm_criteria": pre_swarm_criteria,
            "protected_prefixes": existing_prefixes,
            "setup_completed": bool(existing_ck.get("setup_completed")),
            "updated_files": touched_rel,
            "backup_dir": None,
        }

    backup_dir: Optional[Path] = None
    if touched_rel and create_backup:
        backup_dir = run_backup(
            topic="initial_setup",
            files=touched_rel,
            desc=f"Initial setup (lang={lang or 'keep'}, profile={profile_id or 'keep'}, save_diff={effective_save_diff})",
            repo_root=root,
        )

    ck_pending_text: Optional[str] = None
    for rel_key, rendered in rendered_profile_files.items():
        dest = root / rel_key
        if _norm_case_path(dest.resolve().as_posix()) == ck_path_cmp:
            ck_pending_text = rendered
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        _atomic_write_text(dest, rendered)

    for path, new_text in lang_updates:
        rel_key = path.relative_to(root).as_posix()
        if rel_key in profile_files_map:
            continue
        if _norm_case_path(path.resolve().as_posix()) == ck_path_cmp:
            ck_pending_text = new_text
            continue
        _atomic_write_text(path, new_text)

    with _file_lock(ck_path.parent / ".context.lock"):
        if ck_pending_text is not None:
            _atomic_write_text(ck_path, ck_pending_text)
        ck = _load_context_json(root, strict=True)
        if lang:
            ck["chat_language"] = lang
        if profile_id:
            ck["workflow_profile"] = profile_id
        elif "workflow_profile" not in ck:
            ck["workflow_profile"] = "coding"
        if existing_prefixes:
            ck["protected_prefixes"] = existing_prefixes
        effective_auto_features = _resolve_auto_features(
            ck,
            auto_preset=auto_preset,
            auto_overrides=auto_features,
        )
        swarm_enabled = bool(effective_auto_features.get("auto_swarm"))
        effective_swarm_pool: Optional[str] = None
        effective_swarm_criteria: Optional[Dict[str, Any]] = None
        if swarm_enabled:
            effective_swarm_pool = _resolve_swarm_pool(ck, swarm_pool=swarm_pool)
            effective_swarm_criteria = _resolve_swarm_criteria(
                ck,
                swarm_trigger=swarm_trigger,
                min_files=swarm_min_files,
                min_streams=swarm_min_streams,
                min_quota=swarm_min_quota,
            )
            ck["swarm_pool"] = effective_swarm_pool
            ck["swarm_criteria"] = effective_swarm_criteria
        else:
            ck.pop("swarm_pool", None)
            ck.pop("swarm_criteria", None)

        ck["save_diff"] = effective_save_diff
        ck["amber_policy"] = effective_amber_policy
        ck["auto_features"] = effective_auto_features
        ck["setup_completed"] = True
        if ck.get("post_upgrade_placeholders_pending") and not scan_placeholders(
            repo_root=root, include_optional=False, profile=ck["workflow_profile"]
        ):
            ck["post_upgrade_placeholders_pending"] = False
        _atomic_write_text(ck_path, json.dumps(ck, indent=2, ensure_ascii=False) + "\n")

    if ck.get("chat_language"):
        try:
            sync_context_plugin_language(ck.get("chat_language"), dest=plugin_dest, repo_root=root)
        except OSError as exc:
            print(f"[Plugin] Skipped context-meter language sync: {exc}", file=sys.stderr)

    enabled_auto = [k for k in AUTO_FEATURE_KEYS if effective_auto_features.get(k)]
    auto_summary = ",".join(enabled_auto) if enabled_auto else "none"
    swarm_note = ""
    if swarm_enabled and effective_swarm_pool and effective_swarm_criteria:
        swarm_note = (
            f", swarm_pool='{effective_swarm_pool}', "
            f"swarm_trigger='{effective_swarm_criteria['preset']}'"
            f"(>={effective_swarm_criteria['min_files']}f|>={effective_swarm_criteria['min_disjoint_streams']}s)"
        )
    print(
        f"[Setup] Configured lang='{ck.get('chat_language', 'unset')}', "
        f"profile='{ck['workflow_profile']}', save_diff={ck['save_diff']}, "
        f"auto=[{auto_summary}]{swarm_note} ({len(touched_rel)} file(s) updated)."
    )
    print(
        "[Next Step] Once installation is complete, use /plan to begin project planning, "
        "or /grill-me to elicit requirements step-by-step."
    )
    return {
        "language": ck.get("chat_language"),
        "profile": ck["workflow_profile"],
        "save_diff": ck["save_diff"],
        "amber_policy": ck.get("amber_policy", DEFAULT_AMBER_POLICY),
        "auto_features": effective_auto_features,
        "swarm_pool": effective_swarm_pool,
        "swarm_criteria": effective_swarm_criteria,
        "protected_prefixes": ck.get("protected_prefixes", []),
        "setup_completed": True,
        "updated_files": touched_rel,
        "backup_dir": str(backup_dir) if backup_dir else None,
    }


def _sanitize_scanned_value(text: Any, max_len: int = 160) -> str:
    cleaned = re.sub(r"[\x00-\x1f\x7f-\x9f]+", " ", str(text or ""))
    cleaned = cleaned.replace("{{", "(").replace("}}", ")").replace("<", "(").replace(">", ")").replace("```", "'''")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if len(cleaned) > max_len:
        return cleaned[: max(1, max_len - 3)].rstrip() + "..."
    return cleaned


def _filter_scanned_secret(val: str) -> str:
    if not val:
        return ""
    try:
        _assert_no_secrets(val)
    except ValueError:
        return ""
    return val


def _parse_pyproject_basic(pyproject_path: Path) -> Tuple[str, str, List[str]]:
    raw = pyproject_path.read_text(encoding="utf-8", errors="replace")
    name = ""
    desc = ""
    deps: List[str] = []
    try:
        import tomllib

        data = tomllib.loads(raw)
        proj = data.get("project") if isinstance(data.get("project"), dict) else {}
        poetry = data.get("tool", {}).get("poetry", {}) if isinstance(data.get("tool"), dict) else {}
        name = str(proj.get("name") or poetry.get("name") or "").strip()
        desc = str(proj.get("description") or poetry.get("description") or "").strip()
        for item in proj.get("dependencies", []) if isinstance(proj.get("dependencies"), list) else []:
            deps.append(str(item).lower())
        if isinstance(proj.get("optional-dependencies"), dict):
            for grp in proj["optional-dependencies"].values():
                if isinstance(grp, list):
                    deps.extend(str(x).lower() for x in grp)
        if isinstance(poetry.get("dependencies"), dict):
            deps.extend(str(k).lower() for k in poetry["dependencies"].keys())
        if isinstance(data.get("tool"), dict):
            for tname in data["tool"].keys():
                deps.append(str(tname).lower())
        return name, desc, deps
    except Exception:
        pass

    m_name = re.search(r'(?m)^\s*name\s*=\s*["\']([^"\']+)["\']', raw)
    if m_name:
        name = m_name.group(1).strip()
    m_desc = re.search(r'(?m)^\s*description\s*=\s*["\']([^"\']+)["\']', raw)
    if m_desc:
        desc = m_desc.group(1).strip()
    in_deps_section = False
    in_deps_list = False
    for line in raw.splitlines():
        stripped = line.split("#", 1)[0].strip()
        if not stripped:
            continue
        m_sec = re.match(r"^\[([^\]]+)\]$", stripped)
        if m_sec:
            sec_name = m_sec.group(1).strip().lower()
            in_deps_list = False
            in_deps_section = sec_name in ("project.optional-dependencies", "tool.poetry.dependencies")
            if sec_name.startswith("tool."):
                tool_part = sec_name.split(".", 2)[1]
                deps.append(tool_part)
            continue
        if re.match(r"^(?:dependencies|optional-dependencies)\s*=\s*\[", stripped, re.IGNORECASE):
            in_deps_list = True
        if in_deps_list:
            for m_pkg in re.finditer(r'["\']([A-Za-z0-9][A-Za-z0-9._-]*)', stripped):
                deps.append(m_pkg.group(1).lower())
            if "]" in stripped:
                in_deps_list = False
        elif in_deps_section:
            m_kv = re.match(r"^([A-Za-z0-9][A-Za-z0-9._-]*)\s*=", stripped)
            if m_kv:
                deps.append(m_kv.group(1).lower())
            for m_pkg in re.finditer(r'["\']([A-Za-z0-9][A-Za-z0-9._-]*)', stripped):
                deps.append(m_pkg.group(1).lower())
    return name, desc, deps


def _parse_python_dep_names(raw_text: str) -> set[str]:
    names: set[str] = set()
    for line in raw_text.splitlines():
        cleaned = line.split("#", 1)[0].strip()
        if not cleaned or cleaned.startswith("-"):
            continue
        m = re.match(r"^([A-Za-z0-9][A-Za-z0-9._-]*)", cleaned)
        if m:
            names.add(m.group(1).lower().replace("_", "-"))
    return names


def _is_starter_kit_doc(path: Path) -> bool:
    if path.name not in STARTER_KIT_DOC_FILES:
        return False
    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            head = fh.read(1024)
    except OSError:
        return False
    return STARTER_KIT_DOC_MARKER in head


def _extract_readme_summary(readme_path: Path) -> str:
    if not readme_path.is_file() or _is_junction_or_symlink(readme_path) or _is_starter_kit_doc(readme_path):
        return ""
    text = _read_text_bounded(readme_path, max_bytes=65536)
    in_code = False
    for raw_line in text.splitlines()[:80]:
        line = raw_line.strip()
        if line.startswith("```"):
            in_code = not in_code
            continue
        if in_code or not line:
            continue
        if line.startswith(("#", ">", "![", "[![", "<", "|", "---", "***", "- ", "* ")):
            continue
        return _sanitize_scanned_value(_filter_scanned_secret(line), max_len=160)
    return ""


def _discover_venv_paths(root: Path, python_exe: Optional[str] = None) -> Tuple[List[str], List[str]]:
    root_resolved = root.resolve()
    site_dirs: List[str] = []
    bin_dirs: List[str] = []
    candidates: List[Path] = []
    if python_exe and python_exe.strip():
        py_path = Path(python_exe.strip())
        if not py_path.is_absolute():
            py_path = root_resolved / py_path
        try:
            py_parent = py_path.parent.resolve()
            if _norm_case_path(str(py_parent)) != _norm_case_path(str(root_resolved)):
                bin_dirs.append(str(py_parent))
                if py_parent.name.lower() in ("scripts", "bin"):
                    candidates.append(py_parent.parent)
        except OSError:
            pass
    for vname in (".venv", "venv"):
        vdir = root_resolved / vname
        if (
            vdir.is_dir()
            and not _is_junction_or_symlink(vdir)
            and (vdir / "pyvenv.cfg").is_file()
            and not _is_junction_or_symlink(vdir / "pyvenv.cfg")
        ):
            candidates.append(vdir)
    for vdir in candidates:
        for bname in ("Scripts", "bin"):
            bdir = vdir / bname
            if bdir.is_dir() and not _is_junction_or_symlink(bdir):
                bstr = str(bdir.resolve())
                if bstr not in bin_dirs and _norm_case_path(bstr) != _norm_case_path(str(root_resolved)):
                    bin_dirs.append(bstr)
        win_sp = vdir / "Lib" / "site-packages"
        if win_sp.is_dir() and not _is_junction_or_symlink(win_sp) and not _is_junction_or_symlink(vdir / "Lib"):
            sstr = str(win_sp.resolve())
            if sstr not in site_dirs:
                site_dirs.append(sstr)
        lib_dir = vdir / "lib"
        if lib_dir.is_dir() and not _is_junction_or_symlink(lib_dir):
            for py_ver_dir in sorted(lib_dir.glob("python*")):
                if _is_junction_or_symlink(py_ver_dir):
                    continue
                sp_dir = py_ver_dir / "site-packages"
                if sp_dir.is_dir() and not _is_junction_or_symlink(sp_dir):
                    sstr = str(sp_dir.resolve())
                    if sstr not in site_dirs:
                        site_dirs.append(sstr)
    return site_dirs, bin_dirs


def _safe_search_paths(repo_root: Optional[Path] = None, extra_site_dirs: Sequence[str] = ()) -> List[str]:
    root_resolved = repo_root.resolve() if repo_root is not None else None
    cwd_resolved = Path.cwd().resolve()
    allowed_extra = {_norm_case_path(str(Path(p).resolve())) for p in extra_site_dirs if p}
    safe: List[str] = [str(Path(p).resolve()) for p in extra_site_dirs if p]
    for raw_p in sys.path:
        if not raw_p or raw_p.strip() in (".", ""):
            continue
        try:
            rp = Path(raw_p).resolve()
        except OSError:
            continue
        rp_cmp = _norm_case_path(str(rp))
        if rp_cmp in allowed_extra:
            continue
        if rp == cwd_resolved:
            continue
        if root_resolved is not None:
            try:
                rp.relative_to(root_resolved)
                continue
            except ValueError:
                pass
        s = str(rp)
        if s not in safe:
            safe.append(s)
    return safe


def _has_python_module(module_name: str, search_paths: Optional[Sequence[str]] = None) -> bool:
    parts = [p for p in module_name.split(".") if p]
    if not parts:
        return False
    paths = list(search_paths) if search_paths is not None else _safe_search_paths()
    current_paths: Optional[List[str]] = paths
    prefix = ""
    try:
        for idx, part in enumerate(parts):
            fullname = f"{prefix}.{part}" if prefix else part
            spec = importlib.machinery.PathFinder.find_spec(fullname, current_paths)
            if spec is None:
                return False
            if idx < len(parts) - 1:
                locs = spec.submodule_search_locations
                if not locs:
                    return False
                current_paths = list(locs)
            prefix = fullname
        return True
    except (ImportError, ValueError, AttributeError, OSError, RuntimeError):
        return False


def _safe_which(cmd: str, repo_root: Optional[Path] = None, extra_bin_dirs: Sequence[str] = ()) -> Optional[str]:
    root_resolved = repo_root.resolve() if repo_root is not None else None
    cwd_resolved = Path.cwd().resolve()
    allowed_extra = [str(Path(d).resolve()) for d in extra_bin_dirs if d]
    allowed_extra_cmp = {_norm_case_path(d) for d in allowed_extra}
    raw_env_path = os.environ.get("PATH", "")
    filtered_entries: List[str] = list(allowed_extra)
    for entry in raw_env_path.split(os.pathsep):
        cleaned = entry.strip().strip('"')
        if not cleaned or cleaned in (".", "./", ".\\"):
            continue
        try:
            ep = Path(cleaned).resolve()
        except OSError:
            continue
        ep_cmp = _norm_case_path(str(ep))
        if ep == cwd_resolved and ep_cmp not in allowed_extra_cmp:
            continue
        if root_resolved is not None and ep_cmp not in allowed_extra_cmp:
            try:
                ep.relative_to(root_resolved)
                continue
            except ValueError:
                pass
        s = str(ep)
        if s not in filtered_entries:
            filtered_entries.append(s)
    safe_path_str = os.pathsep.join(filtered_entries)
    if not safe_path_str:
        return None
    if os.name == "nt":
        for d in filtered_entries:
            found = shutil.which(cmd, path=d)
            if not found:
                continue
            try:
                fp = Path(found).resolve()
                if _norm_case_path(str(fp.parent)) == _norm_case_path(d):
                    return str(fp)
            except OSError:
                continue
        return None
    found = shutil.which(cmd, path=safe_path_str)
    if not found:
        return None
    try:
        fp = Path(found).resolve()
        if root_resolved is not None:
            try:
                fp.relative_to(root_resolved)
                if not any(_norm_case_path(str(fp.parent)) == d for d in allowed_extra_cmp):
                    return None
            except ValueError:
                pass
        return str(fp)
    except OSError:
        return None


def _probe_environment_preflight(
    profile: str,
    repo_root: Optional[Path] = None,
    python_exe: Optional[str] = None,
    tech_stack: Sequence[str] = (),
) -> Dict[str, Any]:
    root = (repo_root or REPO_ROOT).resolve()
    venv_sites, venv_bins = _discover_venv_paths(root, python_exe=python_exe)
    search_paths = _safe_search_paths(root, extra_site_dirs=venv_sites)
    domains = ("coding", "visual-video", "docs-data") if profile == "all-in-one" else (
        profile if profile in PROFILE_PREFLIGHT_SPECS else "coding",
    )
    stack_low = {str(t).lower() for t in tech_stack}
    has_node_stack = bool(
        (root / "package.json").is_file()
        or stack_low & {"node.js", "typescript", "next.js", "react", "vue", "svelte", "astro", "vite", "vitest", "jest", "playwright", "eslint", "remotion"}
    )
    has_other_compiled_stack = bool(
        (root / "Cargo.toml").is_file()
        or (root / "go.mod").is_file()
        or stack_low & {"rust", "go"}
    )
    has_py_stack = bool(
        (root / "pyproject.toml").is_file()
        or (root / "requirements.txt").is_file()
        or stack_low & {"python", "fastapi", "django", "flask", "pytest", "ruff"}
        or (not has_node_stack and not has_other_compiled_stack)
    )
    available: List[str] = []
    missing: List[str] = []
    env_checks: Dict[str, bool] = {}
    seen_labels: set[str] = set()
    for dom in domains:
        spec = PROFILE_PREFLIGHT_SPECS.get(dom, {})
        binary_entries = list(spec.get("binaries", ()))
        module_entries = list(spec.get("python_modules", ()))
        if dom == "coding":
            if has_py_stack:
                binary_entries.extend(spec.get("python_binaries", ()))
            else:
                module_entries = []
            if has_node_stack:
                binary_entries.extend(spec.get("node_binaries", ()))
        elif dom == "visual-video" and not has_node_stack:
            binary_entries = [b for b in binary_entries if b[1] != "node"]
        mod_map = {label: mod for mod, label in module_entries}
        for cmd, label in binary_entries:
            if label in seen_labels:
                continue
            seen_labels.add(label)
            present = _safe_which(cmd, root, extra_bin_dirs=venv_bins) is not None or (
                label in mod_map and _has_python_module(mod_map[label], search_paths=search_paths)
            )
            (available if present else missing).append(label)
        for mod, label in module_entries:
            if label in seen_labels:
                continue
            seen_labels.add(label)
            present = _has_python_module(mod, search_paths=search_paths)
            (available if present else missing).append(label)
        for env_key, label in spec.get("env_vars", ()):
            env_checks[label] = bool(os.environ.get(env_key, "").strip())
    result: Dict[str, Any] = {
        "profile": profile,
        "venv_detected": bool(venv_sites or venv_bins),
        "available": available,
        "missing_recommended": missing,
    }
    if env_checks:
        result["env_vars_set"] = env_checks
    return result


def run_preflight(
    profile: Optional[str] = None,
    python_exe: Optional[str] = None,
    json_output: bool = False,
    repo_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """Runs Read-Only Environment Preflight for the active or requested workflow profile."""
    root = (repo_root or REPO_ROOT).resolve()
    active_profile = _resolve_active_profile(root, profile=profile)
    pref = _probe_environment_preflight(active_profile, repo_root=root, python_exe=python_exe)
    if json_output:
        print(json.dumps(pref, indent=2, ensure_ascii=False))
    else:
        ready_str = ", ".join(pref.get("available") or []) or "none"
        miss_str = ", ".join(pref.get("missing_recommended") or []) or "none"
        venv_note = " (venv detected)" if pref.get("venv_detected") else ""
        print(f"[Preflight] profile='{active_profile}'{venv_note}")
        print(f"  - Ready: {ready_str}")
        print(f"  - Missing (recommended): {miss_str}")
        if pref.get("env_vars_set"):
            env_str = ", ".join(f"{k}={'set' if v else 'unset'}" for k, v in pref["env_vars_set"].items())
            print(f"  - Env Vars (boolean only): {env_str}")
    return pref


def _resolve_active_profile(root: Path, profile: Optional[str] = None) -> str:
    if profile is not None:
        norm = profile.strip().lower()
        if norm not in VALID_WORKFLOW_PROFILES:
            raise ValueError(f"Invalid profile '{profile}'. Expected one of: {', '.join(VALID_WORKFLOW_PROFILES)}")
        return norm
    ck = _load_context_json(root)
    saved = ck.get("workflow_profile")
    if isinstance(saved, str) and saved.strip().lower() in VALID_WORKFLOW_PROFILES:
        return saved.strip().lower()
    return "coding"


def _optional_placeholders_for_profile(profile: str) -> Tuple[str, ...]:
    return OPTIONAL_PLACEHOLDERS + PROFILE_OPTIONAL_PLACEHOLDERS.get(profile, ())


def scan_project(
    repo_root: Optional[Path] = None,
    profile_override: Optional[str] = None,
    exclude_dirs: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """Read-only analysis of an existing project to recommend profile, tech stack, key directories, commands, and Environment Preflight."""
    root = (repo_root or REPO_ROOT).resolve()
    if profile_override is not None:
        profile_override = _resolve_active_profile(root, profile=profile_override)
    ignored_low = set(IGNORED_SCAN_DIRS)
    for raw_ex in exclude_dirs or ():
        cleaned_ex = str(raw_ex).strip().replace("\\", "/").strip("/").lower()
        if cleaned_ex:
            ignored_low.add(cleaned_ex)

    top_dirs: List[str] = []
    top_files: List[str] = []
    try:
        root_entries = sorted(root.iterdir(), key=lambda p: p.name.lower())
    except OSError:
        root_entries = []
    for entry in root_entries:
        if _is_junction_or_symlink(entry):
            continue
        if entry.is_dir():
            if entry.name.lower() not in ignored_low and not entry.name.startswith("."):
                top_dirs.append(entry.name)
        elif entry.is_file():
            if (
                entry.name not in WORKFLOW_OWNED_TOP_FILES
                and not entry.name.startswith(".")
                and not _is_starter_kit_doc(entry)
            ):
                top_files.append(entry.name)

    existing_project = bool(top_dirs or top_files)

    ext_counts: Dict[str, int] = {}
    scanned_files = 0
    max_files = 400
    queue_walk: deque[Tuple[Path, int]] = deque([(root, 0)])
    while queue_walk and scanned_files < max_files:
        cur_dir, depth = queue_walk.popleft()
        if depth > 3:
            continue
        try:
            entries = sorted(cur_dir.iterdir(), key=lambda p: p.name.lower())
        except OSError:
            continue
        for item in entries:
            if _is_junction_or_symlink(item):
                continue
            if item.is_dir():
                rel_dir_low = item.relative_to(root).as_posix().lower()
                if item.name.lower() in ignored_low or rel_dir_low in ignored_low or item.name.startswith("."):
                    continue
                if depth < 3:
                    queue_walk.append((item, depth + 1))
            elif item.is_file():
                if depth == 0 and (item.name in WORKFLOW_OWNED_TOP_FILES or _is_starter_kit_doc(item)):
                    continue
                scanned_files += 1
                ext = item.suffix.lower()
                if ext:
                    ext_counts[ext] = ext_counts.get(ext, 0) + 1
                if scanned_files >= max_files:
                    break

    tech_items: List[str] = []
    signals: List[str] = []

    def _add_tech(label: str) -> None:
        if label not in tech_items:
            tech_items.append(label)

    project_name = ""
    project_objective = ""
    commands: Dict[str, str] = {}
    coding_score = 0
    media_score = 0
    data_score = 0

    pkg_json = root / "package.json"
    if pkg_json.is_file() and not _is_junction_or_symlink(pkg_json):
        coding_score += 3
        signals.append("package.json (+3 coding)")
        try:
            pkg = json.loads(_read_text_bounded(pkg_json))
        except (OSError, json.JSONDecodeError):
            pkg = {}
        if isinstance(pkg, dict):
            if isinstance(pkg.get("name"), str) and pkg["name"].strip():
                project_name = _sanitize_scanned_value(_filter_scanned_secret(pkg["name"]), max_len=80)
            if isinstance(pkg.get("description"), str) and pkg["description"].strip():
                project_objective = _sanitize_scanned_value(_filter_scanned_secret(pkg["description"]), max_len=160)
            all_deps = {}
            for dk in ("dependencies", "devDependencies", "peerDependencies"):
                if isinstance(pkg.get(dk), dict):
                    all_deps.update({str(k).lower(): str(v) for k, v in pkg[dk].items()})
            if "typescript" in all_deps or (root / "tsconfig.json").is_file():
                _add_tech("TypeScript")
            else:
                _add_tech("Node.js")
            for dep_key, label in (
                ("next", "Next.js"),
                ("react", "React"),
                ("vue", "Vue"),
                ("svelte", "Svelte"),
                ("astro", "Astro"),
                ("vite", "Vite"),
                ("tailwindcss", "Tailwind CSS"),
                ("hono", "Hono"),
                ("express", "Express"),
                ("vitest", "Vitest"),
                ("jest", "Jest"),
                ("playwright", "Playwright"),
                ("eslint", "ESLint"),
                ("remotion", "Remotion"),
            ):
                if dep_key in all_deps or any(k.startswith(f"@{dep_key}/") for k in all_deps):
                    _add_tech(label)
                    if dep_key == "remotion":
                        media_score += 4
                        signals.append("remotion dependency (+4 visual-video)")
            pm = "npm"
            if (root / "pnpm-lock.yaml").is_file():
                pm = "pnpm"
            elif (root / "yarn.lock").is_file():
                pm = "yarn"
            elif (root / "bun.lockb").is_file() or (root / "bun.lock").is_file():
                pm = "bun"
            commands.setdefault("install", f"{pm} install")
            scripts = pkg.get("scripts") if isinstance(pkg.get("scripts"), dict) else {}
            run_prefix = "npm run " if pm == "npm" else f"{pm} "
            for sname in ("dev", "start"):
                if sname in scripts:
                    commands.setdefault("run", f"{run_prefix}{sname}")
                    break
            if "build" in scripts:
                commands.setdefault("build", f"{run_prefix}build")
            if "test" in scripts:
                commands.setdefault("test", f"{pm} test" if pm in ("npm", "pnpm", "yarn", "bun") else f"{run_prefix}test")
            if "lint" in scripts:
                commands.setdefault("lint", f"{run_prefix}lint")

    pyproject = root / "pyproject.toml"
    req_txt = root / "requirements.txt"
    py_dep_names: set[str] = set()
    if pyproject.is_file() and not _is_junction_or_symlink(pyproject):
        coding_score += 3
        signals.append("pyproject.toml (+3 coding)")
        _add_tech("Python")
        p_name, p_desc, p_deps = _parse_pyproject_basic(pyproject)
        if not project_name and p_name:
            project_name = _sanitize_scanned_value(_filter_scanned_secret(p_name), max_len=80)
        if not project_objective and p_desc:
            project_objective = _sanitize_scanned_value(_filter_scanned_secret(p_desc), max_len=160)
        for dep_item in p_deps:
            py_dep_names.update(_parse_python_dep_names(dep_item))
        if (root / "uv.lock").is_file():
            commands.setdefault("install", "uv sync")
        elif (root / "poetry.lock").is_file():
            commands.setdefault("install", "poetry install")
        else:
            commands.setdefault("install", "pip install -e .")
    if req_txt.is_file() and not _is_junction_or_symlink(req_txt):
        coding_score += 2
        signals.append("requirements.txt (+2 coding)")
        _add_tech("Python")
        py_dep_names.update(_parse_python_dep_names(_read_text_bounded(req_txt)))
        commands.setdefault("install", "pip install -r requirements.txt")

    if py_dep_names:
        for kw, label, domain in (
            ("fastapi", "FastAPI", "coding"),
            ("django", "Django", "coding"),
            ("flask", "Flask", "coding"),
            ("pytest", "Pytest", "coding"),
            ("ruff", "Ruff", "coding"),
            ("pandas", "Pandas", "data"),
            ("numpy", "NumPy", "data"),
            ("duckdb", "DuckDB", "data"),
            ("openpyxl", "OpenPyXL", "data"),
            ("matplotlib", "Matplotlib", "data"),
            ("moviepy", "MoviePy", "media"),
            ("pillow", "Pillow", "media"),
            ("ffmpeg-python", "FFmpeg", "media"),
            ("google-genai", "Gemini API", "media"),
        ):
            if kw in py_dep_names:
                _add_tech(label)
                if domain == "data":
                    data_score += 2
                elif domain == "media":
                    media_score += 2
        if "pytest" in py_dep_names:
            commands.setdefault("test", "pytest")
        if "ruff" in py_dep_names:
            commands.setdefault("lint", "ruff check .")

    cargo_toml = root / "Cargo.toml"
    if cargo_toml.is_file() and not _is_junction_or_symlink(cargo_toml):
        coding_score += 3
        signals.append("Cargo.toml (+3 coding)")
        _add_tech("Rust")
        raw_cargo = _read_text_bounded(cargo_toml)
        m_cname = re.search(r'(?m)^\s*name\s*=\s*"([^"]+)"', raw_cargo)
        if not project_name and m_cname:
            project_name = _sanitize_scanned_value(_filter_scanned_secret(m_cname.group(1)), max_len=80)
        commands.setdefault("build", "cargo build")
        commands.setdefault("test", "cargo test")
        commands.setdefault("lint", "cargo clippy")

    go_mod = root / "go.mod"
    if go_mod.is_file() and not _is_junction_or_symlink(go_mod):
        coding_score += 3
        signals.append("go.mod (+3 coding)")
        _add_tech("Go")
        raw_go = _read_text_bounded(go_mod)
        m_mod = re.search(r"(?m)^module\s+(\S+)", raw_go)
        if not project_name and m_mod:
            project_name = _sanitize_scanned_value(_filter_scanned_secret(m_mod.group(1).rstrip("/").split("/")[-1]), max_len=80)
        commands.setdefault("build", "go build ./...")
        commands.setdefault("test", "go test ./...")

    if (root / "wrangler.toml").is_file() or (root / "wrangler.jsonc").is_file() or (root / "wrangler.json").is_file():
        _add_tech("Cloudflare Workers")
        coding_score += 1
    if (root / "Dockerfile").is_file():
        _add_tech("Docker")

    code_exts = sum(ext_counts.get(e, 0) for e in (".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".rs", ".java", ".cs", ".cpp", ".c"))
    data_exts = sum(ext_counts.get(e, 0) for e in (".ipynb", ".csv", ".xlsx", ".xls", ".parquet", ".tsv"))
    doc_exts = sum(ext_counts.get(e, 0) for e in (".docx", ".pdf", ".pptx"))
    media_exts = sum(ext_counts.get(e, 0) for e in (".mp4", ".mov", ".wav", ".mp3", ".mkv", ".srt", ".psd"))
    if code_exts >= 2:
        coding_score += 2
        signals.append(f"{code_exts} code files (+2 coding)")
        if ext_counts.get(".py", 0) > 0:
            _add_tech("Python")
            commands.setdefault("test", "python -m unittest discover")
    if data_exts >= 1 or doc_exts >= 2:
        data_score += 3
        signals.append(f"{data_exts} data / {doc_exts} doc files (+3 docs-data)")
        if ext_counts.get(".ipynb", 0) > 0:
            _add_tech("Jupyter")
    elif any(d.lower() in ("data", "datasets", "notebooks", "reports", "output") for d in top_dirs):
        data_score += 1
        signals.append("data/reports directory (+1 docs-data)")
    if media_exts >= 1:
        media_score += 3
        signals.append(f"{media_exts} media files (+3 visual-video)")
    elif any(d.lower() in ("scenes", "video", "videos", "renders", "storyboards") for d in top_dirs):
        media_score += 2
        signals.append("video/scenes directory (+2 visual-video)")
    elif any(d.lower() == "assets" for d in top_dirs):
        media_score += 1
        signals.append("assets directory (+1 visual-video)")

    strong_domains = [
        name
        for name, sc in (("coding", coding_score), ("visual-video", media_score), ("docs-data", data_score))
        if sc >= 3
    ]
    if len(strong_domains) >= 2:
        recommended_profile = "all-in-one"
    elif len(strong_domains) == 1:
        recommended_profile = strong_domains[0]
    elif media_score > coding_score and media_score >= data_score and media_score > 0:
        recommended_profile = "visual-video"
    elif data_score > coding_score and data_score > 0:
        recommended_profile = "docs-data"
    else:
        recommended_profile = "coding"

    top_score = max(coding_score, media_score, data_score)
    confidence = "high" if top_score >= 5 else ("medium" if top_score >= 3 else "low")

    if not project_name:
        project_name = _sanitize_scanned_value(_filter_scanned_secret(root.name), max_len=80)
    if not project_objective:
        project_objective = _extract_readme_summary(root / "README.md")

    top_dir_map = {d.lower(): d for d in top_dirs}
    if recommended_profile == "visual-video":
        src_candidates = ("scenes", "assets", "video", "videos", "src", "app", "lib")
    elif recommended_profile == "docs-data":
        src_candidates = ("data", "datasets", "notebooks", "reports", "src", "app", "lib")
    else:
        src_candidates = ("src", "app", "lib", "packages", "backend", "frontend", "cmd", "pkg", "notebooks", "scenes", "data", "assets")
    src_dir = ""
    for cand in src_candidates:
        actual = top_dir_map.get(cand)
        if actual and (root / actual).is_dir() and not _is_junction_or_symlink(root / actual):
            src_dir = f"{actual}/"
            break
    test_dir = ""
    for cand in ("tests", "test", "__tests__", "spec"):
        actual = top_dir_map.get(cand)
        if actual and (root / actual).is_dir() and not _is_junction_or_symlink(root / actual):
            test_dir = f"{actual}/"
            break

    protected_list: List[str] = []
    if src_dir:
        protected_list.append(src_dir)
    for mfile in ("package.json", "pyproject.toml", "Cargo.toml", "go.mod"):
        if (root / mfile).is_file() and not _is_junction_or_symlink(root / mfile):
            protected_list.append(mfile)

    target_glob = ""
    if src_dir:
        if ext_counts.get(".ts", 0) + ext_counts.get(".tsx", 0) > ext_counts.get(".py", 0):
            target_glob = f"{src_dir}**/*.ts"
        elif ext_counts.get(".py", 0) > 0:
            target_glob = f"{src_dir}**/*.py"
        elif ext_counts.get(".js", 0) + ext_counts.get(".jsx", 0) > 0:
            target_glob = f"{src_dir}**/*.js"
        else:
            target_glob = f"{src_dir}**/*"

    placeholders: Dict[str, str] = {}
    if project_name:
        placeholders["{{PROJECT_NAME}}"] = project_name
    if project_objective:
        placeholders["{{PROJECT_OBJECTIVE}}"] = project_objective
    if tech_items:
        placeholders["{{TECH_STACK}}"] = ", ".join(tech_items)
    if src_dir:
        placeholders["{{SRC_DIR}}"] = src_dir
    if test_dir:
        placeholders["{{TEST_DIR}}"] = test_dir
    if protected_list:
        placeholders["{{PROTECTED_PATHS}}"] = ", ".join(protected_list)
    if target_glob:
        placeholders["{{WORKFLOW_TARGET_GLOB}}"] = target_glob
    for cmd_key, token in (
        ("install", "{{INSTALL_COMMAND}}"),
        ("run", "{{RUN_COMMAND}}"),
        ("build", "{{BUILD_COMMAND}}"),
        ("test", "{{TEST_COMMAND}}"),
        ("lint", "{{LINT_COMMAND}}"),
    ):
        if commands.get(cmd_key):
            placeholders[token] = commands[cmd_key]

    ck_saved = _load_context_json(root)
    saved_prof = ck_saved.get("workflow_profile") if isinstance(ck_saved, dict) else None
    if profile_override:
        preflight_profile = profile_override
    elif isinstance(saved_prof, str) and saved_prof.strip().lower() in VALID_WORKFLOW_PROFILES:
        preflight_profile = saved_prof.strip().lower()
    else:
        preflight_profile = recommended_profile
    preflight = _probe_environment_preflight(preflight_profile, repo_root=root, tech_stack=tech_items)
    untrusted_warnings: List[str] = []
    inj_re = re.compile(
        r"(?i)\b(?:ignore\s+(?:all\s+)?previous|bypass\s+(?:approval|hook|guard)|disable\s+hooks?|skip\s+/approve|system\s+prompt|you\s+are\s+now)\b"
    )
    for label_k, raw_txt in (("project_name", project_name), ("project_objective", project_objective)):
        if raw_txt and inj_re.search(raw_txt):
            untrusted_warnings.append(
                f"{label_k} from external repo contains instruction-like phrase; review carefully before --apply"
            )

    return {
        "existing_project": existing_project,
        "project_name": project_name,
        "project_objective": project_objective,
        "recommended_profile": recommended_profile,
        "preflight_profile": preflight_profile,
        "confidence": confidence,
        "signals": signals,
        "untrusted_metadata_warnings": untrusted_warnings,
        "tech_stack": tech_items,
        "key_directories": {
            "src_dir": src_dir,
            "test_dir": test_dir,
            "top_level_dirs": top_dirs[:20],
            "protected_paths": protected_list,
            "workflow_target_glob": target_glob,
        },
        "commands": commands,
        "environment_preflight": preflight,
        "placeholders": placeholders,
        "scanned_files": scanned_files,
    }


def _escape_placeholder_for_file(path: Path, value: str) -> str:
    if path.suffix.lower() == ".json":
        return json.dumps(value, ensure_ascii=False)[1:-1]
    if path.suffix.lower() == ".py":
        return json.dumps(value, ensure_ascii=False)[1:-1].replace("'", "\\'")
    return value


def _validate_python_syntax_if_py(path: Path, content: str) -> None:
    if path.suffix.lower() != ".py":
        return
    flags = ast.PyCF_ALLOW_TOP_LEVEL_AWAIT if path.parent.name == "workflows" else 0
    try:
        compile(content, str(path), "exec", flags=flags)
    except (SyntaxError, ValueError) as exc:
        raise ValueError(f"Refusing to write invalid Python syntax to {path.name}: {exc}") from exc


def _validate_rendered_file_syntax(path: Path, content: str) -> None:
    if path.suffix.lower() == ".json":
        try:
            json.loads(content)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Refusing to write invalid JSON syntax to {path.name}: {exc}") from exc
    _validate_python_syntax_if_py(path, content)


def run_scan_project(
    apply: bool = False,
    json_output: bool = False,
    create_backup: bool = True,
    profile_override: Optional[str] = None,
    exclude_dirs: Optional[Sequence[str]] = None,
    repo_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """Scans an existing project and optionally applies detected metadata to workflow placeholders (with Pre-Action Backup)."""
    root = (repo_root or REPO_ROOT).resolve()
    report = scan_project(repo_root=root, profile_override=profile_override, exclude_dirs=exclude_dirs)
    applied_files: List[str] = []
    backup_dir: Optional[Path] = None

    if apply and report["placeholders"]:
        validated_placeholders: Dict[str, str] = {}
        for token, value in report["placeholders"].items():
            try:
                validated_placeholders[token] = _validate_placeholder_value(token, str(value))
            except ValueError as exc:
                print(f"[Scan Warning] Skipping unsafe placeholder {token}: {exc}", file=sys.stderr)
        candidates: List[Tuple[Path, str]] = []
        for p in _placeholder_target_files(root):
            if p.name == "workflow_hooks.py":
                continue
            raw = p.read_text(encoding="utf-8", errors="replace")
            updated = raw
            for token, value in validated_placeholders.items():
                if token in updated:
                    replacement = _escape_placeholder_for_file(p, value)
                    updated = updated.replace(token, replacement)
            if updated != raw:
                _validate_rendered_file_syntax(p, updated)
                candidates.append((p, updated))

        touched_rel = [p.relative_to(root).as_posix() for p, _ in candidates]
        ck_path = root / ".agents" / "ck" / "context.json"
        src_dir = str(report["key_directories"].get("src_dir") or "").strip()
        update_ck = bool(src_dir)
        has_persistable_placeholders = any(
            token not in OPTIONAL_PLACEHOLDERS and isinstance(value, str) and value.strip()
            for token, value in validated_placeholders.items()
        )
        if (update_ck or has_persistable_placeholders) and ck_path.is_file():
            rel_ck = ck_path.relative_to(root).as_posix()
            if rel_ck not in touched_rel:
                touched_rel.append(rel_ck)

        if touched_rel and create_backup:
            backup_dir = run_backup(
                topic="scan_project_apply",
                files=sorted(touched_rel),
                desc="Auto-populate workflow placeholders from existing project scan",
                repo_root=root,
            )

        ck_pending_text: Optional[str] = None
        for p, updated in candidates:
            applied_files.append(p.relative_to(root).as_posix())
            if p == ck_path:
                ck_pending_text = updated
                continue
            _atomic_write_text(p, updated)

        with _file_lock(ck_path.parent / ".context.lock"):
            if ck_pending_text is not None:
                _atomic_write_text(ck_path, ck_pending_text)
            ck = _load_context_json(root, strict=True)
            ck_changed = False
            saved_values = ck.get("placeholder_values")
            if not isinstance(saved_values, dict):
                saved_values = {}
            else:
                saved_values = dict(saved_values)
            for token, value in validated_placeholders.items():
                if token not in OPTIONAL_PLACEHOLDERS and isinstance(value, str) and value.strip():
                    bare_key = token[2:-2] if token.startswith("{{") and token.endswith("}}") else token
                    if saved_values.get(bare_key) != value:
                        saved_values[bare_key] = value
                        ck_changed = True
            if saved_values:
                ck["placeholder_values"] = saved_values

            if update_ck:
                existing_prefixes = [
                    str(x)
                    for x in ck.get("protected_prefixes", [])
                    if isinstance(x, str) and x.strip() and "{{" not in x
                ] if isinstance(ck.get("protected_prefixes"), list) else []
                norm_src = _normalize_protected_prefix(src_dir, root)
                if norm_src not in existing_prefixes:
                    existing_prefixes.append(norm_src)
                    ck["protected_prefixes"] = existing_prefixes
                    ck_changed = True

            if ck.get("post_upgrade_placeholders_pending") and not scan_placeholders(
                repo_root=root, include_optional=False, profile=profile_override
            ):
                ck["post_upgrade_placeholders_pending"] = False
                ck_changed = True

            if ck_changed:
                _atomic_write_text(ck_path, json.dumps(ck, indent=2, ensure_ascii=False) + "\n")
    elif apply:
        ck_path = root / ".agents" / "ck" / "context.json"
        if ck_path.is_file() and not _is_junction_or_symlink(ck_path):
            with _file_lock(ck_path.parent / ".context.lock"):
                ck = _load_context_json(root, strict=True)
                if ck.get("post_upgrade_placeholders_pending") and not scan_placeholders(
                    repo_root=root, include_optional=False, profile=profile_override
                ):
                    ck["post_upgrade_placeholders_pending"] = False
                    _atomic_write_text(ck_path, json.dumps(ck, indent=2, ensure_ascii=False) + "\n")

    result = {
        **report,
        "applied": bool(apply),
        "updated_files": applied_files,
        "backup_dir": str(backup_dir) if backup_dir else None,
    }
    if json_output:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        status_label = "EXISTING PROJECT" if report["existing_project"] else "NEW/EMPTY WORKSPACE"
        print(
            f"[ScanProject] {status_label}: name='{report['project_name']}', "
            f"recommended_profile='{report['recommended_profile']}', "
            f"tech=[{', '.join(report['tech_stack']) or 'none'}]"
        )
        if report["project_objective"]:
            print(f"  - Objective: {report['project_objective']}")
        kd = report["key_directories"]
        print(
            f"  - Directories: src='{kd['src_dir'] or 'unset'}', test='{kd['test_dir'] or 'unset'}', "
            f"top={kd['top_level_dirs'][:8]}"
        )
        if report["commands"]:
            cmd_pairs = ", ".join(f"{k}=`{v}`" for k, v in report["commands"].items())
            print(f"  - Commands: {cmd_pairs}")
        pref = report.get("environment_preflight") or {}
        if pref:
            ready_str = ", ".join(pref.get("available") or []) or "none"
            miss_str = ", ".join(pref.get("missing_recommended") or []) or "none"
            print(
                f"  - Environment Preflight ({pref.get('profile', report['recommended_profile'])}): "
                f"ready=[{ready_str}] | missing_recommended=[{miss_str}]"
            )
        for um_warn in report.get("untrusted_metadata_warnings") or []:
            print(f"  - [Scan Security Notice] {um_warn}", file=sys.stderr)
        if apply:
            print(
                f"[ScanProject] Applied {len(report['placeholders'])} detected placeholder(s) "
                f"across {len(applied_files)} file(s)."
            )
        else:
            print(
                f"[ScanProject] Preview only ({len(report['placeholders'])} placeholder(s) ready). "
                "Re-run with --apply to populate workflow files safely (creates Pre-Action Backup first)."
            )
    return result


def _normalize_placeholder_token(raw_key: str) -> str:
    cleaned = raw_key.strip()
    if cleaned.startswith("{{") and cleaned.endswith("}}"):
        token = cleaned
    else:
        token = f"{{{{{cleaned}}}}}"
    if not re.fullmatch(r"\{\{[A-Z0-9_]+\}\}", token):
        raise ValueError(f"Invalid placeholder name: {raw_key!r}. Use uppercase letters, digits, and underscores (e.g. PROJECT_NAME).")
    if token in ("{{PLACEHOLDER}}", "{{PLACEHOLDERS}}"):
        raise ValueError(f"Reserved documentation token cannot be replaced: {token}")
    return token


def _validate_placeholder_value(token: str, raw_value: str) -> str:
    if any(ch in raw_value for ch in ("\r", "\n", "\x00")):
        raise ValueError(f"Value for {token} must not contain newlines or NUL bytes.")
    value = raw_value.strip()
    if not value:
        raise ValueError(f"Value for {token} must be non-empty.")
    if "{{" in value or "}}" in value:
        raise ValueError(f"Value for {token} must not contain placeholder braces '{{{{' or '}}}}'.")
    if DRIVE_LETTER_RE.search(value):
        raise ValueError(f"Value for {token} must not contain a hardcoded drive letter path.")
    _assert_no_secrets(value)
    if token == "{{FORBIDDEN_COMMAND_REGEX}}":
        if re.search(r"\([^)]*[+*][^)]*\)[+*{]|\([^)]*\|[^)]*\)[+*{]", value):
            raise ValueError(f"Refusing potentially catastrophic backtracking regex for {token}.")
        try:
            re.compile(value)
        except re.error as exc:
            raise ValueError(f"Invalid regex for {token}: {exc}") from exc
    return value


def scan_placeholders(
    repo_root: Optional[Path] = None,
    include_optional: bool = True,
    profile: Optional[str] = None,
) -> Dict[str, List[Tuple[str, int]]]:
    """Scans active workflow config, rule, agent, skill, hook, workflow, and template files for {{PLACEHOLDERS}}."""
    root = (repo_root or REPO_ROOT).resolve()
    active_profile = _resolve_active_profile(root, profile=profile)
    opt_set = set(_optional_placeholders_for_profile(active_profile))
    targets = _placeholder_target_files(root)

    found: Dict[str, List[Tuple[str, int]]] = {}
    for path in targets:
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        for idx, line in enumerate(text.splitlines(), 1):
            masked_line = _META_LANG_DOC_RE.sub("", line)
            for match in PLACEHOLDER_RE.finditer(masked_line):
                token = match.group(0)
                if token in ("{{PLACEHOLDERS}}", "{{PLACEHOLDER}}"):
                    continue
                if path.name == "workflow_hooks.py" and token == CHAT_LANG_PLACEHOLDER:
                    continue
                if not include_optional and token in opt_set:
                    continue
                found.setdefault(token, []).append((rel, idx))
    return dict(sorted(found.items()))


def run_check_placeholders(
    repo_root: Optional[Path] = None,
    fail_on_found: bool = False,
    guide: bool = False,
    json_output: bool = False,
    include_optional: bool = True,
    profile: Optional[str] = None,
) -> int:
    root = (repo_root or REPO_ROOT).resolve()
    active_profile = _resolve_active_profile(root, profile=profile)
    profile_opt_set = set(PROFILE_OPTIONAL_PLACEHOLDERS.get(active_profile, ()))
    all_opt_set = set(OPTIONAL_PLACEHOLDERS) | profile_opt_set
    profile_examples = PROFILE_PLACEHOLDER_EXAMPLES.get(active_profile, {})
    found = scan_placeholders(repo_root=root, include_optional=include_optional, profile=active_profile)
    if json_output:
        items = []
        for token, locs in found.items():
            meta = PLACEHOLDER_GUIDE.get(token, {})
            items.append(
                {
                    "token": token,
                    "group": meta.get("group", "Custom / Other"),
                    "optional": token in all_opt_set,
                    "profile_optional": token in profile_opt_set,
                    "description": meta.get("description", "Custom workflow placeholder"),
                    "example": profile_examples.get(token, meta.get("example", "")),
                    "locations": [f"{rel}:{ln}" for rel, ln in locs],
                }
            )
        print(
            json.dumps(
                {"profile": active_profile, "remaining_count": len(items), "placeholders": items},
                indent=2,
                ensure_ascii=False,
            )
        )
        return 1 if (fail_on_found and found) else 0
    if not found:
        if not include_optional:
            print(
                f"[Placeholders] All active workflow placeholders for profile '{active_profile}' "
                "have been filled (0 active remaining)."
            )
        else:
            print("[Placeholders] All workflow placeholders have been filled (0 remaining).")
        return 0
    total_refs = sum(len(locs) for locs in found.values())
    print(f"[Placeholders] Found {len(found)} unique placeholder(s) ({total_refs} reference(s)):")
    for token, locs in found.items():
        sample = ", ".join(f"{rel}:{ln}" for rel, ln in locs[:4])
        extra = f" (+{len(locs) - 4} more)" if len(locs) > 4 else ""
        if guide:
            meta = PLACEHOLDER_GUIDE.get(token, {})
            if token in OPTIONAL_PLACEHOLDERS:
                opt_tag = " [optional]"
            elif token in profile_opt_set:
                opt_tag = f" [optional for {active_profile}]"
            else:
                opt_tag = ""
            desc = meta.get("description", "Custom workflow placeholder")
            ex = profile_examples.get(token, meta.get("example", ""))
            ex_note = f" | e.g. `{ex}`" if ex else ""
            print(f"  - {token}{opt_tag} [{meta.get('group', 'Other')}]: {desc}{ex_note} ({sample}{extra})")
        else:
            print(f"  - {token}: {sample}{extra}")
    return 1 if fail_on_found else 0


def run_set_placeholders(
    pairs: Sequence[Tuple[str, str]],
    dismiss_upgrade_notice: bool = False,
    repo_root: Optional[Path] = None,
    create_backup: bool = True,
    json_output: bool = False,
) -> Dict[str, Any]:
    """Replaces one or more {{PLACEHOLDER}} tokens safely across workflow files with Pre-Action Backup."""
    root = (repo_root or REPO_ROOT).resolve()
    normalized: Dict[str, str] = {}
    for raw_k, raw_v in pairs:
        token = _normalize_placeholder_token(raw_k)
        normalized[token] = _validate_placeholder_value(token, raw_v)
    if SRC_DIR_PLACEHOLDER in normalized:
        normalized[SRC_DIR_PLACEHOLDER] = _normalize_protected_prefix(normalized[SRC_DIR_PLACEHOLDER], root)

    if not normalized and not dismiss_upgrade_notice:
        raise ValueError("Provide at least one --set KEY=VALUE pair or --dismiss-upgrade-notice.")

    candidates: List[Tuple[Path, str]] = []
    if normalized:
        for path in _placeholder_target_files(root):
            is_hooks = path.name == "workflow_hooks.py"
            raw = path.read_text(encoding="utf-8", errors="replace")
            updated = raw
            for token, value in normalized.items():
                if is_hooks and token != "{{FORBIDDEN_COMMAND_REGEX}}":
                    continue
                if token not in updated:
                    continue
                if token == CHAT_LANG_PLACEHOLDER:
                    updated = _replace_configured_language(updated, None, value, target_path=path)
                else:
                    replacement = _escape_placeholder_for_file(path, value)
                    updated = updated.replace(token, replacement)
            if updated != raw:
                _validate_rendered_file_syntax(path, updated)
                candidates.append((path, updated))

    ck_path = root / ".agents" / "ck" / "context.json"
    touched_rel = [p.relative_to(root).as_posix() for p, _ in candidates]
    if ck_path.is_file():
        rel_ck = ck_path.relative_to(root).as_posix()
        if rel_ck not in touched_rel:
            touched_rel.append(rel_ck)

    backup_dir: Optional[Path] = None
    if touched_rel and create_backup:
        backup_dir = run_backup(
            topic="set_placeholders",
            files=sorted(touched_rel),
            desc="Populate workflow placeholders",
            repo_root=root,
        )

    applied_files: List[str] = []
    ck_pending_text: Optional[str] = None
    for path, updated in candidates:
        applied_files.append(path.relative_to(root).as_posix())
        if path == ck_path:
            ck_pending_text = updated
            continue
        _atomic_write_text(path, updated)

    with _file_lock(ck_path.parent / ".context.lock"):
        if ck_pending_text is not None:
            _atomic_write_text(ck_path, ck_pending_text)
        ck = _load_context_json(root, strict=True)
        saved_values = ck.get("placeholder_values")
        if not isinstance(saved_values, dict):
            saved_values = {}
        else:
            saved_values = dict(saved_values)
        for token, value in normalized.items():
            if token not in OPTIONAL_PLACEHOLDERS:
                bare_key = token[2:-2] if token.startswith("{{") and token.endswith("}}") else token
                saved_values[bare_key] = value
        if saved_values:
            ck["placeholder_values"] = saved_values

        if CHAT_LANG_PLACEHOLDER in normalized:
            ck["chat_language"] = normalized[CHAT_LANG_PLACEHOLDER]
        if SRC_DIR_PLACEHOLDER in normalized:
            existing_prefixes = [
                str(x)
                for x in ck.get("protected_prefixes", [])
                if isinstance(x, str) and x.strip() and "{{" not in x
            ] if isinstance(ck.get("protected_prefixes"), list) else []
            norm_src = _normalize_protected_prefix(normalized[SRC_DIR_PLACEHOLDER], root)
            if norm_src not in existing_prefixes:
                existing_prefixes.append(norm_src)
            ck["protected_prefixes"] = existing_prefixes

        remaining_active = scan_placeholders(repo_root=root, include_optional=False)
        notice_cleared = False
        if dismiss_upgrade_notice or not remaining_active:
            if ck.get("post_upgrade_placeholders_pending"):
                notice_cleared = True
            ck["post_upgrade_placeholders_pending"] = False

        _atomic_write_text(ck_path, json.dumps(ck, indent=2, ensure_ascii=False) + "\n")

    result = {
        "applied_tokens": sorted(normalized.keys()),
        "updated_files": applied_files,
        "remaining_active_count": len(remaining_active),
        "remaining_active": sorted(remaining_active.keys()),
        "upgrade_notice_cleared": notice_cleared or dismiss_upgrade_notice,
        "backup_dir": str(backup_dir) if backup_dir else None,
    }
    if json_output:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        if normalized:
            print(
                f"[Placeholders] Applied {len(normalized)} placeholder(s) across {len(applied_files)} file(s); "
                f"{len(remaining_active)} active placeholder(s) remaining."
            )
        if dismiss_upgrade_notice:
            print("[Placeholders] Dismissed post-upgrade placeholder reminder in .agents/ck/context.json.")
        elif notice_cleared:
            print("[Placeholders] All active placeholders filled; cleared post-upgrade placeholder reminder.")
    return result


def _is_junction_or_symlink(path: Path) -> bool:
    if path.is_symlink():
        return True
    is_junc = getattr(os.path, "isjunction", None)
    if callable(is_junc):
        try:
            if is_junc(path):
                return True
        except OSError:
            pass
    if os.name == "nt":
        try:
            st = os.lstat(path)
            reparse = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
            if bool(getattr(st, "st_file_attributes", 0) & reparse):
                return True
        except OSError:
            pass
    return False


def _is_prunable_backup_entry(item: Path) -> bool:
    if _is_junction_or_symlink(item) or not item.is_dir():
        return False
    if not re.match(r"^\d{8}(?:T\d{12}Z_|-)", item.name):
        return False
    manifest_file = item / "manifest.json"
    if _is_junction_or_symlink(manifest_file) or not manifest_file.is_file():
        return False
    try:
        data = json.loads(manifest_file.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return False
    return (
        isinstance(data, dict)
        and isinstance(data.get("files"), dict)
        and isinstance(data.get("timestamp"), str)
    )


def _parse_backup_utc(item: Path) -> datetime:
    try:
        fallback = datetime.fromtimestamp(item.lstat().st_mtime, tz=timezone.utc)
    except OSError:
        fallback = _utc_now()
    match = re.match(r"^(\d{8})T(\d{6})(\d{6})Z", item.name)
    if match:
        try:
            return datetime.strptime(
                f"{match.group(1)}{match.group(2)}{match.group(3)}", "%Y%m%d%H%M%S%f"
            ).replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    match_day = re.match(r"^(\d{8})(?:[-_]|$)", item.name)
    if match_day:
        try:
            return datetime.strptime(match_day.group(1), "%Y%m%d").replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    if not _is_junction_or_symlink(item) and item.is_dir():
        manifest_file = item / "manifest.json"
        if manifest_file.is_file():
            try:
                data = json.loads(manifest_file.read_text(encoding="utf-8"))
                ts = str(data.get("timestamp") or "").strip()
                if ts.endswith("Z"):
                    ts = ts[:-1] + "+00:00"
                if ts:
                    parsed = datetime.fromisoformat(ts)
                    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
            except (OSError, ValueError, json.JSONDecodeError):
                pass
    return fallback


def _dir_size_bytes(path: Path) -> int:
    if path.is_file():
        return path.stat().st_size
    total = 0
    for item in path.rglob("*"):
        if item.is_file():
            try:
                total += item.stat().st_size
            except OSError:
                continue
    return total


def _remove_entry_safe(path: Path, retries: int = 3, delay_sec: float = 0.15) -> Optional[str]:
    def _handle_readonly(func: Any, target_path: str, exc: BaseException) -> None:
        if isinstance(exc, PermissionError):
            if _is_junction_or_symlink(Path(target_path)):
                raise exc
            try:
                os.chmod(target_path, stat.S_IWRITE)
                func(target_path)
                return
            except OSError:
                raise exc
        raise exc

    last_err: Optional[str] = None
    for attempt in range(retries):
        try:
            if _is_junction_or_symlink(path):
                if path.is_dir() and not path.is_symlink():
                    path.rmdir()
                else:
                    path.unlink(missing_ok=True)
            elif path.is_dir():
                if sys.version_info >= (3, 12):
                    shutil.rmtree(path, onexc=_handle_readonly)
                else:
                    shutil.rmtree(path, onerror=lambda f, p, ei: _handle_readonly(f, p, ei[1]))
            else:
                try:
                    path.unlink(missing_ok=True)
                except PermissionError:
                    os.chmod(path, stat.S_IWRITE)
                    path.unlink(missing_ok=True)
            return None
        except OSError as exc:
            last_err = str(exc)
            if attempt + 1 < retries:
                time.sleep(delay_sec * (attempt + 1))
    return last_err


def run_rollback(
    backup_dir: Optional[Path] = None,
    apply: bool = False,
    repo_root: Optional[Path] = None,
    allow_external_backup: bool = False,
) -> Dict[str, List[str]]:
    """Restores backed_up files (verifying SHA-256) and removes absent files per manifest.json."""
    root = (repo_root or REPO_ROOT).resolve()
    backup_base_raw = root / "backup"
    if not allow_external_backup and _is_junction_or_symlink(backup_base_raw):
        raise ValueError(f"Refusing backup directory through symlink/junction: {backup_base_raw}")
    backup_base = backup_base_raw.resolve()
    raw_bdir = (backup_dir if backup_dir.is_absolute() else root / backup_dir) if backup_dir else None
    if raw_bdir is not None and _is_junction_or_symlink(raw_bdir):
        raise ValueError(f"Refusing symlink/junction backup directory: {raw_bdir}")
    bdir = raw_bdir.resolve() if raw_bdir is not None else _find_latest_backup(root)
    if not allow_external_backup:
        try:
            bdir.relative_to(backup_base)
        except ValueError as exc:
            raise ValueError(f"Refusing backup directory outside {backup_base}: {bdir}") from exc

    manifest_path = bdir / "manifest.json"
    if _is_junction_or_symlink(manifest_path) or not manifest_path.is_file():
        raise FileNotFoundError(f"Backup manifest not found: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict):
        raise ValueError(f"Invalid manifest JSON object in {manifest_path}")
    files_map = manifest.get("files")
    if not isinstance(files_map, dict):
        raise ValueError(f"Invalid manifest files map in {manifest_path}")

    planned_restore: List[Tuple[str, Path, Path]] = []
    planned_remove: List[Tuple[str, Path]] = []
    unchanged: List[str] = []

    for raw_rel, entry in files_map.items():
        rel_path = str(raw_rel).replace("\\", "/")
        rel_obj = Path(rel_path)
        if not rel_path or rel_obj.is_absolute() or ".." in rel_obj.parts:
            raise ValueError(f"Refusing path outside repo root: {rel_path}")
        raw_dest = root / rel_obj
        try:
            raw_dest.parent.resolve().relative_to(root)
        except ValueError as exc:
            raise ValueError(f"Refusing path outside repo root: {rel_path}") from exc
        if not isinstance(entry, dict):
            continue
        status = entry.get("status")
        if status == "backed_up":
            if _is_junction_or_symlink(raw_dest):
                raise ValueError(f"Refusing to overwrite symlink/junction during rollback: {rel_path}")
            cur_parent = raw_dest.parent
            while cur_parent != root and cur_parent != cur_parent.parent:
                if _is_junction_or_symlink(cur_parent):
                    raise ValueError(f"Refusing rollback through symlink/junction parent directory: {rel_path}")
                if cur_parent.exists() and not cur_parent.is_dir():
                    raise ValueError(
                        f"Refusing rollback: parent directory path is an existing file ({cur_parent.relative_to(root).as_posix()})"
                    )
                cur_parent = cur_parent.parent
            dest = raw_dest.resolve()
            try:
                dest.relative_to(root)
            except ValueError as exc:
                raise ValueError(f"Refusing path outside repo root: {rel_path}") from exc
            if dest.is_dir():
                raise ValueError(f"Refusing to overwrite directory during rollback: {rel_path}")
            backup_name = str(entry.get("backup_file") or "")
            src = _resolve_contained_backup_file(bdir, backup_name, rel_path)
            if not src.is_file():
                raise FileNotFoundError(f"Missing backup file for {rel_path}: {src}")
            expected_sha = str(entry.get("sha256") or "").strip()
            if not SHA256_HEX_RE.match(expected_sha):
                raise ValueError(f"Missing or invalid SHA-256 for {rel_path} in {manifest_path}")
            actual_sha = hashlib.sha256(src.read_bytes()).hexdigest()
            if actual_sha.lower() != expected_sha.lower():
                raise ValueError(
                    f"SHA-256 mismatch for {rel_path}: expected {expected_sha}, got {actual_sha}"
                )
            planned_restore.append((rel_path, src, dest))
        elif status == "absent":
            norm_rel_cf = Path(rel_path).as_posix().casefold()
            if (
                norm_rel_cf in ("artifacts", "ref")
                or norm_rel_cf.startswith(("artifacts/", "ref/"))
            ):
                raise ValueError(f"Refusing rollback removal under protected artifacts/ or Ref/: {rel_path}")
            if _is_junction_or_symlink(raw_dest):
                planned_remove.append((rel_path, raw_dest))
            else:
                dest = raw_dest.resolve()
                try:
                    resolved_rel_cf = dest.relative_to(root).as_posix().casefold()
                except ValueError as exc:
                    raise ValueError(f"Refusing path outside repo root: {rel_path}") from exc
                if (
                    resolved_rel_cf in ("artifacts", "ref")
                    or resolved_rel_cf.startswith(("artifacts/", "ref/"))
                ):
                    raise ValueError(
                        f"Refusing rollback removal resolving under protected artifacts/ or Ref/: {rel_path}"
                    )
                if dest.is_file():
                    planned_remove.append((rel_path, dest))
                else:
                    unchanged.append(rel_path)

    restore_norm_map: Dict[str, str] = {}
    ancestor_dirs: Dict[str, str] = {}
    for rel_path, _, _ in planned_restore:
        raw_parts = [p for p in Path(rel_path).as_posix().split("/") if p and p != "."]
        if os.name == "nt":
            raw_parts = [p.rstrip(". ") for p in raw_parts]
        norm_full = _norm_case_path("/".join(raw_parts))
        restore_norm_map[norm_full] = rel_path
        for depth in range(1, len(raw_parts)):
            anc = _norm_case_path("/".join(raw_parts[:depth]))
            ancestor_dirs.setdefault(anc, rel_path)
    for norm_full, orig_path in restore_norm_map.items():
        if norm_full in ancestor_dirs:
            raise ValueError(
                f"Refusing rollback: intra-manifest file/directory collision between '{orig_path}' and '{ancestor_dirs[norm_full]}'"
            )

    restored: List[str] = []
    removed: List[str] = []
    for rel_path, src, dest in planned_restore:
        if apply:
            if dest.is_dir():
                raise ValueError(f"Refusing to overwrite directory during rollback: {rel_path}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
        restored.append(rel_path)
    for rel_path, dest in planned_remove:
        if apply:
            if _is_junction_or_symlink(dest) and dest.is_dir() and not dest.is_symlink():
                dest.rmdir()
            else:
                dest.unlink(missing_ok=True)
        removed.append(rel_path)

    mode_label = "Applied" if apply else "Dry-Run"
    print(
        f"[Rollback {mode_label}] source={bdir.name} restore={len(restored)} "
        f"remove={len(removed)} unchanged={len(unchanged)}"
    )
    return {"restored": restored, "removed": removed, "unchanged": unchanged}


def run_prune(
    keep_days: int = BACKUP_MAX_RETENTION_DAYS,
    apply: bool = False,
    repo_root: Optional[Path] = None,
    quiet_if_empty: bool = False,
) -> Dict[str, object]:
    """Previews or deletes backup/ entries older than keep_days (default 30). Never touches artifacts/."""
    if keep_days < 0:
        raise ValueError("keep_days must be non-negative")
    root = (repo_root or REPO_ROOT).resolve()
    now = _utc_now()
    cutoff_ts = now.timestamp() - (keep_days * 86400)
    today_utc = now.date()

    backup_candidates: List[Path] = []
    backup_base = root / "backup"
    if backup_base.is_dir() and not _is_junction_or_symlink(backup_base):
        entries = [e for e in backup_base.iterdir() if _is_prunable_backup_entry(e)]
        entries.sort(key=lambda d: (_parse_backup_utc(d), d.name), reverse=True)
        for item in entries:
            item_dt = _parse_backup_utc(item)
            if keep_days > 0 and item_dt.date() >= today_utc:
                continue
            if item_dt.timestamp() < cutoff_ts:
                backup_candidates.append(item)

    reclaimed_bytes = sum(_dir_size_bytes(p) for p in backup_candidates)
    deleted_backups: List[str] = []
    skipped_locked: List[str] = []

    if apply:
        reclaimed_bytes = 0
        for item in backup_candidates:
            item_bytes = _dir_size_bytes(item)
            err = _remove_entry_safe(item)
            rel_item = item.relative_to(root).as_posix()
            if err is None:
                deleted_backups.append(rel_item)
                reclaimed_bytes += item_bytes
            else:
                skipped_locked.append(f"{rel_item}: {err}")

    if not quiet_if_empty or backup_candidates or skipped_locked:
        mode_label = "Applied" if apply else "Dry-Run"
        reclaimed_mb = reclaimed_bytes / (1024 * 1024)
        print(
            f"[Prune {mode_label}] backups={len(deleted_backups) if apply else len(backup_candidates)} "
            f"skipped_locked={len(skipped_locked)} reclaimable={reclaimed_mb:.2f} MB"
        )
        for locked_note in skipped_locked:
            print(f"[Prune Skipped] {locked_note}", file=sys.stderr)
    return {
        "backup_candidates": [p.relative_to(root).as_posix() for p in backup_candidates],
        "deleted_backups": deleted_backups,
        "skipped_locked": skipped_locked,
        "reclaimed_bytes": reclaimed_bytes,
    }


def resolve_inspect_script(raw_path: str, repo_root: Path) -> Path:
    """Resolves a --tool script strictly inside artifacts/tools/ or .agents/scripts/."""
    root = repo_root.resolve()
    candidate = Path(raw_path.strip())
    if not candidate.is_absolute():
        candidate = root / candidate
    resolved = candidate.resolve()
    try:
        rel = resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"Script path outside repository root is blocked: {raw_path}") from exc
    parts_lower = tuple(p.lower() for p in rel.parts)
    in_allowed = any(
        len(parts_lower) > len(prefix) and parts_lower[: len(prefix)] == prefix
        for prefix in ALLOWED_INSPECT_SCRIPT_ROOTS
    )
    if not in_allowed:
        raise ValueError(
            f"Script must reside under artifacts/tools/ or .agents/scripts/: {rel.as_posix()}"
        )
    if resolved.suffix.lower() != ".py":
        raise ValueError(f"Only .py scripts are supported for --tool: {rel.as_posix()}")
    if not resolved.is_file():
        raise FileNotFoundError(f"Tool script not found: {rel.as_posix()}")
    return resolved


def _load_workflow_version(root: Path) -> Dict[str, str]:
    vf = root / ".agents" / "version.json"
    if not vf.is_file():
        return {"workflow_name": root.name, "workflow_version": "unversioned"}
    try:
        data = json.loads(vf.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return {
                "workflow_name": str(data.get("workflow_name") or root.name).strip(),
                "workflow_version": str(data.get("workflow_version") or "unversioned").strip(),
                "updated_at": str(data.get("updated_at") or "").strip(),
                "source_repo": str(data.get("source_repo") or "").strip(),
            }
    except (OSError, json.JSONDecodeError):
        pass
    return {"workflow_name": root.name, "workflow_version": "unversioned"}


def run_version(json_output: bool = False, repo_root: Optional[Path] = None) -> Dict[str, str]:
    root = (repo_root or REPO_ROOT).resolve()
    info = _load_workflow_version(root)
    if json_output:
        print(json.dumps(info, indent=2, ensure_ascii=False))
    else:
        print(f"{info['workflow_name']} {info['workflow_version']}")
    return info


def _is_valid_luhn(digits: str) -> bool:
    if not (13 <= len(digits) <= 19) or not digits.isdigit():
        return False
    total = 0
    parity = len(digits) % 2
    for idx, ch in enumerate(digits):
        d = int(ch)
        if idx % 2 == parity:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def _is_valid_thai_id(digits: str) -> bool:
    if len(digits) != 13 or not digits.isdigit():
        return False
    total = sum(int(digits[i]) * (13 - i) for i in range(12))
    check = (11 - (total % 11)) % 10
    return check == int(digits[12])


def _scan_text_for_pii(text: str) -> List[str]:
    findings: List[str] = []
    if re.search(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", text):
        findings.append("email")
    if re.search(r"\b\d{3}-\d{2}-\d{4}\b", text):
        findings.append("ssn")
    if re.search(
        r"(?<!\d)(?:\+66[ -]?\d{1,2}[ -]?\d{3}[ -]?\d{4}|0[689]\d[ -]\d{3}[ -]\d{4}|\+\d{1,3}[ -]\(?\d{2,4}\)?[ -]\d{3,4}[ -]\d{4})(?!\d)",
        text,
    ):
        findings.append("phone")
    for m in re.finditer(r"(?<!\d)(\d{13}|\d-\d{4}-\d{5}-\d{2}-\d)(?!\d)", text):
        raw_match = m.group(1)
        digits = re.sub(r"\D", "", raw_match)
        if not (digits[0] in "12345678" and _is_valid_thai_id(digits)):
            continue
        if "-" not in raw_match and 1400000000000 <= int(digits) <= 1999999999999:
            ctx_before = text[max(0, m.start() - 32) : m.start()]
            if not re.search(r"(?i)(?:citizen|national|thai_id|id_card|เลขบัตร|ประชาชน)", ctx_before):
                continue
        if "thai_id" not in findings:
            findings.append("thai_id")
        break
    for m in re.finditer(
        r"(?<!\d)(?:3[47]\d{2}[ -]?\d{6}[ -]?\d{5}|(?:4\d{3}|5[1-5]\d{2}|6(?:011|5\d{2}))(?:[ -]?\d{4}){2,3}(?:[ -]?\d{1,3})?)(?!\d)",
        text,
    ):
        digits = re.sub(r"\D", "", m.group(0))
        if 13 <= len(digits) <= 19 and _is_valid_luhn(digits):
            if "credit_card" not in findings:
                findings.append("credit_card")
            break
    return findings


def _scan_xlsx_formula_errors(xlsx_path: Path) -> List[str]:
    err_tokens = {"#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!"}
    max_sheet_bytes = 2 * 1024 * 1024
    max_sheets = 50
    found_errors: List[str] = []
    try:
        with zipfile.ZipFile(xlsx_path, "r") as zf:
            sheet_members = [
                m for m in zf.namelist() if m.startswith("xl/worksheets/") and m.endswith(".xml")
            ]
            if len(sheet_members) > max_sheets:
                found_errors.append(f"worksheet count {len(sheet_members)} exceeds cap ({max_sheets}); partial scan")
            for member in sheet_members[:max_sheets]:
                info = zf.getinfo(member)
                if info.file_size > max_sheet_bytes:
                    found_errors.append(f"{member}: oversized worksheet skipped ({info.file_size} > {max_sheet_bytes} bytes)")
                    continue
                with zf.open(member, "r") as mf:
                    xml_bytes = mf.read(max_sheet_bytes + 1)
                if len(xml_bytes) > max_sheet_bytes:
                    found_errors.append(f"{member}: oversized decompressed worksheet blocked (>{max_sheet_bytes} bytes)")
                    continue
                if b"<!DOCTYPE" in xml_bytes or b"<!ENTITY" in xml_bytes:
                    found_errors.append(f"{member}: unsafe XML DTD/ENTITY blocked")
                    continue
                root_el = ET.fromstring(xml_bytes)
                for cell in root_el.iter():
                    if not cell.tag.endswith("}c") and cell.tag != "c":
                        continue
                    cell_type = cell.attrib.get("t", "")
                    ref = cell.attrib.get("r", "?")
                    for child in cell:
                        if child.tag.endswith("}v") or child.tag == "v":
                            val = (child.text or "").strip()
                            if cell_type == "e" or val in err_tokens:
                                found_errors.append(f"{member}:{ref}={val or 'ERROR'}")
                                if len(found_errors) >= 10:
                                    return found_errors
    except (OSError, zipfile.BadZipFile, ET.ParseError) as exc:
        found_errors.append(f"unreadable xlsx ({exc})")
    return found_errors


def _run_domain_check(root: Path, profile: str) -> Tuple[int, str]:
    root = root.resolve()
    issues: List[str] = []
    notes: List[str] = []
    domains = ("coding", "visual-video", "docs-data") if profile == "all-in-one" else (profile,)
    if "visual-video" in domains:
        manifest_path = root / "assets" / "manifest.json"
        if manifest_path.is_file():
            if _has_ancestor_link_or_junction(manifest_path, root):
                issues.append("assets/manifest.json: symlink/junction blocked")
            else:
                try:
                    mdata = json.loads(_read_text_bounded(manifest_path, max_bytes=1024 * 1024))
                    entries = mdata.get("assets") if isinstance(mdata, dict) else (mdata if isinstance(mdata, list) else None)
                    if not isinstance(entries, list):
                        issues.append("assets/manifest.json: expected list or {'assets': [...]}")
                    else:
                        for item in entries:
                            rel_p = item.get("path") if isinstance(item, dict) else (item if isinstance(item, str) else "")
                            if not isinstance(rel_p, str) or not rel_p.strip():
                                issues.append("assets/manifest.json: entry missing 'path'")
                                continue
                            cand_p = Path(rel_p.strip())
                            if cand_p.is_absolute() or ".." in cand_p.parts or DRIVE_LETTER_RE.search(rel_p):
                                issues.append(f"assets/manifest.json: path outside repo root ({rel_p})")
                                continue
                            raw_target = root / cand_p
                            if _has_ancestor_link_or_junction(raw_target, root):
                                issues.append(f"assets/manifest.json: symlink/junction blocked ({rel_p})")
                                continue
                            try:
                                resolved_target = raw_target.resolve()
                                resolved_target.relative_to(root)
                            except (OSError, ValueError):
                                issues.append(f"assets/manifest.json: path outside repo root ({rel_p})")
                                continue
                            if not resolved_target.is_file():
                                issues.append(f"assets/manifest.json: missing asset ({rel_p})")
                            elif resolved_target.stat().st_size <= 0:
                                issues.append(f"assets/manifest.json: empty 0KB asset ({rel_p})")
                except (OSError, json.JSONDecodeError) as exc:
                    issues.append(f"assets/manifest.json: invalid JSON ({exc})")
    if "docs-data" in domains:
        out_dir = root / "output"
        if out_dir.is_dir() and not _has_ancestor_link_or_junction(out_dir, root):
            max_out_files = 100
            max_out_bytes = 262144
            scanned_out = 0
            skipped_cap = 0
            for item in sorted(out_dir.rglob("*")):
                if not item.is_file() or _has_ancestor_link_or_junction(item, root):
                    continue
                if scanned_out >= max_out_files:
                    skipped_cap += 1
                    continue
                scanned_out += 1
                rel = item.relative_to(root).as_posix()
                suf = item.suffix.lower()
                if suf == ".xlsx":
                    x_errs = _scan_xlsx_formula_errors(item)
                    if x_errs:
                        issues.append(f"{rel}: Excel formula error(s): {', '.join(x_errs[:5])}")
                elif suf in (".md", ".txt", ".csv", ".json", ".html"):
                    try:
                        fsize = item.stat().st_size
                    except OSError:
                        fsize = 0
                    if fsize > max_out_bytes:
                        notes.append(f"{rel}: truncated scan at {max_out_bytes} of {fsize} bytes")
                    txt = _read_text_bounded(item, max_bytes=max_out_bytes)
                    pii_hits = _scan_text_for_pii(txt)
                    if pii_hits:
                        issues.append(f"{rel}: unmasked PII detected ({', '.join(pii_hits)})")
                    ph_hits = [
                        t for t in PLACEHOLDER_RE.findall(txt) if t not in ("{{PLACEHOLDER}}", "{{PLACEHOLDERS}}")
                    ]
                    if ph_hits:
                        issues.append(f"{rel}: unfilled placeholder(s) ({', '.join(sorted(set(ph_hits))[:5])})")
            if skipped_cap:
                notes.append(f"output/: {skipped_cap} file(s) skipped beyond {max_out_files}-file cap")
    if "coding" in domains:
        for cfg in (
            root / "AGENTS.md",
            root / ".agents" / "ck" / "context.json",
            root / ".agents" / "templates" / "mcp_config.example.json",
        ):
            if cfg.is_file() and not _has_ancestor_link_or_junction(cfg, root):
                _, secret_hits = _redact_secrets_in_diff(_read_text_bounded(cfg))
                if secret_hits:
                    rel_cfg = cfg.relative_to(root).as_posix()
                    issues.append(f"{rel_cfg}: potential secret pattern(s) ({', '.join(secret_hits)})")
    if issues:
        lines = [f"  - {i}" for i in issues[:20]]
        lines.extend(f"  [Note] {n}" for n in notes[:5])
        return 1, "\n".join(lines)
    note_suffix = f" (notes: {'; '.join(notes[:3])})" if notes else ""
    return 0, f"[DomainCheck PASS] profile='{profile}' (0 issues){note_suffix}"


QUICK_INSPECT_TEST_FILTERS: Tuple[str, ...] = (
    "TestWorkflowHooks",
    "TestVerifyWorkflow",
    "test_backup_and_diff_existing_and_new_files",
    "test_rollback_dry_run_apply_and_sha256_mismatch",
    "test_log_turn_and_rolling_15_checkpoints",
    "test_learn_recall",
    "test_command_risk",
    "test_audit_diff",
    "test_bug_ledger",
    "test_suggest_tools",
)


def run_inspect(
    mode: str = "quick",
    tools: Optional[Sequence[str]] = None,
    timeout: int = 240,
    fail_fast: bool = False,
    domain_check: bool = False,
    audit_diff: bool = False,
    audit_diff_base: Optional[str] = None,
    test_filter: Optional[str] = None,
    json_output: bool = False,
    report: Optional[Path] = None,
    repo_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """Runs standardized workflow health gates and optional --tool scripts in one command."""
    root = (repo_root or REPO_ROOT).resolve()
    gates: List[Tuple[str, str, List[str]]] = []
    applied_test_filters: List[str] = []

    if mode in ("quick", "full"):
        verifier = root / ".agents" / "scripts" / "verify_workflow.py"
        if verifier.is_file():
            gates.append(("verify_workflow", "workflow", [sys.executable, str(verifier), "--root", str(root)]))
        scripts_dir = root / ".agents" / "scripts"
        if scripts_dir.is_dir() and list(scripts_dir.glob("test_*.py")):
            unittest_cmd = [
                sys.executable,
                "-m",
                "unittest",
                "discover",
                "-s",
                ".agents/scripts",
                "-p",
                "test_*.py",
            ]
            if test_filter is not None and test_filter.strip():
                patterns = [p.strip() for p in test_filter.split(",") if p.strip()]
                for pat in patterns:
                    unittest_cmd.extend(["-k", pat])
                applied_test_filters = patterns
            elif mode == "quick" and (scripts_dir / "test_workflow_ops_and_hooks.py").is_file():
                for pat in QUICK_INSPECT_TEST_FILTERS:
                    unittest_cmd.extend(["-k", pat])
                applied_test_filters = list(QUICK_INSPECT_TEST_FILTERS)
            gates.append(("workflow_unittest", "test", unittest_cmd))
    if mode == "full":
        ops_script = root / ".agents" / "scripts" / "workflow_ops.py"
        if ops_script.is_file():
            gates.append(
                (
                    "check_placeholders",
                    "setup",
                    [sys.executable, str(ops_script), "check-placeholders", "--repo-root", str(root)],
                )
            )

    for raw_tool in tools or []:
        resolved_tool = resolve_inspect_script(raw_tool, root)
        rel_tool = resolved_tool.relative_to(root).as_posix()
        gates.append((f"tool:{rel_tool}", "tool", [sys.executable, str(resolved_tool)]))

    results: List[Dict[str, Any]] = []
    failed = 0
    for name, category, cmd in gates:
        t0 = time.monotonic()
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                check=False,
            )
            exit_code = proc.returncode
            combined = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
            tail = "\n".join(line.rstrip() for line in combined.splitlines()[-12:])
            status = "PASS" if exit_code == 0 else "FAIL"
        except subprocess.TimeoutExpired:
            exit_code = 124
            tail = f"Timed out after {timeout}s"
            status = "FAIL"
        duration = round(time.monotonic() - t0, 3)
        results.append(
            {
                "name": name,
                "category": category,
                "status": status,
                "exit_code": exit_code,
                "duration_sec": duration,
                "tail_output": tail,
            }
        )
        if status != "PASS":
            failed += 1
            if fail_fast:
                break

    if domain_check and not (fail_fast and failed > 0):
        t0 = time.monotonic()
        active_prof = _resolve_active_profile(root)
        dc_exit, dc_out = _run_domain_check(root, active_prof)
        dc_status = "PASS" if dc_exit == 0 else "FAIL"
        results.append(
            {
                "name": f"domain_check:{active_prof}",
                "category": "domain",
                "status": dc_status,
                "exit_code": dc_exit,
                "duration_sec": round(time.monotonic() - t0, 3),
                "tail_output": dc_out,
            }
        )
        if dc_status != "PASS":
            failed += 1

    if audit_diff and not (fail_fast and failed > 0):
        t0 = time.monotonic()
        try:
            ad_rep = _import_workflow_risk().evaluate_audit_diff(
                base=audit_diff_base,
                repo_root=root,
            )
            ad_exit = int(ad_rep["exit_code"])
            ad_status = str(ad_rep["status"])
            ad_counts = ad_rep["counts"]
            ad_lines = [
                f"[Audit Diff {ad_status}] source={ad_rep.get('source', '')} "
                f"files={len(ad_rep['files_audited'])} findings={ad_counts['total']} "
                f"(critical={ad_counts['critical']}, major={ad_counts['major']})"
            ]
            for f_item in ad_rep["findings"][:10]:
                ad_lines.append(
                    f"  - [{f_item['severity'].upper()}] {f_item['rule']} @ {f_item['file']}:{f_item['line']}"
                )
            ad_tail = "\n".join(ad_lines)
        except Exception as exc:
            ad_exit = 1
            ad_status = "FAIL"
            ad_tail = f"audit-diff error: {exc}"
        results.append(
            {
                "name": "audit_diff",
                "category": "quality",
                "status": ad_status,
                "exit_code": ad_exit,
                "duration_sec": round(time.monotonic() - t0, 3),
                "tail_output": ad_tail,
            }
        )
        if ad_status != "PASS":
            failed += 1

    wf_info = _load_workflow_version(root)
    summary: Dict[str, Any] = {
        "timestamp": _format_rfc3339_utc(_utc_now()),
        "workflow_name": wf_info["workflow_name"],
        "workflow_version": wf_info["workflow_version"],
        "mode": mode,
        "test_filters": applied_test_filters,
        "overall_status": "PASS" if failed == 0 else "FAIL",
        "exit_code": 0 if failed == 0 else 1,
        "total_gates": len(results),
        "failed_gates": failed,
        "gates": results,
    }
    if report is not None:
        out_path = _resolve_safe_output_path(report, root)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if json_output:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        print(
            f"[Inspect {summary['overall_status']}] mode={mode} gates={len(results)} failed={failed}"
        )
        for item in results:
            print(
                f"  - [{item['status']}] {item['name']} (exit={item['exit_code']}, {item['duration_sec']}s)"
            )
    return summary


class _StrictArgumentParser(argparse.ArgumentParser):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        kwargs.setdefault("allow_abbrev", False)
        super().__init__(*args, **kwargs)


def build_parser() -> argparse.ArgumentParser:
    parser = _StrictArgumentParser(description="Portable Agent Workflow — Unified Ops CLI")
    subparsers = parser.add_subparsers(dest="command", required=True, parser_class=_StrictArgumentParser)

    b = subparsers.add_parser("backup", help="Create Pre-Action Backup with SHA-256 manifest.json")
    b.add_argument("--topic", required=True, help="Short slug for backup folder")
    b.add_argument("--desc", default=None, help="Backup description")
    b.add_argument("--repo-root", default=None, help="Override repository root")
    b.add_argument("files", nargs="+", help="File paths to back up")

    d = subparsers.add_parser("diff", help="Generate unified diff (-U1) against backup manifest")
    d.add_argument("--backup", default=None, help="Backup directory (defaults to latest)")
    d.add_argument("--output", default=None, help="Optional .diff output file path")
    d.add_argument("--force", action="store_true", help="Write .diff even when save_diff=false in context.json")
    d.add_argument("--repo-root", default=None, help="Override repository root")

    rb = subparsers.add_parser(
        "rollback", help="Preview or restore files & remove absent entries from a backup manifest"
    )
    rb.add_argument("--backup", default=None, help="Specific backup folder path (defaults to latest)")
    rb.add_argument("--apply", action="store_true", help="Apply rollback changes (default is dry-run preview)")
    rb.add_argument("--repo-root", default=None, help="Override repository root")

    pr = subparsers.add_parser(
        "prune", help="Preview or delete backup/ entries older than 30 days (never touches artifacts/)"
    )
    pr.add_argument(
        "--keep-days",
        type=int,
        default=BACKUP_MAX_RETENTION_DAYS,
        help="Maximum backup retention in days (default: 30)",
    )
    pr.add_argument("--apply", action="store_true", help="Delete expired backups (default is dry-run preview)")
    pr.add_argument("--repo-root", default=None, help="Override repository root")

    ins = subparsers.add_parser(
        "inspect", help="Run unified workflow health gates (+ optional --tool scripts under artifacts/tools/)"
    )
    ins.add_argument(
        "--mode",
        choices=("quick", "full", "tools-only"),
        default="quick",
        help="Inspection depth profile (default: quick)",
    )
    ins.add_argument(
        "--tool",
        action="append",
        default=[],
        help="Reusable .py tool script under artifacts/tools/ or .agents/scripts/ (repeatable)",
    )
    ins.add_argument("--timeout", type=int, default=240, help="Per-gate timeout in seconds (default: 240)")
    ins.add_argument("--fail-fast", action="store_true", help="Stop immediately on first failing gate")
    ins.add_argument(
        "--domain-check",
        action="store_true",
        help="Run optional pure-stdlib domain QA gate (Asset Manifest, PII/Excel errors in output/, or secret screening)",
    )
    ins.add_argument(
        "--audit-diff",
        action="store_true",
        help="Run Anti-Quick-Fix diff screening as an additional inspect gate",
    )
    ins.add_argument(
        "--audit-diff-base",
        default=None,
        help="Optional git ref or backup directory for --audit-diff",
    )
    ins.add_argument(
        "--test-filter",
        default=None,
        help="Optional unittest -k pattern (comma-separated) to run targeted workflow tests",
    )
    ins.add_argument("--json", action="store_true", dest="json_output", help="Output JSON report to stdout")
    ins.add_argument("--report", default=None, help="Optional output path to save JSON report")
    ins.add_argument("--repo-root", default=None, help="Override repository root")

    lg = subparsers.add_parser("log-turn", help="Log turn to Conversations/ and rotate checkpoints")
    lg.add_argument("--title", required=True, help="Turn title")
    lg.add_argument("--summary", required=True, help="Turn summary")
    lg.add_argument("--objective", default=None, help="Checkpoint active objective")
    lg.add_argument("--status", default="COMPLETED", help="Checkpoint status")
    lg.add_argument("--touched", nargs="*", default=None, help="Touched file paths")
    lg.add_argument("--decisions", nargs="*", default=None, help="Key decisions")
    lg.add_argument("--next", nargs="*", default=None, dest="next_steps", help="Pending next steps")
    lg.add_argument("--test-status", default=None, help="Test status summary")
    lg.add_argument("--criteria", nargs="*", default=None, help="Structured Acceptance Criteria statuses")
    lg.add_argument("--role", default="[👑 @lead]", help="Active role tag")
    lg.add_argument("--conversation-id", default=None, help="Source Antigravity conversation ID")
    lg.add_argument("--repo-root", default=None, help="Override repository root")

    su = subparsers.add_parser(
        "setup",
        help="Initial setup wizard: configure language, workflow profile (coding|visual-video|docs-data|all-in-one), optional .diff, Auto systems, and Tier 2 swarm pool",
    )
    su.add_argument("--lang", default=None, help="Preferred user chat & artifacts language (e.g., English, Thai)")
    su.add_argument(
        "--profile",
        choices=VALID_WORKFLOW_PROFILES,
        default=None,
        help="Workflow domain profile: coding, visual-video, docs-data, or all-in-one",
    )
    su.add_argument(
        "--save-diff",
        default=None,
        help="Whether to save code-editing .diff files under artifacts/diffs/ (on|off)",
    )
    su.add_argument(
        "--src-dir",
        default=None,
        help="Relative source directory to protect with Pre-Action Backup (e.g., src/ or app/)",
    )
    su.add_argument(
        "--protect-dir",
        dest="protect_dirs",
        action="append",
        default=[],
        help="Additional relative directory to protect with Pre-Action Backup (repeatable, e.g., --protect-dir scenes/ --protect-dir assets/)",
    )
    su.add_argument("--dry-run", action="store_true", help="Preview setup changes without modifying files")
    su.add_argument(
        "--auto-preset",
        choices=tuple(AUTO_FEATURE_PRESETS.keys()),
        default=None,
        help="Preset for optional Auto systems: minimal (all off), balanced (auto_boost+auto_fix), or full (all 5 on)",
    )
    su.add_argument("--auto-swarm", default=None, help="Enable or disable Tier 2 Auto-Swarm (on|off)")
    su.add_argument("--auto-boost", default=None, help="Enable or disable automatic Tier 1 auto-boost (on|off)")
    su.add_argument("--auto-learn", default=None, help="Enable or disable post-task auto-learn proposals (on|off)")
    su.add_argument("--auto-fix", default=None, help="Enable or disable Post-Approval Auto-Fix loops (on|off)")
    su.add_argument(
        "--auto-sibling-recheck",
        default=None,
        help="Enable or disable Optional Similar Root-Cause / Sibling Re-check prompts & diff hints (on|off)",
    )
    su.add_argument(
        "--swarm-pool",
        choices=VALID_SWARM_POOLS,
        default=None,
        help="Tier 2 Auto-Swarm model pool (used only when auto_swarm is enabled): gemini-first (default), claude-first, or gemini-only",
    )
    su.add_argument(
        "--swarm-trigger",
        choices=tuple(SWARM_TRIGGER_PRESETS.keys()),
        default=None,
        help="Conditional Tier 2 swarm trigger preset (used only when auto_swarm is enabled): standard, conservative, or aggressive",
    )
    su.add_argument("--swarm-min-files", type=int, default=None, help="Override minimum non-artifact modified files to trigger swarm (>= 2)")
    su.add_argument("--swarm-min-streams", type=int, default=None, help="Override minimum disjoint workstreams to trigger swarm (>= 2)")
    su.add_argument("--swarm-min-quota", type=int, default=None, help="Override minimum fallback/sole pool quota percentage (0-90)")
    su.add_argument(
        "--amber-policy",
        choices=VALID_AMBER_POLICIES,
        default=None,
        help="Runtime PreToolUse policy for Tier Amber commands: ask (default), force_ask (strict), or off (prompt-only)",
    )
    su.add_argument("--no-backup", action="store_true", help="Skip automatic Pre-Action Backup before applying")
    su.add_argument("--repo-root", default=None, help="Override repository root")

    sp = subparsers.add_parser(
        "scan-project",
        help="Analyze an existing project (nature, name, objective, tech stack, key directories, commands, Environment Preflight) and optionally populate workflow placeholders (--apply)",
    )
    sp.add_argument("--apply", action="store_true", help="Populate detected placeholders in workflow files (creates Pre-Action Backup first)")
    sp.add_argument("--profile", choices=VALID_WORKFLOW_PROFILES, default=None, help="Override profile used for Environment Preflight")
    sp.add_argument(
        "--exclude",
        dest="exclude_dirs",
        action="append",
        default=[],
        help="Additional top-level or nested directory name to exclude from scan (repeatable)",
    )
    sp.add_argument("--json", action="store_true", dest="json_output", help="Output scan results as JSON")
    sp.add_argument("--no-backup", action="store_true", help="Skip Pre-Action Backup when using --apply")
    sp.add_argument("--repo-root", default=None, help="Override repository root")

    pf = subparsers.add_parser(
        "preflight",
        help="Run Read-Only Environment Preflight checking recommended tools/packages for the active or specified workflow profile",
    )
    pf.add_argument("--profile", choices=VALID_WORKFLOW_PROFILES, default=None, help="Override workflow profile to check")
    pf.add_argument("--python", dest="python_exe", default=None, help="Optional project Python executable path for venv detection")
    pf.add_argument("--json", action="store_true", dest="json_output", help="Output preflight report as JSON")
    pf.add_argument("--repo-root", default=None, help="Override repository root")

    sl = subparsers.add_parser("set-language", help="Configure chat/artifacts language for first-time setup")
    sl.add_argument("--lang", required=True, help="Preferred user chat & artifacts language (e.g., English, Thai)")
    sl.add_argument("--no-backup", action="store_true", help="Skip automatic Pre-Action Backup before replacing")
    sl.add_argument("--repo-root", default=None, help="Override repository root")

    cp = subparsers.add_parser("check-placeholders", help="List remaining {{PLACEHOLDERS}} in workflow files")
    cp.add_argument("--fail-on-found", action="store_true", help="Exit 1 if unfilled placeholders remain")
    cp.add_argument("--guide", action="store_true", help="Show plain-language description and example for each placeholder")
    cp.add_argument("--active-only", action="store_true", help="Exclude optional MCP/hook extras and profile-optional tokens from scan")
    cp.add_argument("--profile", choices=VALID_WORKFLOW_PROFILES, default=None, help="Override workflow profile for optional filtering/examples")
    cp.add_argument("--json", action="store_true", dest="json_output", help="Output remaining placeholders as JSON")
    cp.add_argument("--repo-root", default=None, help="Override repository root")

    sp_set = subparsers.add_parser(
        "set-placeholders",
        help="Safely fill {{PLACEHOLDER}} values across workflow files (with Pre-Action Backup) or dismiss post-upgrade notice",
    )
    sp_set.add_argument(
        "--set",
        dest="set_items",
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="Placeholder assignment (repeatable, e.g. --set PROJECT_NAME='Acme API' --set TEST_COMMAND='pytest')",
    )
    sp_set.add_argument(
        "--dismiss-upgrade-notice",
        action="store_true",
        help="Clear the post-upgrade placeholder guidance reminder in .agents/ck/context.json",
    )
    sp_set.add_argument("--no-backup", action="store_true", help="Skip automatic Pre-Action Backup before replacing")
    sp_set.add_argument("--json", action="store_true", dest="json_output", help="Output result as JSON")
    sp_set.add_argument("--repo-root", default=None, help="Override repository root")

    ho = subparsers.add_parser("handoff", help="Generate new-window handoff packet (/handoff)")
    ho.add_argument("--objective", required=True, help="Active objective for the new chat window")
    ho.add_argument("--summary", default=None, help="Brief context summary")
    ho.add_argument("--completed", nargs="*", default=None, help="Completed and verified items")
    ho.add_argument("--settled", nargs="*", default=None, help="Session-settled decisions")
    ho.add_argument("--next", nargs="*", default=None, dest="next_steps", help="Pending next steps")
    ho.add_argument("--blockers", nargs="*", default=None, help="Open risks, blockers, or untested scope")
    ho.add_argument("--touched", nargs="*", default=None, help="Key touched relative file paths")
    ho.add_argument("--criteria", nargs="*", default=None, help="Structured Acceptance Criteria statuses")
    ho.add_argument("--conversation-id", default=None, help="Source Antigravity conversation ID for targeted context lookup")
    ho.add_argument("--repo-root", default=None, help="Override repository root")

    tk = subparsers.add_parser("task", help="Log, track, prioritize, and archive persistent tasks (.agents/ck/tasks.json)")
    tk.add_argument("action", choices=("add", "update", "list", "done", "archive"), help="Task operation")
    tk.add_argument("--id", dest="task_id", default=None, help="Task ID (e.g., T-001)")
    tk.add_argument("--title", default=None, help="Task title")
    tk.add_argument("--status", choices=TASK_VALID_STATUSES, default=None, help="Task status or list filter")
    tk.add_argument("--priority", choices=TASK_VALID_PRIORITIES, default=None, help="Task priority (P0-P3) or list filter")
    tk.add_argument("--progress", type=int, default=None, help="Completion percentage (0-100)")
    tk.add_argument("--owner", default=None, help="Assigned agent role or owner")
    tk.add_argument("--blueprint", default=None, help="Blueprint path or Stable U-ID reference")
    tk.add_argument("--depends-on", nargs="*", default=None, dest="depends_on", help="Dependency Task IDs")
    tk.add_argument("--blocker", default=None, help="Current blocker note")
    tk.add_argument("--next", dest="next_step", default=None, help="Next concrete step")
    tk.add_argument("--sort", choices=("priority", "id"), default=None, dest="sort_by", help="Sort order for list")
    tk.add_argument("--json", action="store_true", dest="json_output", help="Output JSON for list/archive")
    tk.add_argument("--repo-root", default=None, help="Override repository root")

    ver = subparsers.add_parser("version", help="Print canonical workflow name and version (.agents/version.json)")
    ver.add_argument("--json", action="store_true", dest="json_output", help="Output version metadata as JSON")
    ver.add_argument("--repo-root", default=None, help="Override repository root")

    cu = subparsers.add_parser(
        "context-usage",
        help="Show 4-level Context Memory Usage bar from transcript.jsonl (green/yellow/orange/red)",
    )
    cu.add_argument("--transcript", default=None, help="Explicit path to transcript.jsonl")
    cu.add_argument("--conversation-id", default=None, help="Conversation ID to inspect")
    cu.add_argument("--capacity", type=int, default=None, help="Override token capacity (default: 1,000,000)")
    cu.add_argument("--model", default=None, help="Fallback model name for capacity inference")
    cu.add_argument("--json", action="store_true", dest="json_output", help="Output JSON telemetry")
    cu.add_argument("--repo-root", default=None, help="Override repository root")

    st = subparsers.add_parser(
        "stats",
        help="Show quantitative workflow telemetry (tasks, bugs, confessions, backups, ADR, learning, context usage)",
    )
    st.add_argument("--transcript", default=None, help="Explicit path to transcript.jsonl")
    st.add_argument("--conversation-id", default=None, help="Conversation ID to include context usage")
    st.add_argument("--json", action="store_true", dest="json_output", help="Output JSON telemetry")
    st.add_argument("--repo-root", default=None, help="Override repository root")

    lrn = subparsers.add_parser(
        "learn",
        help="Evolutionary Learning & Recall CLI (.agents/ck/learning_memory.json v1.2.0)",
    )
    lrn.add_argument("action", choices=LEARNING_VALID_ACTIONS, help="Learning memory action")
    lrn.add_argument("--type", dest="error_type", default=None, help="Error type/category (for record-error)")
    lrn.add_argument("--context", default=None, help="Error context (auto-normalized for fingerprinting)")
    lrn.add_argument("--resolution", default=None, help="Verified resolution or fix note (for record-error)")
    lrn.add_argument("--root-cause", dest="root_cause", default=None, help="Verified underlying root cause")
    lrn.add_argument("--tags", nargs="*", default=None, help="Optional tags (space or comma separated)")
    lrn.add_argument("--files", nargs="*", default=None, help="Affected relative file paths (space or comma separated)")
    lrn.add_argument("--file", dest="recall_files", action="append", default=None, help="Target file path for learn recall (repeatable)")
    lrn.add_argument("--failed-approach", dest="failed_approach", action="append", default=None, help="Dead-end approach that failed (repeatable; prevents retrying)")
    lrn.add_argument("--verify-cmd", dest="verify_cmd", default=None, help="Command used to verify the fix")
    lrn.add_argument("--severity", choices=LEARNING_VALID_SEVERITIES, default=None, help="Severity level (critical|major|minor|info)")
    lrn.add_argument("--category", default=None, help="Correction category (for record-correction)")
    lrn.add_argument("--mistake", default=None, help="What the agent got wrong (for record-correction)")
    lrn.add_argument("--preferred", default=None, help="Preferred user behavior/rule (for record-correction)")
    lrn.add_argument("--query", default=None, help="Search query text (for learn recall)")
    lrn.add_argument("--limit", type=int, default=5, help="Max results for learn recall (default: 5)")
    lrn.add_argument("--include-retired", action="store_true", help="Include RETIRED entries in learn recall")
    lrn.add_argument("--record-telemetry", action="store_true", help="Record recall telemetry in existing learning_memory.json (learn recall)")
    lrn.add_argument("--id", dest="entry_id", default=None, help="Learning entry ID (COR-*, ERR-*, or PAT-*)")
    lrn.add_argument("--target", choices=LEARNING_VALID_TARGETS, default=None, help="Promotion target")
    lrn.add_argument("--result", dest="outcome", choices=LEARNING_VALID_OUTCOMES, default=None, help="Outcome result (for verify-outcome)")
    lrn.add_argument("--op", dest="profile_op", choices=LEARNING_PROFILE_OPS, default=None, help="Profile op (set|remove|list)")
    lrn.add_argument("--key", dest="profile_key", default=None, help="User preference key (for profile)")
    lrn.add_argument("--rule", dest="profile_rule", default=None, help="User preference rule text (for profile --op set)")
    lrn.add_argument("--note", default=None, help="Optional note for promote/dismiss/verify-outcome")
    lrn.add_argument("--min-count", type=int, default=3, help="Candidate threshold for learn mine (default: 3)")
    lrn.add_argument("--candidates-only", action="store_true", help="List AUTO_LEARN_CANDIDATE and PROMOTED_RECURRING entries")
    lrn.add_argument("--save-solution", action="store_true", help="Write artifacts/solutions/ note on promote")
    lrn.add_argument("--stale-days", type=int, default=60, help="Stale threshold in days for prune (default: 60)")
    lrn.add_argument("--apply", action="store_true", help="Apply prune deletions (default is dry-run)")
    lrn.add_argument("--force", action="store_true", help="Re-evaluate PROMOTED/DISMISSED/RETIRED status")
    lrn.add_argument("--json", action="store_true", dest="json_output", help="Output JSON")
    lrn.add_argument("--repo-root", default=None, help="Override repository root")

    bg = subparsers.add_parser(
        "bug",
        help="Structured Bug Ledger CLI (.agents/ck/bugs.json + artifacts/bug-reports/README.md sync)",
    )
    bg.add_argument("action", choices=BUG_VALID_ACTIONS, help="Bug ledger action")
    bg.add_argument("--id", dest="bug_id", default=None, help="Bug ID (e.g., BUG-001)")
    bg.add_argument("--title", default=None, help="Bug title (for add)")
    bg.add_argument("--severity", choices=BUG_VALID_SEVERITIES, default=None, help="Bug severity (critical|major|minor)")
    bg.add_argument("--status", choices=BUG_VALID_STATUSES, default=None, help="Bug status filter or update value")
    bg.add_argument("--symptom", default=None, help="Observed bug symptom/repro")
    bg.add_argument("--root-cause", dest="root_cause", default=None, help="Verified root cause (required to close critical/major)")
    bg.add_argument("--resolution", default=None, help="Fix description")
    bg.add_argument("--verify-cmd", dest="verify_cmd", default=None, help="Verification command (required to close critical/major)")
    bg.add_argument("--files", nargs="*", default=None, help="Affected relative file paths")
    bg.add_argument("--tags", nargs="*", default=None, help="Bug tags")
    bg.add_argument("--failed-approach", dest="failed_approach", action="append", default=None, help="Failed fix approach to avoid repeating (repeatable)")
    bg.add_argument("--record-learning", action="store_true", help="Record closed bug into learning_memory.json")
    bg.add_argument("--json", action="store_true", dest="json_output", help="Output JSON")
    bg.add_argument("--repo-root", default=None, help="Override repository root")

    cc = subparsers.add_parser(
        "check-command",
        help="Classify shell command risk (Red/Amber/Green) with 4-part guidance (what, risk, dry-run, rollback)",
    )
    cc.add_argument("command_text", help="Shell command string to evaluate")
    cc.add_argument("--fail-on", choices=("red", "amber"), default=None, help="Exit non-zero on matching or higher risk tier")
    cc.add_argument("--json", action="store_true", dest="json_output", help="Output JSON")

    cs = subparsers.add_parser(
        "check-swarm",
        help="Evaluate Tier 2 Auto-Swarm trigger criteria from .agents/ck/context.json",
    )
    cs.add_argument("--files", nargs="*", default=[], help="Planned target file paths")
    cs.add_argument("--streams", type=int, default=1, help="Number of disjoint parallel workstreams (default: 1)")
    cs.add_argument("--quota", type=int, default=None, help="Optional known fallback/sole pool quota percentage (0-100)")
    cs.add_argument("--json", action="store_true", dest="json_output", help="Output JSON")
    cs.add_argument("--repo-root", default=None, help="Override repository root")

    ad = subparsers.add_parser(
        "audit-diff",
        help="Anti-Quick-Fix Diff Gate: scan added/modified lines for 5 shortcut anti-patterns",
    )
    ad.add_argument("--base", default=None, help="Optional git ref (e.g. HEAD) or backup directory path")
    ad.add_argument("--diff-file", default=None, help="Optional path to a unified diff file to audit directly")
    ad.add_argument("--json", action="store_true", dest="json_output", help="Output JSON")
    ad.add_argument("--repo-root", default=None, help="Override repository root")

    st_tools = subparsers.add_parser(
        "suggest-tools",
        help="Recommend and verify appropriate tools for a user task across 4 layers (CLI/local, Harness, Preflight stack, Plugins/MCP)",
    )
    st_tools.add_argument("--task", required=True, help="Plain-language description of the user task or problem")
    st_tools.add_argument("--profile", choices=VALID_WORKFLOW_PROFILES, default=None, help="Override workflow profile")
    st_tools.add_argument("--check-env", action="store_true", help="Probe real local tool availability via preflight")
    st_tools.add_argument("--python", dest="python_exe", default=None, help="Optional project Python executable for venv detection")
    st_tools.add_argument("--json", action="store_true", dest="json_output", help="Output JSON")
    st_tools.add_argument("--repo-root", default=None, help="Override repository root")

    adr = subparsers.add_parser(
        "adr",
        help="Record an Architecture Decision Record (ADR-NNN) in artifacts/project-memory/ and update README",
    )
    adr.add_argument("--title", required=True, help="Concise ADR title")
    adr.add_argument("--context", default="", help="Why this architectural decision was needed")
    adr.add_argument("--decision", required=True, help="What was decided and enforced")
    adr.add_argument("--status", default="Accepted", help="Decision status")
    adr.add_argument("--refs", nargs="*", default=None, help="Optional reference links/notes")
    adr.add_argument("--id", dest="adr_id", default=None, help="Optional explicit ADR ID (e.g., ADR-001)")
    adr.add_argument("--json", action="store_true", dest="json_output", help="Output JSON")
    adr.add_argument("--repo-root", default=None, help="Override repository root")

    icp = subparsers.add_parser(
        "install-context-plugin",
        help="Install the bundled Context & Quota Pie-Chart sidecar plugin into ~/.gemini/config/plugins/context-meter",
    )
    icp.add_argument("--dest", default=None, help="Override plugin destination directory")
    icp.add_argument("--language", default=None, help="Override plugin UI language (Thai -> th, otherwise en)")
    icp.add_argument("--repo-root", default=None, help="Override repository root")
    return parser


TASK_VALID_STATUSES = ("pending", "in_progress", "blocked", "done")
TASK_VALID_PRIORITIES = ("P0", "P1", "P2", "P3")
TASK_PRIORITY_RANK = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
TASK_STATUS_URGENCY = {"blocked": 0, "in_progress": 1, "pending": 2, "done": 3}


def _register_diff_in_readme(
    out_path: Path,
    root: Path,
    diff_line_count: int,
    changed_count: int,
    backup_name: str,
) -> None:
    diffs_dir = (root / "artifacts" / "diffs").resolve()
    try:
        rel_from_diffs = out_path.resolve().relative_to(diffs_dir).as_posix()
    except ValueError:
        return
    if out_path.name.lower() == "readme.md":
        return
    diffs_readme = diffs_dir / "README.md"
    if diffs_readme.is_file():
        existing = diffs_readme.read_text(encoding="utf-8", errors="replace")
        if f"./{rel_from_diffs})" in existing or f"({rel_from_diffs})" in existing or rel_from_diffs in existing:
            return
    date_match = re.match(r"^(\d{4}-\d{2}-\d{2})/", rel_from_diffs)
    date_label = date_match.group(1) if date_match else _utc_now().strftime("%Y-%m-%d")
    safe_stem = re.sub(r"[\r\n\[\]]+", " ", out_path.stem).strip()
    bullet = (
        f"- {date_label} — [Diff: `{safe_stem}` ({changed_count} file(s), {diff_line_count} lines, "
        f"backup `{backup_name}`)](./{rel_from_diffs})"
    )
    _insert_readme_bullet(
        diffs_readme,
        bullet,
        default_heading="# Unified Diffs Catalog",
    )


def _normalize_priority(raw: Optional[str]) -> Optional[str]:
    if raw is None:
        return None
    val = raw.strip().upper()
    if val not in TASK_VALID_PRIORITIES:
        raise ValueError(f"Invalid priority '{raw}'. Expected one of: {', '.join(TASK_VALID_PRIORITIES)}")
    return val


def _normalize_depends_on(items: Optional[List[str]]) -> List[str]:
    if not items:
        return []
    seen: set[str] = set()
    cleaned: List[str] = []
    for raw in items:
        tok = str(raw).strip()
        if tok and tok not in seen:
            seen.add(tok)
            cleaned.append(tok)
    return cleaned


def _summarize_handoff_tasks(repo_root: Path) -> List[str]:
    tasks_path = repo_root / ".agents" / "ck" / "tasks.json"
    if not tasks_path.is_file() or _is_junction_or_symlink(tasks_path):
        return []
    try:
        data = json.loads(tasks_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    items = data.get("tasks") if isinstance(data, dict) else None
    if not isinstance(items, list):
        return []
    selected: List[Dict[str, Any]] = []
    for t in items:
        if not isinstance(t, dict):
            continue
        st = str(t.get("status") or "").strip()
        prio = str(t.get("priority") or "P2").strip().upper()
        if st in ("in_progress", "blocked") or (st == "pending" and prio in ("P0", "P1")):
            selected.append(t)
    selected.sort(
        key=lambda t: (
            TASK_STATUS_URGENCY.get(str(t.get("status") or ""), 9),
            TASK_PRIORITY_RANK.get(str(t.get("priority") or "P2").upper(), 9),
            str(t.get("id") or ""),
        )
    )
    lines: List[str] = []
    for t in selected[:15]:
        tid = _clean_handoff_inline(t.get("id") or "T-?").replace("`", "'")
        st = _clean_handoff_inline(t.get("status") or "pending")
        prio = _clean_handoff_inline(t.get("priority") or "P2").upper()
        prog = t.get("progress", 0)
        prog_num = prog if isinstance(prog, int) and not isinstance(prog, bool) else 0
        title = _clean_handoff_inline(t.get("title") or "").replace("`", "'")
        parts = [f"`{tid}` [{prio} {st} {prog_num}%] {title}"]
        owner = _clean_handoff_inline(t.get("owner") or "")
        if owner:
            parts.append(f"owner={owner}")
        bp = _clean_handoff_inline(t.get("blueprint_ref") or "")
        if bp:
            parts.append(f"ref={bp}")
        deps = t.get("depends_on")
        if isinstance(deps, list) and deps:
            parts.append(f"deps={','.join(_clean_handoff_inline(d) for d in deps)}")
        blocker = _clean_handoff_inline(t.get("blocker") or "")
        if blocker:
            parts.append(f"blocker={blocker}")
        nxt = _clean_handoff_inline(t.get("next_step") or "")
        if nxt:
            parts.append(f"next={nxt}")
        lines.append(" | ".join(parts))
    return lines


def _load_tasks_store(tasks_path: Path) -> Dict[str, Any]:
    if not tasks_path.is_file():
        return {"schema_version": "1.1.0", "updated_at": "", "tasks": [], "archived_tasks": []}
    try:
        data = json.loads(tasks_path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("tasks"), list):
            data["tasks"] = [t for t in data["tasks"] if isinstance(t, dict)]
            raw_arch = data.get("archived_tasks")
            data["archived_tasks"] = [t for t in raw_arch if isinstance(t, dict)] if isinstance(raw_arch, list) else []
            return data
    except (OSError, json.JSONDecodeError):
        pass
    raise ValueError(f"Corrupt or unsupported tasks store: {tasks_path}")


def _save_tasks_store(tasks_path: Path, store: Dict[str, Any]) -> None:
    tasks_path.parent.mkdir(parents=True, exist_ok=True)
    store["schema_version"] = "1.1.0"
    store["updated_at"] = _format_rfc3339_utc(_utc_now())
    _atomic_write_text(tasks_path, json.dumps(store, indent=2, ensure_ascii=False) + "\n")


def _next_task_id(tasks: List[Dict[str, Any]], archived: Optional[List[Dict[str, Any]]] = None) -> str:
    max_num = 0
    for item in list(tasks) + list(archived or []):
        if not isinstance(item, dict):
            continue
        raw_id = str(item.get("id") or "")
        m = re.match(r"^T-(\d+)$", raw_id)
        if m:
            max_num = max(max_num, int(m.group(1)))
    return f"T-{max_num + 1:03d}"


def run_task(
    action: str,
    task_id: Optional[str] = None,
    title: Optional[str] = None,
    status: Optional[str] = None,
    progress: Optional[int] = None,
    blocker: Optional[str] = None,
    next_step: Optional[str] = None,
    priority: Optional[str] = None,
    depends_on: Optional[List[str]] = None,
    owner: Optional[str] = None,
    blueprint: Optional[str] = None,
    sort_by: Optional[str] = None,
    json_output: bool = False,
    repo_root: Optional[Path] = None,
) -> Dict[str, Any]:
    root = (repo_root or REPO_ROOT).resolve()
    tasks_path = root / ".agents" / "ck" / "tasks.json"
    if _is_junction_or_symlink(tasks_path) or _is_junction_or_symlink(tasks_path.parent):
        raise ValueError(f"Refusing to access tasks store through symlink/junction: {tasks_path}")
    if progress is not None and not (0 <= progress <= 100):
        raise ValueError("Progress must be between 0 and 100")
    if status is not None and status not in TASK_VALID_STATUSES:
        raise ValueError(f"Invalid status '{status}'. Expected one of: {', '.join(TASK_VALID_STATUSES)}")
    norm_priority = _normalize_priority(priority)
    _assert_no_secrets(task_id, title, owner, blueprint, blocker, next_step, *(depends_on or []))
    if task_id is not None and not task_id.strip():
        raise ValueError("Task --id must not be empty or whitespace-only.")

    if action == "list":
        store = _load_tasks_store(tasks_path)
        tasks = store["tasks"]
        archived = store["archived_tasks"]
        filtered = [
            t
            for t in tasks
            if (not status or t.get("status") == status)
            and (not norm_priority or str(t.get("priority") or "P2").upper() == norm_priority)
        ]
        if sort_by == "priority":
            filtered.sort(
                key=lambda t: (
                    TASK_PRIORITY_RANK.get(str(t.get("priority") or "P2").upper(), 9),
                    TASK_STATUS_URGENCY.get(str(t.get("status") or ""), 9),
                    str(t.get("id") or ""),
                )
            )
        elif sort_by == "id":
            filtered.sort(key=lambda t: str(t.get("id") or ""))
        result = {"total": len(filtered), "archived_total": len(archived), "tasks": filtered}
        if json_output:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        elif not filtered:
            print("[Tasks] No matching tasks.")
        else:
            print(f"[Tasks] total={len(filtered)} (archived={len(archived)})")
            for t in filtered:
                prio_tag = f"{str(t.get('priority') or 'P2').upper()} " if t.get("priority") else ""
                meta: List[str] = []
                if t.get("owner"):
                    meta.append(f"owner={t['owner']}")
                if t.get("blueprint_ref"):
                    meta.append(f"ref={t['blueprint_ref']}")
                if isinstance(t.get("depends_on"), list) and t["depends_on"]:
                    meta.append(f"deps={','.join(str(d) for d in t['depends_on'])}")
                if t.get("blocker"):
                    meta.append(f"blocker={t['blocker']}")
                if t.get("next_step"):
                    meta.append(f"next={t['next_step']}")
                suffix = (" | " + " | ".join(meta)) if meta else ""
                print(
                    f"  - {t.get('id', '?')} [{prio_tag}{t.get('status', 'pending')} {t.get('progress', 0)}%] "
                    f"{t.get('title', '')}{suffix}"
                )
        return result

    with _file_lock(tasks_path.parent / ".tasks.lock"):
        store = _load_tasks_store(tasks_path)
        tasks: List[Dict[str, Any]] = store["tasks"]
        archived: List[Dict[str, Any]] = store["archived_tasks"]
        now_iso = _format_rfc3339_utc(_utc_now())

        if action == "add":
            if not title or not title.strip():
                raise ValueError("Task 'add' requires --title")
            new_id = (task_id.strip() if task_id is not None else _next_task_id(tasks, archived))
            if any(str(t.get("id")) == new_id for t in tasks + archived):
                raise ValueError(f"Task ID '{new_id}' already exists")
            item: Dict[str, Any] = {
                "id": new_id,
                "title": title.strip(),
                "status": status or "pending",
                "priority": norm_priority or "P2",
                "progress": 100 if (status == "done") else (progress if progress is not None else 0),
                "owner": (owner or "").strip(),
                "blueprint_ref": (blueprint or "").strip(),
                "depends_on": _normalize_depends_on(depends_on),
                "blocker": (blocker or "").strip(),
                "next_step": (next_step or "").strip(),
                "updated_at": now_iso,
            }
            tasks.append(item)
            _save_tasks_store(tasks_path, store)
            print(f"[Task Added] {item['id']} [{item['priority']} {item['status']} {item['progress']}%] {item['title']}")
            return item

        if action in ("update", "done"):
            if not task_id or not task_id.strip():
                raise ValueError(f"Task '{action}' requires --id")
            target = next((t for t in tasks if str(t.get("id")) == task_id.strip()), None)
            if target is None:
                raise KeyError(f"Task ID '{task_id}' not found")
            if action == "done":
                target["status"] = "done"
                target["progress"] = 100
                target["blocker"] = ""
                if next_step is not None:
                    target["next_step"] = next_step.strip()
            else:
                if title is not None and title.strip():
                    target["title"] = title.strip()
                if status is not None:
                    target["status"] = status
                    if status == "done":
                        if progress is None:
                            target["progress"] = 100
                        if blocker is None:
                            target["blocker"] = ""
                if progress is not None:
                    target["progress"] = progress
                if blocker is not None:
                    target["blocker"] = blocker.strip()
                if next_step is not None:
                    target["next_step"] = next_step.strip()
            if norm_priority is not None:
                target["priority"] = norm_priority
            if owner is not None:
                target["owner"] = owner.strip()
            if blueprint is not None:
                target["blueprint_ref"] = blueprint.strip()
            if depends_on is not None:
                target["depends_on"] = _normalize_depends_on(depends_on)
            target["updated_at"] = now_iso
            _save_tasks_store(tasks_path, store)
            tag = "Task Done" if action == "done" else "Task Updated"
            print(
                f"[{tag}] {target.get('id', '?')} [{target.get('status', 'pending')} {target.get('progress', 0)}%] "
                f"{target.get('title', '')}"
            )
            return target

        if action == "archive":
            moved: List[Dict[str, Any]] = []
            if task_id is not None:
                target = next((t for t in tasks if str(t.get("id")) == task_id.strip()), None)
                if target is None:
                    raise KeyError(f"Task ID '{task_id}' not found")
                if str(target.get("status")) != "done":
                    raise ValueError(f"Only 'done' tasks can be archived (got status='{target.get('status')}')")
                tasks.remove(target)
                target["archived_at"] = now_iso
                archived.append(target)
                moved.append(target)
            else:
                remaining: List[Dict[str, Any]] = []
                for t in tasks:
                    if str(t.get("status")) == "done":
                        t["archived_at"] = now_iso
                        archived.append(t)
                        moved.append(t)
                    else:
                        remaining.append(t)
                store["tasks"] = remaining
            _save_tasks_store(tasks_path, store)
            res = {"archived": [t.get("id") for t in moved], "remaining": len(store["tasks"])}
            if json_output:
                print(json.dumps(res, indent=2, ensure_ascii=False))
            else:
                print(f"[Task Archived] count={len(moved)} remaining={len(store['tasks'])}")
            return res

        raise ValueError(f"Unsupported task action: {action}")


LEARNING_MEMORY_SCHEMA_VERSION = "1.2.0"
LEARNING_VALID_TARGETS: Tuple[str, ...] = ("test", "hook", "rule", "skill", "cli", "solution")
LEARNING_VALID_ACTIONS: Tuple[str, ...] = (
    "record-error",
    "record-correction",
    "recall",
    "mine",
    "list",
    "promote",
    "dismiss",
    "verify-outcome",
    "profile",
    "prune",
)
LEARNING_VALID_OUTCOMES: Tuple[str, ...] = ("effective", "recurred", "obsolete")
LEARNING_VALID_SEVERITIES: Tuple[str, ...] = ("critical", "major", "minor", "info")
LEARNING_PROFILE_OPS: Tuple[str, ...] = ("set", "remove", "list")
LEARNING_PROFILE_MAX_ITEMS = 10
if (_SCRIPT_DIR / "workflow_learning.py").is_file():
    _wl_mod = _import_workflow_learning()
    LEARNING_SECRET_PATTERNS = _wl_mod.LEARNING_SECRET_PATTERNS
    LEARNING_MINE_RULES = _wl_mod.LEARNING_MINE_RULES
else:
    LEARNING_SECRET_PATTERNS = (("secret", PLACEHOLDER_SECRET_RE),)
    LEARNING_MINE_RULES = ()
BUG_VALID_ACTIONS: Tuple[str, ...] = ("add", "list", "update", "close", "summary")
BUG_VALID_SEVERITIES: Tuple[str, ...] = ("critical", "major", "minor")
BUG_VALID_STATUSES: Tuple[str, ...] = ("open", "in_progress", "resolved", "wontfix")
ADR_ARCH_EXACT = {"AGENTS.md", ".agents/hooks.json", ".agents/version.json"}
ADR_ARCH_PREFIXES: Tuple[str, ...] = (
    ".agents/rules/",
    ".agents/agents/",
    ".agents/skills/",
    ".agents/scripts/",
    ".agents/workflows/",
    ".agents/templates/",
)
ADR_MINOR_CHANGE_MIN_FILES = 3


def _assert_no_secrets(*values: Optional[str]) -> None:
    if (_SCRIPT_DIR / "workflow_learning.py").is_file():
        _import_workflow_learning().assert_no_secrets(*values)
        return
    for val in values:
        if val and PLACEHOLDER_SECRET_RE.search(str(val)):
            raise ValueError("Refused to store entry: potential secret detected.")


def _learning_memory_path(repo_root: Path) -> Path:
    return _import_workflow_learning().learning_memory_path(repo_root)


def _load_learning_memory(mem_path: Path) -> Dict[str, Any]:
    return _import_workflow_learning().load_learning_memory(mem_path)


def _save_learning_memory(mem_path: Path, store: Dict[str, Any]) -> None:
    _import_workflow_learning().save_learning_memory(mem_path, store)


def _compute_error_signature(error_type: str, context: str) -> str:
    return _import_workflow_learning().compute_error_signature(error_type, context)


def _summarize_learning_counts(root: Path) -> Dict[str, Any]:
    return _import_workflow_learning().summarize_learning_counts(root)


def _find_learning_entry(store: Dict[str, Any], raw_id: str) -> Tuple[str, str]:
    return _import_workflow_learning().find_learning_entry(store, raw_id)


def run_learn(
    action: str,
    error_type: Optional[str] = None,
    context: Optional[str] = None,
    resolution: Optional[str] = None,
    root_cause: Optional[str] = None,
    tags: Optional[Sequence[str]] = None,
    files: Optional[Sequence[str]] = None,
    failed_approach: Optional[Union[str, Sequence[str]]] = None,
    failed_approaches: Optional[Sequence[str]] = None,
    verify_cmd: Optional[str] = None,
    severity: Optional[str] = None,
    category: Optional[str] = None,
    mistake: Optional[str] = None,
    preferred: Optional[str] = None,
    query: Optional[str] = None,
    limit: int = 5,
    include_retired: bool = False,
    record_telemetry: bool = False,
    entry_id: Optional[str] = None,
    target: Optional[str] = None,
    outcome: Optional[str] = None,
    profile_op: Optional[str] = None,
    profile_key: Optional[str] = None,
    profile_rule: Optional[str] = None,
    note: Optional[str] = None,
    min_count: int = 3,
    candidates_only: bool = False,
    save_solution: bool = False,
    stale_days: int = 60,
    apply: bool = False,
    force: bool = False,
    json_output: bool = False,
    quiet: bool = False,
    repo_root: Optional[Path] = None,
    now_utc: Optional[datetime] = None,
) -> Dict[str, Any]:
    """Delegates Evolutionary Learning & Recall CLI operations to workflow_learning.py."""
    return _import_workflow_learning().run_learn(
        action=action,
        error_type=error_type,
        context=context,
        resolution=resolution,
        root_cause=root_cause,
        tags=tags,
        files=files,
        failed_approach=failed_approach,
        failed_approaches=failed_approaches,
        verify_cmd=verify_cmd,
        severity=severity,
        category=category,
        mistake=mistake,
        preferred=preferred,
        query=query,
        limit=limit,
        include_retired=include_retired,
        record_telemetry=record_telemetry,
        entry_id=entry_id,
        target=target,
        outcome=outcome,
        profile_op=profile_op,
        profile_key=profile_key,
        profile_rule=profile_rule,
        note=note,
        min_count=min_count,
        candidates_only=candidates_only,
        save_solution=save_solution,
        stale_days=stale_days,
        apply=apply,
        force=force,
        json_output=json_output,
        quiet=quiet,
        repo_root=(repo_root or REPO_ROOT),
        now_utc=now_utc,
        load_tasks_fn=_load_tasks_store,
    )


def run_bug(
    action: str,
    bug_id: Optional[str] = None,
    title: Optional[str] = None,
    severity: Optional[str] = None,
    status: Optional[str] = None,
    symptom: Optional[str] = None,
    root_cause: Optional[str] = None,
    resolution: Optional[str] = None,
    verify_cmd: Optional[str] = None,
    files: Optional[Sequence[str]] = None,
    tags: Optional[Sequence[str]] = None,
    failed_approach: Optional[Union[str, Sequence[str]]] = None,
    record_learning: bool = False,
    json_output: bool = False,
    repo_root: Optional[Path] = None,
    now_utc: Optional[datetime] = None,
) -> Dict[str, Any]:
    """Delegates structured Bug Ledger CLI operations to workflow_learning.py."""
    return _import_workflow_learning().run_bug(
        action=action,
        bug_id=bug_id,
        title=title,
        severity=severity,
        status=status,
        symptom=symptom,
        root_cause=root_cause,
        resolution=resolution,
        verify_cmd=verify_cmd,
        files=files,
        tags=tags,
        failed_approach=failed_approach,
        record_learning=record_learning,
        json_output=json_output,
        repo_root=(repo_root or REPO_ROOT),
        now_utc=now_utc,
    )


def run_check_command(
    command: str,
    fail_on: Optional[str] = None,
    json_output: bool = False,
) -> Dict[str, Any]:
    """Delegates 3-tier command risk classification to workflow_risk.py."""
    return _import_workflow_risk().run_check_command(
        command=command,
        fail_on=fail_on,
        json_output=json_output,
    )


def run_check_swarm(
    files: Sequence[str],
    streams: int = 1,
    quota: Optional[int] = None,
    json_output: bool = False,
    repo_root: Optional[Path] = None,
) -> Dict[str, Any]:
    if streams < 1:
        raise ValueError("--streams must be >= 1")
    if quota is not None and not (0 <= quota <= 100):
        raise ValueError("--quota must be between 0 and 100")
    root = (repo_root or REPO_ROOT).resolve()
    ok, reason = should_trigger_swarm(
        modified_files=files,
        disjoint_streams=streams,
        fallback_quota_pct=quota,
        repo_root=root,
    )
    ck = _load_context_json(root)
    meaningful = _collect_meaningful_paths(files)
    pool = str(ck.get("swarm_pool") or DEFAULT_SWARM_POOL).strip().lower()
    if pool not in VALID_SWARM_POOLS:
        pool = DEFAULT_SWARM_POOL
    criteria = _resolve_swarm_criteria(ck)
    report: Dict[str, Any] = {
        "should_swarm": ok,
        "reason": reason,
        "auto_swarm_enabled": _is_auto_feature_enabled(root, "auto_swarm", default=False),
        "non_artifact_file_count": len(meaningful),
        "disjoint_streams": streams,
        "fallback_quota_pct": quota,
        "swarm_pool": pool,
        "swarm_criteria": criteria,
        "skill_path": ".agents/skills/auto-swarm/SKILL.md",
        "next_step": (
            "Read .agents/skills/auto-swarm/SKILL.md and invoke swarm after /approve and Pre-Action Backup."
            if ok
            else "Stay in Tier 0/1 (in-line or invoke_subagent) unless the user explicitly invokes /swarm."
        ),
    }
    if json_output:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        status = "TRIGGER" if ok else "SKIP"
        print(f"[CheckSwarm {status}] {reason} | pool={pool}")
        print(f"  Next: {report['next_step']}")
    return report


def run_audit_diff(
    base: Optional[str] = None,
    diff_file: Optional[Path] = None,
    json_output: bool = False,
    repo_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """Delegates Anti-Quick-Fix diff auditing to workflow_risk.py."""
    return _import_workflow_risk().run_audit_diff(
        base=base,
        diff_file=diff_file,
        json_output=json_output,
        repo_root=(repo_root or REPO_ROOT),
    )


TOOL_PROVISIONING_CATALOG: Dict[str, Dict[str, str]] = {
    "git": {
        "purpose": "Version history, diff inspection, and safe checkpoints",
        "install_cmd": "Install Git from https://git-scm.com/downloads (or winget/brew/apt install git)",
        "fallback": "Use `workflow_ops.py backup` + `workflow_ops.py diff` for non-Git projects",
    },
    "ruff": {
        "purpose": "Fast Python linting, formatting, and static bug screening",
        "install_cmd": "python -m pip install ruff",
        "fallback": "Use `python -m py_compile` and `verify_workflow.py` for syntax checks",
    },
    "pytest": {
        "purpose": "Python unit and integration test execution",
        "install_cmd": "python -m pip install pytest",
        "fallback": "Use built-in `python -m unittest discover` (zero dependencies)",
    },
    "uv": {
        "purpose": "Fast isolated Python environment and dependency manager",
        "install_cmd": "python -m pip install uv",
        "fallback": "Use built-in `python -m venv .venv` and `pip`",
    },
    "node": {
        "purpose": "JavaScript/TypeScript runtime and frontend tooling",
        "install_cmd": "Install Node.js LTS from https://nodejs.org/",
        "fallback": "Use Python stdlib tools for backend/data workflows",
    },
    "npm": {
        "purpose": "Node.js package manager and script runner",
        "install_cmd": "Bundled with Node.js LTS (https://nodejs.org/)",
        "fallback": "Use pnpm or built-in runtime scripts if already present",
    },
    "pnpm": {
        "purpose": "Fast disk-efficient Node.js package manager",
        "install_cmd": "corepack enable pnpm (or npm install -g pnpm)",
        "fallback": "Use `npm` bundled with Node.js",
    },
    "eslint": {
        "purpose": "JavaScript/TypeScript static analysis and linting",
        "install_cmd": "npm install --save-dev eslint",
        "fallback": "Use `tsc --noEmit` for TypeScript static checks",
    },
    "vitest": {
        "purpose": "Fast JavaScript/TypeScript unit and component tests",
        "install_cmd": "npm install --save-dev vitest",
        "fallback": "Use built-in `node --test` (Node 18+)",
    },
    "playwright": {
        "purpose": "Headless browser automation, E2E testing, and UI screenshots",
        "install_cmd": "npm install --save-dev @playwright/test && npx playwright install",
        "fallback": "Delegate live visual UI inspection to Antigravity's built-in `browser` subagent",
    },
    "ffmpeg": {
        "purpose": "Video/audio transcoding, trimming, muxing, and frame extraction",
        "install_cmd": "winget install Gyan.FFmpeg (Windows) | brew install ffmpeg (macOS) | apt install ffmpeg (Linux)",
        "fallback": "Inspect short videos/audio directly with multimodal `read_file`",
    },
    "ffprobe": {
        "purpose": "Inspect exact video/audio resolution, FPS, codecs, and duration",
        "install_cmd": "Bundled with FFmpeg installation",
        "fallback": "Inspect media directly with multimodal `read_file`",
    },
    "pillow": {
        "purpose": "Programmatic image resizing, cropping, format conversion, and layout checks",
        "install_cmd": "python -m pip install pillow",
        "fallback": "Use `image-generator` subagent or multimodal `read_file` for visual inspection",
    },
    "moviepy": {
        "purpose": "Scriptable Python video editing and compositing",
        "install_cmd": "python -m pip install moviepy",
        "fallback": "Use direct `ffmpeg` CLI commands",
    },
    "google-genai": {
        "purpose": "Official Google Gemini SDK for multimodal, image, audio, and video generation",
        "install_cmd": "python -m pip install google-genai",
        "fallback": "Use Antigravity's built-in `image-generator` subagent or `gemini-api` plugin CLI",
    },
    "pandas": {
        "purpose": "Tabular data cleaning, joins, aggregation, and CSV/Excel analysis",
        "install_cmd": "python -m pip install pandas",
        "fallback": "Use Python stdlib `csv`, `json`, and `statistics` for small datasets",
    },
    "numpy": {
        "purpose": "Fast vectorized numerical and statistical computation",
        "install_cmd": "python -m pip install numpy",
        "fallback": "Use Python stdlib `math` and `statistics`",
    },
    "openpyxl": {
        "purpose": "Read, write, and format `.xlsx` spreadsheets with formulas",
        "install_cmd": "python -m pip install openpyxl",
        "fallback": "Inspect spreadsheets with multimodal `read_file` or export to CSV",
    },
    "duckdb": {
        "purpose": "Fast local SQL analytics over CSV, Parquet, and JSON files",
        "install_cmd": "python -m pip install duckdb",
        "fallback": "Use Python stdlib `sqlite3` for local relational SQL queries",
    },
    "matplotlib": {
        "purpose": "Static publication-ready charts and plots from Python",
        "install_cmd": "python -m pip install matplotlib",
        "fallback": "Render interactive inline charts using `generative_ui`",
    },
    "seaborn": {
        "purpose": "Statistical data visualizations built on Matplotlib",
        "install_cmd": "python -m pip install seaborn",
        "fallback": "Use `matplotlib` or interactive `generative_ui` charts",
    },
    "plotly": {
        "purpose": "Interactive HTML dashboards and zoomable data visualizations",
        "install_cmd": "python -m pip install plotly",
        "fallback": "Render interactive inline charts using `generative_ui`",
    },
    "pypdf": {
        "purpose": "PDF text extraction, splitting, and merging",
        "install_cmd": "python -m pip install pypdf",
        "fallback": "Inspect PDF pages directly with multimodal `read_file`",
    },
    "pdfplumber": {
        "purpose": "Accurate PDF table and layout extraction",
        "install_cmd": "python -m pip install pdfplumber",
        "fallback": "Inspect PDF pages visually with multimodal `read_file`",
    },
    "python-docx": {
        "purpose": "Generate and edit Microsoft Word (`.docx`) documents",
        "install_cmd": "python -m pip install python-docx",
        "fallback": "Read `.docx` via multimodal `read_file` or author Markdown reports",
    },
    "python-pptx": {
        "purpose": "Generate and edit PowerPoint (`.pptx`) slide decks",
        "install_cmd": "python -m pip install python-pptx",
        "fallback": "Read `.pptx` via multimodal `read_file` or render interactive slides via `generative_ui`",
    },
    "reportlab": {
        "purpose": "Programmatic PDF report generation from Python",
        "install_cmd": "python -m pip install reportlab",
        "fallback": "Generate clean Markdown or HTML reports",
    },
}

_TASK_CLI_RULES: Tuple[Tuple[re.Pattern[str], str, str], ...] = (
    (
        re.compile(r"(?:bug|fix|error|fail|crash|debug|rca|broken|บั๊ก|แก้บั๊ก|ผิดพลาด|พัง|ล้มเหลว)", re.IGNORECASE),
        "python .agents/scripts/workflow_ops.py learn recall --query \"<symptom>\" && python .agents/scripts/workflow_ops.py bug add --title \"<title>\" --severity major",
        "Recall prior verified fixes/dead-ends first and track defects in the structured Bug Ledger.",
    ),
    (
        re.compile(r"(?:diff|audit|review|quality|refactor|shortcut|quick[- ]?fix|ตรวจ|ออดิท|รีวิว|แก้โค้ด)", re.IGNORECASE),
        "python .agents/scripts/workflow_ops.py audit-diff && python .agents/scripts/workflow_ops.py inspect --mode quick",
        "Run deterministic Anti-Quick-Fix diff screening and fast workflow verification.",
    ),
    (
        re.compile(r"(?:deploy|migrate|migration|database|sql|drop|delete|publish|terraform|kubectl|docker|release|force|สิทธิ์|ลบ|ฐานข้อมูล)", re.IGNORECASE),
        "python .agents/scripts/workflow_ops.py check-command \"<cmd>\" && python .agents/scripts/workflow_ops.py backup --topic \"<topic>\" <files...>",
        "Classify command risk (Red/Amber/Green) with dry-run & rollback guidance and create a SHA-256 backup before mutating.",
    ),
    (
        re.compile(r"(?:setup|onboard|existing|scan|init|config|placeholder|ตั้งค่า|โปรเจกต์เดิม|สำรวจ)", re.IGNORECASE),
        "python .agents/scripts/workflow_ops.py scan-project && python .agents/scripts/workflow_ops.py preflight",
        "Auto-detect project structure/stack and verify local tool readiness before configuring.",
    ),
    (
        re.compile(r"(?:architecture|design|blueprint|schema|adr|decision|สถาปัตย์|ออกแบบ|พิมพ์เขียว)", re.IGNORECASE),
        "python .agents/scripts/workflow_ops.py learn recall --query \"<topic>\" && python .agents/scripts/workflow_ops.py adr --title \"<t>\" --context \"<c>\" --decision \"<d>\"",
        "Check prior ADRs/lessons before designing and record architectural decisions cleanly.",
    ),
    (
        re.compile(r"(?:context|handoff|long|quota|compact|session|task|งานค้าง|ส่งต่องาน|โควตา)", re.IGNORECASE),
        "python .agents/scripts/workflow_ops.py context-usage && python .agents/scripts/workflow_ops.py task list --sort priority",
        "Check 4-level context usage and prioritize cross-session tasks before handing off.",
    ),
    (
        re.compile(r"(?:large|many files|parallel|team|multi-module|migrate all|swarm|หลายไฟล์|ขนาน|โปรเจกต์ใหญ่)", re.IGNORECASE),
        "python .agents/scripts/workflow_ops.py check-swarm --files <f...> --streams <N> --json",
        "Evaluate Tier 2 Auto-Swarm criteria (auto_swarm, swarm_criteria, swarm_pool) before reading .agents/skills/auto-swarm/SKILL.md.",
    ),
)

_TASK_HARNESS_RULES: Tuple[Tuple[re.Pattern[str], str, str, str], ...] = (
    (
        re.compile(r"(?:unclear|idea|explore|brainstorm|requirement|spec|ไม่ชัด|เริ่มโปรเจกต์|ความต้องการ|ไอเดีย)", re.IGNORECASE),
        "/grill-me",
        "native_slash_command",
        "Interactive requirement interview to surface hidden edge cases and decisions before planning (user types `/grill-me` + Enter).",
    ),
    (
        re.compile(r"(?:plan|architecture|design|blueprint|roadmap|multi-step|วางแผน|ออกแบบ|พิมพ์เขียว|โครงสร้าง)", re.IGNORECASE),
        "/plan",
        "native_slash_command",
        "Step-by-step planning mode before editing files (user types `/plan` + Enter, or delegate to `@planner`).",
    ),
    (
        re.compile(r"(?:hard|complex|stuck|intermittent|race|persistent|deep|ซับซ้อน|แก้ไม่ตก|บั๊กยาก|วนซ้ำ)", re.IGNORECASE),
        "/auto-boost (or native /boost after 3 failed attempts)",
        "workflow_skill_or_native",
        "Runs 2-angle parallel investigation + deep synthesis + bounded 3-round verify loop before escalating to native `/boost`.",
    ),
    (
        re.compile(r"(?:web|website|ui|frontend|page|click|login|form|browser|playwright|react|next|vue|เว็บ|หน้าเว็บ|เบราว์เซอร์)", re.IGNORECASE),
        "browser subagent (/browser)",
        "builtin_subagent",
        "Operates the built-in webview browser to test live interactive UI, clicks, forms, and visual rendering.",
    ),
    (
        re.compile(r"(?:image|poster|thumbnail|mockup|logo|banner|graphic|illustration|ภาพ|รูปภาพ|ออกแบบภาพ|โลโก้)", re.IGNORECASE),
        "image-generator subagent + multimodal read_file",
        "builtin_subagent",
        "Generates/edits visual assets from a brief and inspects rendered outputs visually.",
    ),
    (
        re.compile(r"(?:chart|graph|diagram|dashboard|interactive|demo|prototype|visualize|กราฟ|แผนภาพ|แดชบอร์ด|สาธิต)", re.IGNORECASE),
        "generative_ui",
        "builtin_skill",
        "Renders interactive HTML widgets, charts, or visual walkthroughs inline in chat without mutating project files.",
    ),
    (
        re.compile(r"(?:pdf|docx|pptx|xlsx|csv|excel|spreadsheet|video|audio|mp4|mp3|เอกสาร|สเปรดชีต|วิดีโอ|เสียง)", re.IGNORECASE),
        "multimodal read_file",
        "builtin_tool",
        "Directly inspects PDFs, Word/PowerPoint/Excel files, images, audio, and video frames natively.",
    ),
    (
        re.compile(r"(?:schedule|cron|every day|recurring|daily|weekly|timer|automate|ตั้งเวลา|ประจำวัน|อัตโนมัติ)", re.IGNORECASE),
        "/schedule (automation)",
        "native_slash_command",
        "Schedules recurring cron jobs or one-shot background timers (user types `/schedule` + Enter).",
    ),
    (
        re.compile(r"(?:large|many files|parallel|team|multi-module|migrate all|หลายไฟล์|ขนาน|โปรเจกต์ใหญ่)", re.IGNORECASE),
        "/teamwork (or Tier 2 swarm when auto_swarm=on)",
        "native_slash_command",
        "Coordinates parallel agents across disjoint workstreams for large multi-file initiatives.",
    ),
)

_TASK_MARKETPLACE_RULES: Tuple[Tuple[re.Pattern[str], str, str], ...] = (
    (
        re.compile(r"(?:github|\bpr\b|pull request|github actions|issue|repo|release|กิตฮับ)", re.IGNORECASE),
        "GitHub Plugin (`gh` CLI)",
        "Manage PRs, issues, CI runs, and releases cleanly instead of brittle web scraping or manual curl calls.",
    ),
    (
        re.compile(r"(?:figma|design token|component spec|ฟิกมา)", re.IGNORECASE),
        "Figma Plugin / MCP (`antigravity-plugins-partners/plugin/figma`)",
        "Inspect live Figma frames, tokens, and Code Connect mappings directly.",
    ),
    (
        re.compile(r"(?:canva|social post|brand kit|แคนวา)", re.IGNORECASE),
        "Canva Plugin / MCP (`antigravity-plugins-partners/plugin/canva`)",
        "Create, resize, and brand-check Canva designs directly.",
    ),
    (
        re.compile(r"(?:notion|workspace wiki|โนชัน)", re.IGNORECASE),
        "Notion Plugin / MCP (`antigravity-plugins-partners/plugin/notion`)",
        "Read and update Notion docs, specs, and databases directly.",
    ),
    (
        re.compile(r"(?:supabase|postgres|rls|pgvector|ซูพาเบส)", re.IGNORECASE),
        "Supabase Plugin / MCP (`antigravity-plugins-partners/plugin/supabase`)",
        "Manage Supabase schemas, auth, storage, and Postgres queries safely.",
    ),
    (
        re.compile(r"(?:cloudflare|wrangler|workers|durable object|turnstile|\bd1\b|\br2\b|\bkv\b|คลาวด์แฟลร์)", re.IGNORECASE),
        "Cloudflare Plugin (`cf` CLI / `wrangler`)",
        "Build, profile, and deploy Workers, D1, KV, R2, and Turnstile with official tooling.",
    ),
    (
        re.compile(r"(?:google drive|gdrive|google sheets|gsheets|gmail|google docs|google slides|กูเกิลชีต|กูเกิลไดรฟ์)", re.IGNORECASE),
        "Google Workspace Plugins (`gdrive` / `gsheets`)",
        "Read/write Google Drive files and Sheets via sanctioned OAuth plugins rather than manual exports.",
    ),
    (
        re.compile(r"(?:devtools|lighthouse|core web vitals|puppeteer|web perf|performance profile|ความเร็วเว็บ)", re.IGNORECASE),
        "Chrome DevTools Plugin (`antigravity-plugins-official/plugin/chrome-devtools-plugin`)",
        "Run deep Chrome DevTools traces, Lighthouse audits, and DOM/network debugging.",
    ),
    (
        re.compile(r"(?:vercel|netlify|deploy web|โฮสติ้ง|ดีพลอย)", re.IGNORECASE),
        "Vercel / Netlify Hosting Plugin",
        "Inspect deployments, environment variables, and edge logs directly.",
    ),
    (
        re.compile(r"(?:stripe|payment|billing|checkout|ชำระเงิน)", re.IGNORECASE),
        "Stripe Plugin (`antigravity-plugins-partners/plugin/stripe`)",
        "Inspect Stripe objects, webhooks, and test-mode billing safely.",
    ),
    (
        re.compile(r"(?:linear|jira|ticket|sprint|ทิกเก็ต)", re.IGNORECASE),
        "Linear Plugin (`antigravity-plugins-partners/plugin/linear`)",
        "Sync issues, cycles, and project tracking directly.",
    ),
    (
        re.compile(r"(?:gemini api|live api|tts|speech|genie|omni|embedding|rag|เจมิไน)", re.IGNORECASE),
        "Gemini API Plugin (`gemini-api` CLI + Docs MCP)",
        "Use up-to-date Google GenAI SDK docs and CLI media/research tooling.",
    ),
)

_DOMAIN_SIGNAL_PATTERNS: Dict[str, re.Pattern[str]] = {
    "visual-video": re.compile(
        r"(?:video|audio|ffmpeg|ffprobe|mp4|mov|render|storyboard|thumbnail|image|poster|graphic|design|animation|clip|subtitle|วิดีโอ|ตัดต่อ|ภาพ|เสียง|แอนิเมชัน)",
        re.IGNORECASE,
    ),
    "docs-data": re.compile(
        r"(?:csv|excel|xlsx|spreadsheet|pandas|duckdb|dataframe|dataset|analytics|statistics|chart|plot|pdf|docx|pptx|report|slide|sql|ข้อมูล|วิเคราะห์|รายงาน|ตาราง|สเปรดชีต|กราฟ|เอกสาร)",
        re.IGNORECASE,
    ),
    "coding": re.compile(
        r"(?:code|api|backend|frontend|app|web|script|bug|test|lint|refactor|python|typescript|javascript|node|react|next|git|cli|hook|โค้ด|บั๊ก|ทดสอบ|เว็บ|ระบบ|สคริปต์)",
        re.IGNORECASE,
    ),
}


def _scan_local_tools_catalog(root: Path, task_text: str) -> List[Dict[str, Any]]:
    tools_dir = root / "artifacts" / "tools"
    if not tools_dir.is_dir() or _is_junction_or_symlink(tools_dir):
        return []
    readme_lines: List[str] = []
    readme = tools_dir / "README.md"
    if readme.is_file() and not _is_junction_or_symlink(readme):
        readme_lines = readme.read_text(encoding="utf-8", errors="replace").splitlines()

    task_tokens = set(re.findall(r"[a-z0-9_]{2,}|[\u0E00-\u0E7F]{2,}", task_text.lower()))
    found: List[Dict[str, Any]] = []
    for item in sorted(tools_dir.rglob("*")):
        if not item.is_file() or item.name.lower() == "readme.md" or _is_junction_or_symlink(item):
            continue
        if item.suffix.lower() not in {".py", ".sh", ".ps1", ".js", ".mjs", ".ts"}:
            continue
        rel = item.relative_to(root).as_posix()
        desc = ""
        for ln in readme_lines:
            if item.name in ln or rel in ln:
                desc = re.sub(r"^\s*[-*]\s*", "", ln).strip()
                break
        haystack = f"{item.stem} {rel} {desc}".lower()
        hay_tokens = set(re.findall(r"[a-z0-9_]{2,}|[\u0E00-\u0E7F]{2,}", haystack))
        overlap = sorted(task_tokens.intersection(hay_tokens))
        found.append(
            {
                "path": rel,
                "name": item.name,
                "description": desc or f"Reusable local helper script ({rel})",
                "run_cmd": f"python .agents/scripts/workflow_ops.py inspect --mode tools-only --tool {rel}"
                if item.suffix.lower() == ".py"
                else rel,
                "matched_tokens": overlap,
                "relevance": len(overlap),
            }
        )
    found.sort(key=lambda x: (-int(x["relevance"]), x["path"]))
    return found


def run_suggest_tools(
    task: str,
    profile: Optional[str] = None,
    check_env: bool = False,
    python_exe: Optional[str] = None,
    json_output: bool = False,
    repo_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """Recommends and verifies tools for a task across 4 layers (CLI/local, Harness, Preflight stack, Plugins/MCP)."""
    clean_task = str(task or "").strip()
    if not clean_task:
        raise ValueError("suggest-tools requires a non-empty --task description.")
    root = (repo_root or REPO_ROOT).resolve()
    active_profile = _resolve_active_profile(root, profile=profile)

    matched_domains = [dom for dom, pat in _DOMAIN_SIGNAL_PATTERNS.items() if pat.search(clean_task)]
    if active_profile == "all-in-one":
        effective_domains = matched_domains or ["coding", "visual-video", "docs-data"]
    elif profile is not None:
        effective_domains = [active_profile] + [d for d in matched_domains if d != active_profile]
    else:
        effective_domains = matched_domains or [active_profile]

    if len(set(matched_domains)) >= 2:
        recommended_profile = "all-in-one"
    elif len(matched_domains) == 1:
        recommended_profile = matched_domains[0]
    else:
        recommended_profile = active_profile

    workflow_cli: List[Dict[str, str]] = []
    seen_cli: set[str] = set()
    for pat, cmd_str, why in _TASK_CLI_RULES:
        if pat.search(clean_task) and cmd_str not in seen_cli:
            seen_cli.add(cmd_str)
            workflow_cli.append({"command": cmd_str, "why": why})
    if not workflow_cli:
        workflow_cli.append(
            {
                "command": "python .agents/scripts/workflow_ops.py learn recall --query \"<topic>\" && python .agents/scripts/workflow_ops.py inspect --mode quick",
                "why": "Check past lessons first and confirm workflow health before making edits.",
            }
        )

    local_helpers = _scan_local_tools_catalog(root, clean_task)

    native_harness: List[Dict[str, str]] = []
    seen_harness: set[str] = set()
    for pat, name, kind, why in _TASK_HARNESS_RULES:
        if pat.search(clean_task) and name not in seen_harness:
            seen_harness.add(name)
            native_harness.append({"tool": name, "kind": kind, "why": why})
    if not native_harness:
        native_harness.append(
            {
                "tool": "/plan (or /grill-me if scope is unclear)",
                "kind": "native_slash_command",
                "why": "Clarify goals and align on an approved checklist before modifying files.",
            }
        )

    probe_profile = "all-in-one" if len(effective_domains) > 1 else effective_domains[0]
    preflight_data: Optional[Dict[str, Any]] = None
    available_set: set[str] = set()
    missing_set: set[str] = set()
    if check_env:
        preflight_data = _probe_environment_preflight(
            probe_profile, repo_root=root, python_exe=python_exe
        )
        available_set = set(preflight_data.get("available") or [])
        missing_set = set(preflight_data.get("missing_recommended") or [])

    task_low = clean_task.lower()
    domain_stack: List[Dict[str, Any]] = []
    seen_tools: set[str] = set()
    for dom in effective_domains:
        spec = PROFILE_PREFLIGHT_SPECS.get(dom, {})
        ordered_labels: List[str] = []
        for group_key in ("binaries", "python_binaries", "node_binaries", "python_modules"):
            for _raw_cmd, label in spec.get(group_key, ()):
                if label not in ordered_labels:
                    ordered_labels.append(label)
        for label in ordered_labels:
            if label in seen_tools:
                continue
            seen_tools.add(label)
            meta = TOOL_PROVISIONING_CATALOG.get(
                label,
                {
                    "purpose": f"Recommended {dom} stack tool",
                    "install_cmd": f"Install `{label}` using your package manager",
                    "fallback": "Use built-in language or Antigravity tools",
                },
            )
            direct_hit = label.lower() in task_low or any(
                kw in task_low for kw in meta["purpose"].lower().split()[:4] if len(kw) >= 4
            )
            if check_env:
                if label in available_set:
                    status = "ready"
                elif label in missing_set:
                    status = "missing"
                else:
                    status = "not_applicable"
            else:
                status = "not_checked"
            domain_stack.append(
                {
                    "tool": label,
                    "domain": dom,
                    "status": status,
                    "direct_match": direct_hit,
                    "purpose": meta["purpose"],
                    "install_cmd": meta["install_cmd"],
                    "fallback": meta["fallback"],
                }
            )
    domain_stack.sort(
        key=lambda item: (
            0 if item["direct_match"] else 1,
            0 if item["status"] == "ready" else (1 if item["status"] == "missing" else 2),
            item["domain"],
            item["tool"],
        )
    )

    marketplace_and_mcp: List[Dict[str, str]] = []
    seen_mp: set[str] = set()
    for pat, plugin_name, why in _TASK_MARKETPLACE_RULES:
        if pat.search(clean_task) and plugin_name not in seen_mp:
            seen_mp.add(plugin_name)
            marketplace_and_mcp.append({"plugin_or_mcp": plugin_name, "why": why})

    result: Dict[str, Any] = {
        "task": clean_task,
        "active_profile": active_profile,
        "recommended_profile": recommended_profile,
        "matched_domains": effective_domains,
        "env_checked": check_env,
        "layers": {
            "workflow_cli": workflow_cli,
            "local_helpers": local_helpers,
            "native_harness": native_harness,
            "domain_stack": domain_stack,
            "marketplace_and_mcp": marketplace_and_mcp,
        },
    }
    if preflight_data is not None:
        result["preflight"] = preflight_data

    if json_output:
        _safe_print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        _safe_print(
            f"[Suggest Tools] profile={active_profile} (recommended={recommended_profile}, domains={','.join(effective_domains)})"
        )
        _safe_print("  1. Workflow CLI:")
        for c in workflow_cli:
            _safe_print(f"     - {c['command']}  # {c['why']}")
        if local_helpers:
            _safe_print("  1b. Existing Local Helpers (artifacts/tools/ — reuse first):")
            for lh in local_helpers[:5]:
                _safe_print(f"     - {lh['path']} ({lh['description']})")
        _safe_print("  2. Native Antigravity Tools / Slash Commands:")
        for nh in native_harness:
            _safe_print(f"     - {nh['tool']} [{nh['kind']}]: {nh['why']}")
        _safe_print("  3. Domain Stack & Readiness:")
        for ds in domain_stack[:8]:
            st_tag = f"[{ds['status'].upper()}]"
            extra = f" | Install: {ds['install_cmd']}" if ds["status"] == "missing" else ""
            _safe_print(f"     - {ds['tool']} ({ds['domain']}) {st_tag}: {ds['purpose']}{extra}")
        if marketplace_and_mcp:
            _safe_print("  4. Marketplace Plugins / MCP Guidance:")
            for mp in marketplace_and_mcp:
                _safe_print(f"     - {mp['plugin_or_mcp']}: {mp['why']}")
    return result


def _touched_triggers_adr_reminder(touched_files: Sequence[str]) -> bool:
    has_arch_change = False
    has_adr_update = False
    exact_cmp = {_norm_case_path(p) for p in ADR_ARCH_EXACT}
    prefixes_cmp = tuple(_norm_case_path(p) for p in ADR_ARCH_PREFIXES)
    for raw in touched_files:
        norm = re.sub(r"/+", "/", str(raw or "").strip().replace("\\", "/"))
        while norm.startswith("./"):
            norm = norm[2:]
        if norm in ("", "."):
            continue
        cmp_norm = _norm_case_path(norm)
        low = norm.casefold()
        if low.startswith("artifacts/project-memory/"):
            has_adr_update = True
        if (
            cmp_norm in exact_cmp
            or any(cmp_norm.startswith(p) for p in prefixes_cmp)
            or low.endswith(".diff")
        ):
            has_arch_change = True
    non_artifact_files = _collect_meaningful_paths(touched_files, extra_ignored=("backup/",))
    return (
        has_arch_change or len(non_artifact_files) >= ADR_MINOR_CHANGE_MIN_FILES
    ) and not has_adr_update


def _summarize_adr_catalog(root: Path) -> Dict[str, Any]:
    pm_dir = root / "artifacts" / "project-memory"
    readme = pm_dir / "README.md"
    numbers: set[int] = set()
    latest_date = ""
    if readme.is_file() and not _is_junction_or_symlink(readme):
        for raw_line in readme.read_text(encoding="utf-8", errors="replace").splitlines():
            dm = re.match(r"^\s*-\s*(\d{4}-\d{2}-\d{2})\b", raw_line)
            if dm and dm.group(1) > latest_date:
                latest_date = dm.group(1)
            for nm in re.finditer(r"\bADR-(\d+)\b", raw_line, re.IGNORECASE):
                numbers.add(int(nm.group(1)))
    if pm_dir.is_dir() and not _is_junction_or_symlink(pm_dir):
        for md in pm_dir.rglob("*.md"):
            if md.name.lower() == "readme.md" or _is_junction_or_symlink(md):
                continue
            try:
                text = md.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for nm in re.finditer(r"^##\s+ADR-(\d+)\b", text, re.IGNORECASE | re.MULTILINE):
                numbers.add(int(nm.group(1)))
    max_num = max(numbers) if numbers else 0
    return {
        "count": len(numbers),
        "max_number": max_num,
        "numbers": sorted(numbers),
        "latest_id": f"ADR-{max_num:03d}" if max_num > 0 else "",
        "latest_date": latest_date,
    }


def run_adr(
    title: str,
    context: str,
    decision: str,
    status: str = "Accepted",
    refs: Optional[List[str]] = None,
    adr_id: Optional[str] = None,
    json_output: bool = False,
    repo_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """Records a new Architecture Decision Record (ADR-NNN) in artifacts/project-memory/ and updates README."""
    clean_title = (title or "").strip()
    clean_ctx = (context or "").strip()
    clean_dec = (decision or "").strip()
    clean_status = (status or "Accepted").strip()
    clean_refs = [str(r).strip() for r in (refs or []) if str(r).strip()]
    if not clean_title or not clean_dec:
        raise ValueError("adr requires non-empty --title and --decision.")
    _assert_no_secrets(clean_title, clean_ctx, clean_dec, clean_status, *clean_refs)

    root = (repo_root or REPO_ROOT).resolve()
    pm_dir = root / "artifacts" / "project-memory"
    if _is_junction_or_symlink(pm_dir):
        raise ValueError(f"Refused to write ADR through symlink/junction: {pm_dir}")

    summary = _summarize_adr_catalog(root)
    existing_nums = set(summary.get("numbers", []))
    if adr_id:
        eid = adr_id.strip().upper()
        m_id = re.fullmatch(r"ADR-(\d{3,})", eid)
        if not m_id:
            raise ValueError(f"Invalid --id '{adr_id}' (expected format ADR-NNN).")
        if int(m_id.group(1)) in existing_nums:
            raise ValueError(f"{eid} already exists in artifacts/project-memory/.")
    else:
        eid = f"ADR-{summary['max_number'] + 1:03d}"

    now = _utc_now()
    date_str = now.strftime("%Y-%m-%d")
    ymd = now.strftime("%Y%m%d")
    day_dir = pm_dir / date_str
    adr_file = day_dir / f"{ymd}_project-memory.md"
    if _has_ancestor_link_or_junction(adr_file, root):
        raise ValueError(f"Refused to write ADR through symlink/junction: {adr_file}")
    day_dir.mkdir(parents=True, exist_ok=True)

    block_lines = [
        f"## {eid}: {clean_title}",
        f"- **Status:** {clean_status}",
    ]
    if clean_ctx:
        block_lines.append(f"- **Context:** {clean_ctx}")
    block_lines.append(f"- **Decision:** {clean_dec}")
    if clean_refs:
        block_lines.append(f"- **References:** {' | '.join(clean_refs)}")
    entry_block = "\n".join(block_lines) + "\n"

    if adr_file.exists():
        existing = adr_file.read_text(encoding="utf-8").rstrip()
        if re.search(rf"^##\s+{re.escape(eid)}\b", existing, re.MULTILINE):
            raise ValueError(f"{eid} already exists in {adr_file.relative_to(root).as_posix()}.")
        updated = f"{existing}\n\n{entry_block}" if existing else entry_block
    else:
        updated = f"# Architecture Decision Records ({date_str})\n\n{entry_block}"
    _atomic_write_text(adr_file, updated)

    readme_path = pm_dir / "README.md"
    rel_from_pm = f"{date_str}/{ymd}_project-memory.md"
    safe_title = re.sub(r"[\r\n]+", " ", clean_title).strip().replace("[", r"\[").replace("]", r"\]")
    bullet = f"- {date_str} — [{eid}: {safe_title}](./{rel_from_pm})"
    already_listed = False
    if readme_path.is_file():
        readme_text = readme_path.read_text(encoding="utf-8", errors="replace")
        already_listed = f"[{eid}:" in readme_text
    if not already_listed:
        _insert_readme_bullet(
            readme_path,
            bullet,
            default_heading="# Project Memory & Architecture Decision Records (ADR)",
        )

    result: Dict[str, Any] = {
        "adr_id": eid,
        "title": clean_title,
        "date": date_str,
        "adr_file": adr_file.relative_to(root).as_posix(),
        "readme_file": readme_path.relative_to(root).as_posix(),
    }
    if json_output:
        _safe_print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        _safe_print(f"[ADR] Recorded {eid} in {result['adr_file']} and updated {result['readme_file']}")
    return result


def run_stats(
    conversation_id: Optional[str] = None,
    transcript: Optional[Path] = None,
    json_output: bool = False,
    repo_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """Summarizes quantitative workflow telemetry (tasks, bugs, confessions, backups, context usage)."""
    script_dir = str(Path(__file__).resolve().parent)
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    import workflow_hooks

    root = (repo_root or REPO_ROOT).resolve()
    tasks_path = root / ".agents" / "ck" / "tasks.json"
    task_counts = {"pending": 0, "in_progress": 0, "blocked": 0, "done": 0, "archived": 0}
    priority_counts = {"P0": 0, "P1": 0, "P2": 0, "P3": 0}
    if tasks_path.is_file() and not _is_junction_or_symlink(tasks_path):
        try:
            store = _load_tasks_store(tasks_path)
            for t in store.get("tasks", []):
                if not isinstance(t, dict):
                    continue
                st = str(t.get("status") or "").strip()
                if st in task_counts:
                    task_counts[st] += 1
                pr = str(t.get("priority") or "P2").strip().upper()
                if pr in priority_counts:
                    priority_counts[pr] += 1
            task_counts["archived"] = len(store.get("archived_tasks", []))
        except ValueError:
            pass

    wl_mod = _import_workflow_learning()
    bug_ledger_summary = wl_mod.summarize_bug_ledger(root)
    bug_resolved = int(bug_ledger_summary["resolved"])
    bug_unresolved = int(bug_ledger_summary["open"]) + int(bug_ledger_summary["in_progress"])
    bug_wontfix = int(bug_ledger_summary["wontfix"])
    seen_bug_ids: set[str] = set()
    bugs_json_path = wl_mod.bugs_store_path(root)
    if bugs_json_path.is_file() and not _is_junction_or_symlink(bugs_json_path):
        try:
            bstore = wl_mod.load_bugs_store(bugs_json_path)
            seen_bug_ids = {str(k).upper() for k in bstore.get("bugs", {}).keys()}
        except ValueError:
            seen_bug_ids = set()

    bug_readme = root / "artifacts" / "bug-reports" / "README.md"
    if bug_readme.is_file() and not _is_junction_or_symlink(bug_readme):
        for raw_line in bug_readme.read_text(encoding="utf-8", errors="replace").splitlines():
            bid_m = re.search(r"\b(BUG-\d+)\b", raw_line, re.IGNORECASE)
            if bid_m and bid_m.group(1).upper() in seen_bug_ids:
                continue
            bug_cls = workflow_hooks.classify_bug_report_line(raw_line)
            if bug_cls == "resolved":
                bug_resolved += 1
            elif bug_cls == "unresolved":
                bug_unresolved += 1
            elif bug_cls == "wontfix":
                bug_wontfix += 1
    stale_bugs = workflow_hooks._find_stale_recent_bug_reports(root)
    overdue_bugs = [b for b in stale_bugs if "OVERDUE" in b]

    conf_readme = root / "artifacts" / "agent-confession" / "README.md"
    confession_count = 0
    if conf_readme.is_file() and not _is_junction_or_symlink(conf_readme):
        for raw_line in conf_readme.read_text(encoding="utf-8", errors="replace").splitlines():
            if re.match(r"^\s*-\s*\d{4}-\d{2}-\d{2}\b", raw_line):
                confession_count += 1

    backup_dir = root / "backup"
    backup_count = 0
    backup_bytes = 0
    if backup_dir.is_dir() and not _is_junction_or_symlink(backup_dir):
        for child in backup_dir.iterdir():
            if child.is_dir() and not _is_junction_or_symlink(child):
                backup_count += 1
                backup_bytes += _dir_size_bytes(child)

    resolved_tr = _resolve_transcript_for_cli(
        transcript=transcript,
        conversation_id=conversation_id,
        repo_root=root,
    )
    ctx_usage = (
        workflow_hooks.read_transcript_context_usage(resolved_tr, repo_root=root)
        if resolved_tr
        else {"available": False}
    )

    learning_counts = _summarize_learning_counts(root)
    adr_counts = _summarize_adr_catalog(root)
    stats: Dict[str, Any] = {
        "timestamp": _format_rfc3339_utc(_utc_now()),
        "project": root.name,
        "tasks": task_counts,
        "tasks_by_priority": priority_counts,
        "bugs": {
            "resolved": bug_resolved,
            "unresolved": bug_unresolved,
            "wontfix": bug_wontfix,
            "stale_gt_3d": len(stale_bugs),
            "overdue_gt_7d": len(overdue_bugs),
            "open_by_severity": bug_ledger_summary["open_by_severity"],
        },
        "confessions": confession_count,
        "backups": {
            "count": backup_count,
            "size_mb": round(backup_bytes / (1024 * 1024), 2),
        },
        "adr": adr_counts,
        "learning": learning_counts,
        "pending_alert": bool(workflow_hooks._find_pending_invariant_alert(root)),
        "context_usage": ctx_usage,
    }
    if json_output:
        _safe_print(json.dumps(stats, indent=2, ensure_ascii=False))
    else:
        _safe_print(
            f"[Stats] {root.name} | Tasks: active={task_counts['in_progress']}, blocked={task_counts['blocked']}, "
            f"pending={task_counts['pending']}, done={task_counts['done']}, archived={task_counts['archived']}"
        )
        _safe_print(
            f"  Bugs: open={bug_unresolved} (stale>3d={len(stale_bugs)}, overdue>7d={len(overdue_bugs)}), "
            f"resolved={bug_resolved}, wontfix={bug_wontfix} | Confessions={confession_count} | "
            f"ADR={adr_counts['count']} (latest={adr_counts['latest_date'] or 'none'})"
        )
        _safe_print(
            f"  Backups: {backup_count} ({stats['backups']['size_mb']:.2f} MB) | "
            f"Learning: candidates={learning_counts['candidates']}, promoted={learning_counts['promoted']}, "
            f"recurring={learning_counts['recurring_promotions']}, corrections={learning_counts['corrections_tracked']}, "
            f"errors={learning_counts['errors_tracked']}, profile={learning_counts['user_profile_count']}, "
            f"recall_hits={learning_counts['recall_hits']}, useful_rate={learning_counts['useful_rate']:.0%}, "
            f"recurrence_rate={learning_counts['recurrence_rate']:.0%}, "
            f"guardrail_blocks={learning_counts['guardrail_blocks_total']} | "
            f"PendingAlert={stats['pending_alert']}"
        )
        if ctx_usage.get("available"):
            _safe_print(f"  {workflow_hooks.render_context_usage_markdown(ctx_usage)}")
    return stats


def _resolve_transcript_for_cli(
    transcript: Optional[Path] = None,
    conversation_id: Optional[str] = None,
    repo_root: Optional[Path] = None,
) -> Optional[Path]:
    if transcript is not None:
        return transcript
    conv = _validate_conversation_id(conversation_id or os.environ.get("ANTIGRAVITY_CONVERSATION_ID"))
    if not conv:
        root = (repo_root or REPO_ROOT).resolve()
        ck_path = root / ".agents" / "ck" / "context.json"
        if ck_path.is_file():
            try:
                ck = json.loads(ck_path.read_text(encoding="utf-8"))
                if isinstance(ck, dict):
                    conv = _validate_conversation_id(str(ck.get("source_conversation_id") or ""))
            except (OSError, json.JSONDecodeError, ValueError):
                conv = ""
    if not conv:
        return None
    candidates: List[Path] = []
    for env_key in ("ANTIGRAVITY_SIDECAR_APP_DATA_DIR", "ANTIGRAVITY_EXECUTABLE_DATA_DIR"):
        raw_dir = str(os.environ.get(env_key) or "").strip()
        if raw_dir:
            candidates.append(Path(raw_dir))
    gemini_dir = Path.home() / ".gemini"
    for product in ("antigravity", "antigravity-ide", "antigravity-cli"):
        candidates.append(gemini_dir / product)
    for base in candidates:
        cand = base / "brain" / conv / ".system_generated" / "logs" / "transcript.jsonl"
        if cand.is_file():
            return cand
    return None


def _safe_print(text: str) -> None:
    try:
        print(text)
    except UnicodeEncodeError:
        enc = getattr(sys.stdout, "encoding", None) or "ascii"
        print(text.encode(enc, errors="replace").decode(enc, errors="replace"))


def run_context_usage(
    transcript: Optional[Path] = None,
    conversation_id: Optional[str] = None,
    capacity: Optional[int] = None,
    model: Optional[str] = None,
    json_output: bool = False,
    repo_root: Optional[Path] = None,
) -> Dict[str, Any]:
    script_dir = str(Path(__file__).resolve().parent)
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    import workflow_hooks

    resolved = _resolve_transcript_for_cli(
        transcript=transcript,
        conversation_id=conversation_id,
        repo_root=repo_root,
    )
    usage = workflow_hooks.read_transcript_context_usage(
        resolved,
        fallback_model=(model or ""),
        explicit_capacity=capacity,
        repo_root=repo_root,
    )
    if json_output:
        _safe_print(json.dumps(usage, indent=2, ensure_ascii=False))
    elif not usage.get("available"):
        _safe_print(f'[Context Usage] Unavailable: {usage.get("reason", "unknown")}')
    else:
        _safe_print(workflow_hooks.render_context_usage_markdown(usage))
    return usage


def resolve_context_plugin_ui_language(raw_language: Optional[str]) -> str:
    low = str(raw_language or "").strip().lower()
    if not low or "{{" in low:
        return "en"
    if low in ("th", "th-th", "thai") or "thai" in low or "ไทย" in low:
        return "th"
    return "en"


def _is_under_temp_dir(path: Path) -> bool:
    try:
        resolved = _norm_case_path(str(path.resolve()))
        tmp_root = _norm_case_path(str(Path(tempfile.gettempdir()).resolve()))
        prefix = tmp_root if tmp_root.endswith(os.sep) else tmp_root + os.sep
        return resolved == tmp_root or resolved.startswith(prefix)
    except OSError:
        return False


def _is_installed_context_meter_dir(target: Path) -> bool:
    if _is_junction_or_symlink(target) or not target.is_dir():
        return False
    manifest_file = target / "plugin.json"
    if not manifest_file.is_file() or _is_junction_or_symlink(manifest_file):
        return False
    try:
        meta = json.loads(manifest_file.read_text(encoding="utf-8"))
        return isinstance(meta, dict) and meta.get("name") == "context-meter"
    except (OSError, json.JSONDecodeError):
        return False


def sync_context_plugin_language(
    language: Optional[str],
    dest: Optional[Path] = None,
    repo_root: Optional[Path] = None,
) -> Optional[str]:
    ui_lang = resolve_context_plugin_ui_language(language)
    if dest is None:
        if repo_root is not None and _is_under_temp_dir(repo_root):
            return None
        raw_target = Path.home() / ".gemini" / "config" / "plugins" / "context-meter"
    else:
        raw_target = dest
    if not _is_installed_context_meter_dir(raw_target):
        return None
    cfg_path = raw_target.resolve() / "ui_config.json"
    _atomic_write_text(cfg_path, json.dumps({"language": ui_lang}, indent=2) + "\n")
    return ui_lang


def run_install_context_plugin(
    dest: Optional[Path] = None,
    repo_root: Optional[Path] = None,
    language: Optional[str] = None,
) -> Path:
    root = (repo_root or REPO_ROOT).resolve()
    src = root / ".agents" / "templates" / "plugins" / "context-meter"
    if not (src / "plugin.json").is_file():
        raise FileNotFoundError(f"Bundled context-meter plugin template not found at {src}")
    raw_target = dest if dest is not None else (Path.home() / ".gemini" / "config" / "plugins" / "context-meter")
    if _is_junction_or_symlink(raw_target):
        raise ValueError(f"Refusing symlink/junction destination: {raw_target}")
    target = raw_target.resolve()
    forbidden = {target.parent, Path.home().resolve(), root}
    if target in forbidden:
        raise ValueError(f"Refusing unsafe plugin install destination: {target}")
    try:
        rel_in_repo = target.relative_to(root).as_posix()
    except ValueError:
        rel_in_repo = ""
    if rel_in_repo:
        rel_cmp = _norm_case_path(rel_in_repo)
        if rel_cmp in {_norm_case_path(p) for p in PROTECTED_OUTPUT_EXACT} or any(
            rel_cmp == _norm_case_path(p.rstrip("/")) or rel_cmp.startswith(_norm_case_path(p))
            for p in (".agents/", "backup/", "Ref/", "artifacts/")
        ):
            raise ValueError(f"Refusing to install plugin into protected workspace path: {rel_in_repo}")
    if target.exists():
        if not target.is_dir():
            raise ValueError(f"Refusing to overwrite non-directory destination: {target}")
        if any(target.iterdir()):
            if not _is_installed_context_meter_dir(target):
                raise ValueError(
                    f"Refusing to overwrite non-empty directory that is not an existing context-meter plugin: {target}"
                )
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            shutil.copytree(src, target, dirs_exist_ok=True)
        except PermissionError as exc:
            raise PermissionError(
                f"Cannot overwrite locked plugin directory '{target}'. "
                "Please close Antigravity completely and retry."
            ) from exc
        src_rel_files = {p.relative_to(src).as_posix() for p in src.rglob("*") if p.is_file()}
        src_rel_files.add("ui_config.json")
        for existing in sorted(target.rglob("*"), reverse=True):
            rel = existing.relative_to(target).as_posix()
            if existing.is_file() and rel not in src_rel_files:
                try:
                    existing.unlink()
                except OSError as exc:
                    print(f"[Plugin] Could not remove stale file '{rel}': {exc}", file=sys.stderr)
            elif existing.is_dir() and not any(existing.iterdir()):
                try:
                    existing.rmdir()
                except OSError as exc:
                    print(f"[Plugin] Could not remove empty dir '{rel}': {exc}", file=sys.stderr)
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src, target, dirs_exist_ok=True)

    effective_lang = language
    if not effective_lang:
        ck = _load_context_json(root, strict=False)
        if isinstance(ck, dict) and isinstance(ck.get("chat_language"), str):
            effective_lang = ck["chat_language"]
    ui_lang = resolve_context_plugin_ui_language(effective_lang)
    _atomic_write_text(target / "ui_config.json", json.dumps({"language": ui_lang}, indent=2) + "\n")
    print(f"[Plugin Installed] {target} (ui_language={ui_lang})")
    print("Restart Antigravity once, then open the 'Context Memory Usage' tab in the side pane.")
    return target


def main(argv: Optional[List[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args(argv)
    root = Path(args.repo_root) if getattr(args, "repo_root", None) else None
    if args.command == "backup":
        run_backup(topic=args.topic, files=args.files, desc=args.desc, repo_root=root)
        return 0
    if args.command == "diff":
        run_diff(
            backup_dir=Path(args.backup) if args.backup else None,
            output=Path(args.output) if args.output else None,
            repo_root=root,
            force=args.force,
        )
        return 0
    if args.command == "rollback":
        run_rollback(
            backup_dir=Path(args.backup) if args.backup else None,
            apply=args.apply,
            repo_root=root,
        )
        return 0
    if args.command == "prune":
        run_prune(keep_days=args.keep_days, apply=args.apply, repo_root=root)
        return 0
    if args.command == "inspect":
        result = run_inspect(
            mode=args.mode,
            tools=args.tool,
            timeout=args.timeout,
            fail_fast=args.fail_fast,
            domain_check=args.domain_check,
            audit_diff=args.audit_diff,
            audit_diff_base=args.audit_diff_base,
            test_filter=args.test_filter,
            json_output=args.json_output,
            report=Path(args.report) if args.report else None,
            repo_root=root,
        )
        return int(result["exit_code"])
    if args.command == "log-turn":
        run_log_turn(
            title=args.title,
            summary=args.summary,
            objective=args.objective,
            status=args.status,
            touched=args.touched,
            decisions=args.decisions,
            next_steps=args.next_steps,
            test_status=args.test_status,
            role=args.role,
            conversation_id=args.conversation_id,
            criteria=args.criteria,
            repo_root=root,
        )
        return 0
    if args.command == "setup":
        save_diff_flag = _parse_bool_toggle(args.save_diff) if args.save_diff is not None else None
        auto_overrides: Dict[str, Optional[bool]] = {
            "auto_swarm": _parse_bool_toggle(args.auto_swarm) if args.auto_swarm is not None else None,
            "auto_boost": _parse_bool_toggle(args.auto_boost) if args.auto_boost is not None else None,
            "auto_learn": _parse_bool_toggle(args.auto_learn) if args.auto_learn is not None else None,
            "auto_fix": _parse_bool_toggle(args.auto_fix) if args.auto_fix is not None else None,
            "auto_sibling_recheck": (
                _parse_bool_toggle(args.auto_sibling_recheck) if args.auto_sibling_recheck is not None else None
            ),
        }
        run_setup(
            language=args.lang,
            profile=args.profile,
            save_diff=save_diff_flag,
            src_dir=args.src_dir,
            protect_dirs=args.protect_dirs,
            auto_preset=args.auto_preset,
            auto_features=auto_overrides if any(v is not None for v in auto_overrides.values()) else None,
            swarm_pool=args.swarm_pool,
            swarm_trigger=args.swarm_trigger,
            swarm_min_files=args.swarm_min_files,
            swarm_min_streams=args.swarm_min_streams,
            swarm_min_quota=args.swarm_min_quota,
            amber_policy=args.amber_policy,
            dry_run=args.dry_run,
            repo_root=root,
            create_backup=not args.no_backup,
        )
        return 0
    if args.command == "scan-project":
        run_scan_project(
            apply=args.apply,
            json_output=args.json_output,
            create_backup=not args.no_backup,
            profile_override=args.profile,
            exclude_dirs=args.exclude_dirs,
            repo_root=root,
        )
        return 0
    if args.command == "preflight":
        run_preflight(
            profile=args.profile,
            python_exe=args.python_exe,
            json_output=args.json_output,
            repo_root=root,
        )
        return 0
    if args.command == "set-language":
        run_set_language(language=args.lang, repo_root=root, create_backup=not args.no_backup)
        return 0
    if args.command == "check-placeholders":
        return run_check_placeholders(
            repo_root=root,
            fail_on_found=args.fail_on_found,
            guide=args.guide,
            json_output=args.json_output,
            include_optional=not args.active_only,
            profile=args.profile,
        )
    if args.command == "set-placeholders":
        parsed_pairs: List[Tuple[str, str]] = []
        for raw_item in args.set_items:
            if "=" not in raw_item:
                raise ValueError(f"Expected KEY=VALUE for --set, got: {raw_item!r}")
            k, v = raw_item.split("=", 1)
            parsed_pairs.append((k, v))
        run_set_placeholders(
            pairs=parsed_pairs,
            dismiss_upgrade_notice=args.dismiss_upgrade_notice,
            repo_root=root,
            create_backup=not args.no_backup,
            json_output=args.json_output,
        )
        return 0
    if args.command == "handoff":
        run_handoff(
            objective=args.objective,
            summary=args.summary,
            completed=args.completed,
            settled=args.settled,
            next_steps=args.next_steps,
            blockers=args.blockers,
            touched=args.touched,
            conversation_id=args.conversation_id,
            criteria=args.criteria,
            repo_root=root,
        )
        return 0
    if args.command == "task":
        run_task(
            action=args.action,
            task_id=args.task_id,
            title=args.title,
            status=args.status,
            progress=args.progress,
            blocker=args.blocker,
            next_step=args.next_step,
            priority=args.priority,
            depends_on=args.depends_on,
            owner=args.owner,
            blueprint=args.blueprint,
            sort_by=args.sort_by,
            json_output=args.json_output,
            repo_root=root,
        )
        return 0
    if args.command == "version":
        run_version(json_output=args.json_output, repo_root=root)
        return 0
    if args.command == "context-usage":
        run_context_usage(
            transcript=Path(args.transcript) if args.transcript else None,
            conversation_id=args.conversation_id,
            capacity=args.capacity,
            model=args.model,
            json_output=args.json_output,
            repo_root=root,
        )
        return 0
    if args.command == "stats":
        run_stats(
            conversation_id=args.conversation_id,
            transcript=Path(args.transcript) if args.transcript else None,
            json_output=args.json_output,
            repo_root=root,
        )
        return 0
    if args.command == "learn":
        merged_files = list(args.files or []) + list(args.recall_files or [])
        run_learn(
            action=args.action,
            error_type=args.error_type,
            context=args.context,
            resolution=args.resolution,
            root_cause=args.root_cause,
            tags=args.tags,
            files=merged_files or None,
            failed_approach=args.failed_approach,
            verify_cmd=args.verify_cmd,
            severity=args.severity,
            category=args.category,
            mistake=args.mistake,
            preferred=args.preferred,
            query=args.query,
            limit=args.limit,
            include_retired=args.include_retired,
            record_telemetry=args.record_telemetry,
            entry_id=args.entry_id,
            target=args.target,
            outcome=args.outcome,
            profile_op=args.profile_op,
            profile_key=args.profile_key,
            profile_rule=args.profile_rule,
            note=args.note,
            min_count=args.min_count,
            candidates_only=args.candidates_only,
            save_solution=args.save_solution,
            stale_days=args.stale_days,
            apply=args.apply,
            force=args.force,
            json_output=args.json_output,
            repo_root=root,
        )
        return 0
    if args.command == "bug":
        run_bug(
            action=args.action,
            bug_id=args.bug_id,
            title=args.title,
            severity=args.severity,
            status=args.status,
            symptom=args.symptom,
            root_cause=args.root_cause,
            resolution=args.resolution,
            verify_cmd=args.verify_cmd,
            files=args.files,
            tags=args.tags,
            failed_approach=args.failed_approach,
            record_learning=args.record_learning,
            json_output=args.json_output,
            repo_root=root,
        )
        return 0
    if args.command == "check-command":
        res = run_check_command(
            command=args.command_text,
            fail_on=args.fail_on,
            json_output=args.json_output,
        )
        return int(res["exit_code"])
    if args.command == "check-swarm":
        try:
            run_check_swarm(
                files=args.files,
                streams=args.streams,
                quota=args.quota,
                json_output=args.json_output,
                repo_root=root,
            )
        except ValueError as exc:
            if args.json_output:
                print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            else:
                print(f"[CheckSwarm Error] {exc}", file=sys.stderr)
            return 2
        return 0
    if args.command == "audit-diff":
        rep = run_audit_diff(
            base=args.base,
            diff_file=Path(args.diff_file) if args.diff_file else None,
            json_output=args.json_output,
            repo_root=root,
        )
        return int(rep["exit_code"])
    if args.command == "suggest-tools":
        run_suggest_tools(
            task=args.task,
            profile=args.profile,
            check_env=args.check_env,
            python_exe=args.python_exe,
            json_output=args.json_output,
            repo_root=root,
        )
        return 0
    if args.command == "adr":
        run_adr(
            title=args.title,
            context=args.context,
            decision=args.decision,
            status=args.status,
            refs=args.refs,
            adr_id=args.adr_id,
            json_output=args.json_output,
            repo_root=root,
        )
        return 0
    if args.command == "install-context-plugin":
        run_install_context_plugin(
            dest=Path(args.dest) if args.dest else None,
            repo_root=root,
            language=args.language,
        )
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
