#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Portable Agent Workflow — Unified Operations CLI
Pure Python 3.10+ Standard Library only.
Commands:
  setup               Initial setup wizard: language, workflow profile (coding|visual-video|docs-data|all-in-one), optional .diff, Auto systems & gated Tier 2 swarm config
  scan-project        Analyze an existing project (profile, name, objective, tech stack, directories, commands) & optionally populate placeholders (--apply)
  set-language        Configure {{CHAT_AND_ARTIFACTS_LANGUAGE}} for first-time setup (with backup)
  backup              Pre-Action microsecond backup with SHA-256 manifest.json (auto-prunes >30d backups)
  diff                Unified diff (-U1) against backup manifest (honors save_diff; pass --force to override)
  rollback            Preview or restore files & remove absent entries from a backup manifest (SHA-256 verified)
  prune               Preview or delete backup/ entries older than 30 days (never touches artifacts/)
  inspect             Run unified workflow health gates (+ optional --tool scripts under artifacts/tools/)
  log-turn            Append daily conversation log, update README, rotate Rolling 15 Checkpoints
  handoff             Generate new-window handoff packet (.agents/ck/HANDOFF.md + artifacts/handoffs/)
  check-placeholders  Scan workflow templates for remaining {{PLACEHOLDER}} tokens
  set-placeholders    Safely fill one or more {{PLACEHOLDER}} tokens across workflow files
  task                Add, update, list, or complete cross-session tasks (.agents/ck/tasks.json)
  context-usage       Report 4-level context memory usage from transcript.jsonl
  install-context-plugin  Install bundled sidecar context-meter UI plugin
  version             Display current workflow name and version metadata
"""

import argparse
import ast
from collections import deque
import difflib
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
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
PERSISTENT_CONTEXT_KEYS: Tuple[str, ...] = (
    "chat_language",
    "workflow_profile",
    "save_diff",
    "auto_features",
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
}
WORKFLOW_OWNED_TOP_FILES = {
    "AGENTS.md",
    "QUICK_GUIDE_EN.md",
    "QUICK_GUIDE_TH.md",
    "MANUAL_EN.md",
    "MANUAL_TH.md",
    "install.py",
    ".gitignore",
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
PROTECTED_OUTPUT_EXACT = {"AGENTS.md", ".agents/hooks.json"}
PROTECTED_OUTPUT_PREFIXES: Tuple[str, ...] = (
    ".agents/rules/",
    ".agents/agents/",
    ".agents/skills/",
    ".agents/scripts/",
    ".agents/workflows/",
    ".agents/templates/",
)
SRC_DIR_PLACEHOLDER = "{{SRC_DIR}}"


def _load_context_json(root: Path) -> Dict[str, Any]:
    ck_path = root / ".agents" / "ck" / "context.json"
    if not ck_path.is_file():
        return {}
    try:
        loaded = json.loads(ck_path.read_text(encoding="utf-8"))
        return loaded if isinstance(loaded, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _is_save_diff_enabled(root: Path) -> bool:
    val = _load_context_json(root).get("save_diff")
    if isinstance(val, bool):
        return val
    return True


def _is_auto_feature_enabled(root: Path, key: str, default: bool = True) -> bool:
    af = _load_context_json(root).get("auto_features")
    if isinstance(af, dict) and isinstance(af.get(key), bool):
        return bool(af[key])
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
    if not _is_auto_feature_enabled(root, "auto_swarm", default=True):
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
    meaningful = [
        p.replace("\\", "/")
        for p in modified_files
        if not any(p.replace("\\", "/").startswith(prefix) for prefix in SIBLING_RECHECK_IGNORED_PREFIXES)
    ]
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
    if conv_id and not CONVERSATION_ID_RE.match(conv_id):
        raise ValueError(
            f"Invalid conversation_id '{conv_id}': expected 1-128 characters matching [A-Za-z0-9._-]."
        )
    return conv_id


def _norm_case_path(path_str: str) -> str:
    if os.name == "nt" or sys.platform == "darwin":
        return path_str.casefold()
    return path_str


def _resolve_safe_output_path(raw_path: Path, repo_root: Path) -> Path:
    root = repo_root.resolve()
    candidate = raw_path if raw_path.is_absolute() else root / raw_path
    if candidate.is_symlink():
        raise ValueError(f"Refusing symlink output path: {raw_path}")
    resolved = candidate.resolve()
    try:
        rel = resolved.relative_to(root).as_posix()
    except ValueError as exc:
        raise ValueError(f"Refusing output path outside repo root: {raw_path}") from exc
    rel_cmp = _norm_case_path(rel)
    if rel_cmp in {_norm_case_path(p) for p in PROTECTED_OUTPUT_EXACT} or any(
        rel_cmp.startswith(_norm_case_path(p)) for p in PROTECTED_OUTPUT_PREFIXES
    ):
        raise ValueError(f"Refusing to overwrite protected path: {rel}")
    return resolved


def _resolve_contained_backup_file(bdir: Path, backup_name: str, rel_path: str) -> Path:
    if not backup_name or Path(backup_name).is_absolute():
        raise ValueError(f"Invalid backup_file for {rel_path}: {backup_name}")
    bdir_resolved = bdir.resolve()
    raw_src = bdir / Path(backup_name)
    if raw_src.is_symlink():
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
        if raw_cand.is_symlink():
            raise ValueError(f"Refusing to back up symlink path: {raw_path}")
        rel_path = _normalize_rel_path(raw_path, root)
        src_path = root / rel_path
        if src_path.is_dir():
            raise ValueError(f"Refusing to back up directory path (pass explicit files): {rel_path}")
        if src_path.is_file():
            backup_rel = f"files/{rel_path}"
            dest_path = backup_dir / "files" / Path(rel_path)
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_path, dest_path)
            data = src_path.read_bytes()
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


def should_suggest_sibling_recheck(
    changed_paths: Sequence[str],
    threshold: int = SIBLING_RECHECK_FILE_THRESHOLD,
) -> Tuple[bool, List[str]]:
    meaningful = [
        p
        for p in changed_paths
        if not any(p.startswith(prefix) for prefix in SIBLING_RECHECK_IGNORED_PREFIXES)
    ]
    return len(meaningful) >= threshold, meaningful


def run_diff(
    backup_dir: Optional[Path] = None,
    output: Optional[Path] = None,
    repo_root: Optional[Path] = None,
    force: bool = False,
    allow_external_backup: bool = False,
) -> str:
    """Generates unified diff (-U1) against a Pre-Action Backup manifest (honoring save_diff preference)."""
    root = (repo_root or REPO_ROOT).resolve()
    skip_write = output is not None and not force and not _is_save_diff_enabled(root)
    if skip_write:
        print("[Diff] Skipped saving .diff file (save_diff=false in .agents/ck/context.json; pass --force to override).")
    backup_base = (root / "backup").resolve()
    try:
        bdir = (
            (backup_dir if backup_dir.is_absolute() else root / backup_dir).resolve()
            if backup_dir
            else _find_latest_backup(root)
        )
    except FileNotFoundError:
        if skip_write:
            return ""
        raise
    if not allow_external_backup:
        try:
            bdir.relative_to(backup_base)
        except ValueError as exc:
            raise ValueError(f"Refusing backup directory outside {backup_base}: {bdir}") from exc
    manifest = json.loads((bdir / "manifest.json").read_text(encoding="utf-8"))

    diff_lines: List[str] = []
    changed_paths: List[str] = []
    for raw_rel, entry in manifest.get("files", {}).items():
        rel_path = str(raw_rel).replace("\\", "/")
        rel_obj = Path(rel_path)
        if not rel_path or rel_obj.is_absolute() or ".." in rel_obj.parts:
            raise ValueError(f"Refusing manifest path outside repo root: {rel_path}")
        raw_cur = root / rel_obj
        if raw_cur.is_symlink():
            raise ValueError(f"Refusing symlink target during diff: {rel_path}")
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
            if backup_name:
                bf = _resolve_contained_backup_file(bdir, backup_name, rel_path)
                if bf.is_file():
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
    suggest_recheck = suggest_recheck and _is_auto_feature_enabled(root, "auto_sibling_recheck", default=True)
    if skip_write:
        if suggest_recheck:
            print(
                f"[SiblingRecheck] {len(meaningful_changed)} non-artifact files changed "
                f"(>= {SIBLING_RECHECK_FILE_THRESHOLD}): consider asking the user via ask_question "
                "for an optional Similar Root-Cause / Sibling Re-check before closure.",
                file=sys.stderr,
            )
        return ""

    diff_text = ("\n".join(diff_lines) + "\n") if diff_lines else ""
    if output is not None:
        out_path = _resolve_safe_output_path(output, root)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(diff_text, encoding="utf-8")
        display_out = out_path.relative_to(root).as_posix()
        print(f"[Diff] Wrote {len(diff_lines)} lines to {display_out}")
    elif diff_text:
        print(diff_text, end="")
    else:
        print(f"[Diff] No differences vs {bdir.name}")

    if suggest_recheck:
        print(
            f"[SiblingRecheck] {len(meaningful_changed)} non-artifact files changed "
            f"(>= {SIBLING_RECHECK_FILE_THRESHOLD}): consider asking the user via ask_question "
            "for an optional Similar Root-Cause / Sibling Re-check before closure.",
            file=sys.stderr,
        )
    return diff_text


def _render_context_markdown(history_items: List[Dict[str, Any]], updated_at: str) -> str:
    lines = [
        "# Durable Context Checkpoints (Rolling 15 Snapshots)",
        "",
        f"- **Last Updated:** {updated_at}",
        f"- **Architecture:** Rolling FIFO Ring Buffer (max {MAX_CHECKPOINTS} checkpoints)",
        "- **Active Pointer:** `.agents/ck/context.json` (always reflects $t_0$)",
        "- **History:** `.agents/ck/history/` (O(1) context rollback)",
        "",
        "---",
        "",
        "## Recent Trajectory (Latest 15 Turns)",
        "",
        "| Checkpoint | Time (UTC) | Active Objective | Files | Status |",
        "|---|---|---|---|---|",
    ]
    for idx, item in enumerate(history_items):
        label = "**$t_0$ (Current)**" if idx == 0 else f"**$t_{{-{idx}}}$**"
        ts_raw = str(item.get("saved_at", ""))
        time_part = ts_raw.split("T", 1)[1] if "T" in ts_raw else ts_raw
        obj = str(item.get("active_objective", "-")).replace("|", "\\|")
        touched = item.get("touched_files") or []
        if touched:
            extra = f" (+{len(touched) - 1} more)" if len(touched) > 1 else ""
            files_col = f"`{touched[0]}`{extra}"
        else:
            files_col = "-"
        status = str(item.get("status", "-")).replace("|", "\\|")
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
    history_dir.mkdir(parents=True, exist_ok=True)

    now = _utc_now()
    saved_at = _format_rfc3339_utc(now)
    stamp = _format_basic_utc(now)

    existing_ck = _load_context_json(root)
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

    history_file.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    all_history = sorted(history_dir.glob("context_*.json"))
    while len(all_history) > MAX_CHECKPOINTS:
        drop_idx = 1 if all_history[0] == history_file else 0
        all_history.pop(drop_idx).unlink(missing_ok=True)

    shutil.copy2(history_file, ck_dir / "context.json")

    recent_items: List[Dict[str, Any]] = []
    for path in reversed(all_history):
        try:
            recent_items.append(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError):
            continue

    (ck_dir / "CONTEXT.md").write_text(
        _render_context_markdown(recent_items, saved_at), encoding="utf-8"
    )
    return history_file


def _insert_readme_bullet(readme_path: Path, bullet: str, default_heading: str = "# Conversations Vault") -> None:
    readme_path.parent.mkdir(parents=True, exist_ok=True)
    if not readme_path.exists():
        readme_path.write_text(f"{default_heading}\n\n{bullet}\n", encoding="utf-8")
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
    readme_path.write_text("\n".join(new_lines).rstrip() + "\n", encoding="utf-8")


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
    repo_root: Optional[Path] = None,
) -> Dict[str, str]:
    """Appends a turn record, updates Conversations/README.md, and saves a checkpoint."""
    root = (repo_root or REPO_ROOT).resolve()
    conv_id = _validate_conversation_id(conversation_id)
    now = _utc_now()
    date_str = now.strftime("%Y-%m-%d")
    ymd = now.strftime("%Y%m%d")

    conv_dir = root / "artifacts" / "Conversations" / date_str
    conv_dir.mkdir(parents=True, exist_ok=True)
    conv_file = conv_dir / f"{ymd}_conversations.md"

    touched_list = touched or []
    decisions_list = decisions or []
    next_list = next_steps or []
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
    conv_file.write_text(updated, encoding="utf-8")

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
    print(
        f"[LogTurn] Updated {conv_file.relative_to(root).as_posix()} "
        f"and {readme_path.relative_to(root).as_posix()}"
    )
    return {
        "conversation_file": str(conv_file),
        "readme_file": str(readme_path),
        "checkpoint_file": str(history_file),
    }


def run_handoff(
    objective: str,
    summary: Optional[str] = None,
    completed: Optional[List[str]] = None,
    settled: Optional[List[str]] = None,
    next_steps: Optional[List[str]] = None,
    blockers: Optional[List[str]] = None,
    touched: Optional[List[str]] = None,
    conversation_id: Optional[str] = None,
    repo_root: Optional[Path] = None,
) -> Dict[str, str]:
    """Generates a new-window handoff packet (.agents/ck/HANDOFF.md + artifacts/handoffs/) and marks HANDOFF_READY."""
    root = (repo_root or REPO_ROOT).resolve()
    now = _utc_now()
    ts_iso = _format_rfc3339_utc(now)
    ts_basic = _format_basic_utc(now)
    date_str = now.strftime("%Y-%m-%d")

    handoff_dir = root / "artifacts" / "handoffs" / date_str
    handoff_dir.mkdir(parents=True, exist_ok=True)
    handoff_file = handoff_dir / f"{ts_basic}_handoff.md"
    seq = 1
    while handoff_file.exists():
        handoff_file = handoff_dir / f"{ts_basic}_{seq:02d}_handoff.md"
        seq += 1

    completed_list = completed or []
    settled_list = settled or []
    next_list = next_steps or ["Continue from the active objective after verifying disk state"]
    blockers_list = blockers or []
    touched_list = touched or []

    conv_id = _validate_conversation_id(conversation_id)
    lines: List[str] = [
        "# Session Handoff Packet",
        "",
        f"- **Generated (UTC):** `{ts_iso}`",
        f"- **Project:** `{root.name}`",
        f"- **Active Objective:** {objective}",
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
    if summary:
        lines.extend(["## Context Summary", summary, ""])
    lines.append("## Completed & Verified")
    lines.extend([f"- {item}" for item in completed_list] or ["- None recorded"])
    lines.extend(["", "## Key Touched Files"])
    lines.extend([f"- `{item}`" for item in touched_list] or ["- None recorded"])
    lines.extend(["", "## Session-Settled Decisions (`session-settled:`)"])
    lines.extend([f"- {item}" for item in settled_list] or ["- None recorded"])
    lines.extend(["", "## Pending Next Steps"])
    lines.extend([f"- {item}" for item in next_list])
    lines.extend(["", "## Open Risks, Blockers & Untested Scope"])
    lines.extend([f"- {item}" for item in blockers_list] or ["- None recorded"])
    starter_lines = [
        "Resume from handoff: read `.agents/ck/HANDOFF.md`, `.agents/ck/context.json`, and the top 3 lines of `artifacts/Conversations/README.md`.",
        f"Active objective: {objective}",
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
    handoff_file.write_text(content, encoding="utf-8")

    active_pointer = root / ".agents" / "ck" / "HANDOFF.md"
    active_pointer.parent.mkdir(parents=True, exist_ok=True)
    active_pointer.write_text(content, encoding="utf-8")

    handoffs_readme = root / "artifacts" / "handoffs" / "README.md"
    rel_from_cat = handoff_file.relative_to(root / "artifacts" / "handoffs").as_posix()
    safe_obj_label = re.sub(r"[\r\n]+", " ", str(objective)).strip().replace("[", r"\[").replace("]", r"\]")
    bullet = f"- {date_str} (`{ts_iso}`) — [{safe_obj_label}](./{rel_from_cat})"
    _insert_readme_bullet(handoffs_readme, bullet, default_heading="# Session Handoffs Vault")

    root_art_readme = root / "artifacts" / "README.md"
    if root_art_readme.is_file():
        art_text = root_art_readme.read_text(encoding="utf-8")
        if "handoffs" not in art_text:
            art_text = art_text.rstrip() + "\n- [handoffs](./handoffs/README.md) — New-window session handoff packets (`/handoff`)\n"
            root_art_readme.write_text(art_text, encoding="utf-8")

    history_file = save_checkpoint(
        objective=objective,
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


def _replace_configured_language(text: str, old_lang: Optional[str], new_lang: str) -> str:
    protected: List[str] = []

    def _stash(m: re.Match[str]) -> str:
        protected.append(m.group(0))
        return f"\x00META_LANG_DOC_{len(protected) - 1}\x00"

    masked = _META_LANG_DOC_RE.sub(_stash, text)
    updated = masked.replace(CHAT_LANG_PLACEHOLDER, new_lang)
    for idx, original in enumerate(protected):
        updated = updated.replace(f"\x00META_LANG_DOC_{idx}\x00", original)
    if old_lang and old_lang != new_lang:
        pattern = re.compile(
            r"(everyday \*\*`|accessible `|in `|Lang:\s*)"
            + re.escape(old_lang)
            + r"(`(?:\*\*)?|\b)"
        )
        updated = pattern.sub(lambda m: f"{m.group(1)}{new_lang}{m.group(2)}", updated)
    return updated


def run_set_language(
    language: str,
    repo_root: Optional[Path] = None,
    create_backup: bool = True,
) -> Dict[str, Any]:
    """Configures or permanently updates chat/artifacts language across AGENTS.md and workflow files (with Pre-Action Backup)."""
    lang = language.strip()
    if not lang or "{{" in lang or "}}" in lang:
        raise ValueError("Language must be a non-empty string without placeholder braces.")

    root = (repo_root or REPO_ROOT).resolve()
    existing_ck = _load_context_json(root)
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
        replaced = _replace_configured_language(raw, old_lang, lang)
        if replaced != raw:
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

    for path, new_text in candidates:
        path.write_text(new_text, encoding="utf-8")

    ck_path = root / ".agents" / "ck" / "context.json"
    ck: Dict[str, Any] = {}
    if ck_path.is_file():
        try:
            loaded_ck = json.loads(ck_path.read_text(encoding="utf-8"))
            if isinstance(loaded_ck, dict):
                ck = loaded_ck
        except (OSError, json.JSONDecodeError):
            ck = {}
    ck["chat_language"] = lang
    ck_path.parent.mkdir(parents=True, exist_ok=True)
    ck_path.write_text(json.dumps(ck, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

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
    auto_preset: Optional[str] = None,
    auto_features: Optional[Dict[str, Optional[bool]]] = None,
    swarm_pool: Optional[str] = None,
    swarm_trigger: Optional[str] = None,
    swarm_min_files: Optional[int] = None,
    swarm_min_streams: Optional[int] = None,
    swarm_min_quota: Optional[int] = None,
    repo_root: Optional[Path] = None,
    create_backup: bool = True,
) -> Dict[str, Any]:
    """Runs first-time or reconfiguration setup: language, workflow profile, optional .diff, auto-feature toggles, gated Tier 2 swarm pool/criteria, and protected source dir."""
    root = (repo_root or REPO_ROOT).resolve()
    existing_ck = _load_context_json(root)
    old_lang = (
        existing_ck["chat_language"].strip()
        if isinstance(existing_ck.get("chat_language"), str) and existing_ck["chat_language"].strip()
        else None
    )

    lang: Optional[str] = None
    if language is not None:
        lang = language.strip()
        if not lang or "{{" in lang or "}}" in lang:
            raise ValueError("Language must be a non-empty string without placeholder braces.")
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
    elif not existing_prefixes and (profile_id in ("coding", "all-in-one")):
        existing_prefixes.append("src/")

    profile_files_map: Dict[str, str] = (
        {str(k).replace("\\", "/"): str(v) for k, v in profile_data["files"].items()}
        if profile_data is not None
        else {}
    )
    for rel_key in profile_files_map:
        raw_dest = root / rel_key
        if raw_dest.is_symlink():
            raise ValueError(f"Refusing to overwrite symlink during setup: {rel_key}")
        dest = raw_dest.resolve()
        try:
            dest.relative_to(root)
        except ValueError as exc:
            raise ValueError(f"Refusing profile path outside repo root: {rel_key}") from exc

    lang_updates: List[Tuple[Path, str]] = []
    for p in _placeholder_target_files(root):
        if p.name == "workflow_hooks.py":
            continue
        raw = p.read_text(encoding="utf-8", errors="replace")
        updated_text = _replace_configured_language(raw, old_lang, lang) if lang else raw
        if configured_src_prefix and SRC_DIR_PLACEHOLDER in updated_text:
            updated_text = updated_text.replace(SRC_DIR_PLACEHOLDER, configured_src_prefix)
        if updated_text != raw:
            lang_updates.append((p, updated_text))

    touched_rel_set = set(profile_files_map.keys())
    touched_rel_set.update(p.relative_to(root).as_posix() for p, _ in lang_updates)
    ck_path = root / ".agents" / "ck" / "context.json"
    if ck_path.is_file():
        touched_rel_set.add(ck_path.relative_to(root).as_posix())
    touched_rel = sorted(touched_rel_set)

    backup_dir: Optional[Path] = None
    if touched_rel and create_backup:
        backup_dir = run_backup(
            topic="initial_setup",
            files=touched_rel,
            desc=f"Initial setup (lang={lang or 'keep'}, profile={profile_id or 'keep'}, save_diff={effective_save_diff})",
            repo_root=root,
        )

    for rel_key, content in profile_files_map.items():
        dest = root / rel_key
        dest.parent.mkdir(parents=True, exist_ok=True)
        rendered = _replace_configured_language(content, old_lang, lang) if lang else content
        if configured_src_prefix and SRC_DIR_PLACEHOLDER in rendered:
            rendered = rendered.replace(SRC_DIR_PLACEHOLDER, configured_src_prefix)
        dest.write_text(rendered, encoding="utf-8")

    for path, new_text in lang_updates:
        rel_key = path.relative_to(root).as_posix()
        if rel_key in profile_files_map:
            continue
        path.write_text(new_text, encoding="utf-8")

    ck = dict(existing_ck)
    if lang:
        ck["chat_language"] = lang
    if profile_id:
        ck["workflow_profile"] = profile_id
    elif "workflow_profile" not in ck:
        ck["workflow_profile"] = "coding"
    if existing_prefixes:
        ck["protected_prefixes"] = existing_prefixes
    effective_auto_features = _resolve_auto_features(
        existing_ck,
        auto_preset=auto_preset,
        auto_overrides=auto_features,
    )
    swarm_enabled = bool(effective_auto_features.get("auto_swarm"))
    effective_swarm_pool: Optional[str] = None
    effective_swarm_criteria: Optional[Dict[str, Any]] = None
    if swarm_enabled:
        effective_swarm_pool = _resolve_swarm_pool(existing_ck, swarm_pool=swarm_pool)
        effective_swarm_criteria = _resolve_swarm_criteria(
            existing_ck,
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
    ck["auto_features"] = effective_auto_features
    ck["setup_completed"] = True
    ck_path.parent.mkdir(parents=True, exist_ok=True)
    ck_path.write_text(json.dumps(ck, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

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
    cleaned = cleaned.replace("{{", "(").replace("}}", ")")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if len(cleaned) > max_len:
        return cleaned[: max(1, max_len - 3)].rstrip() + "..."
    return cleaned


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
    deps.append(raw.lower())
    return name, desc, deps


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
    if not readme_path.is_file() or readme_path.is_symlink() or _is_starter_kit_doc(readme_path):
        return ""
    text = readme_path.read_text(encoding="utf-8", errors="replace")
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
        return _sanitize_scanned_value(line, max_len=160)
    return ""


def scan_project(repo_root: Optional[Path] = None) -> Dict[str, Any]:
    """Read-only analysis of an existing project to recommend profile, tech stack, key directories, and commands."""
    root = (repo_root or REPO_ROOT).resolve()
    top_dirs: List[str] = []
    top_files: List[str] = []
    for entry in sorted(root.iterdir(), key=lambda p: p.name.lower()):
        if entry.is_symlink():
            continue
        if entry.is_dir():
            if entry.name not in IGNORED_SCAN_DIRS and not entry.name.startswith("."):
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
            if item.is_symlink():
                continue
            if item.is_dir():
                if item.name in IGNORED_SCAN_DIRS or item.name.startswith("."):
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
    if pkg_json.is_file() and not pkg_json.is_symlink():
        coding_score += 3
        try:
            pkg = json.loads(pkg_json.read_text(encoding="utf-8", errors="replace"))
        except (OSError, json.JSONDecodeError):
            pkg = {}
        if isinstance(pkg, dict):
            if isinstance(pkg.get("name"), str) and pkg["name"].strip():
                project_name = _sanitize_scanned_value(pkg["name"], max_len=80)
            if isinstance(pkg.get("description"), str) and pkg["description"].strip():
                project_objective = _sanitize_scanned_value(pkg["description"], max_len=160)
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
    py_deps_blob = ""
    if pyproject.is_file() and not pyproject.is_symlink():
        coding_score += 3
        _add_tech("Python")
        p_name, p_desc, p_deps = _parse_pyproject_basic(pyproject)
        if not project_name and p_name:
            project_name = _sanitize_scanned_value(p_name, max_len=80)
        if not project_objective and p_desc:
            project_objective = _sanitize_scanned_value(p_desc, max_len=160)
        py_deps_blob += " " + " ".join(p_deps)
        if (root / "uv.lock").is_file():
            commands.setdefault("install", "uv sync")
        elif (root / "poetry.lock").is_file():
            commands.setdefault("install", "poetry install")
        else:
            commands.setdefault("install", "pip install -e .")
    if req_txt.is_file() and not req_txt.is_symlink():
        coding_score += 2
        _add_tech("Python")
        py_deps_blob += " " + req_txt.read_text(encoding="utf-8", errors="replace").lower()
        commands.setdefault("install", "pip install -r requirements.txt")

    if py_deps_blob:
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
            ("ffmpeg", "FFmpeg", "media"),
        ):
            if kw in py_deps_blob:
                _add_tech(label)
                if domain == "data":
                    data_score += 2
                elif domain == "media":
                    media_score += 2
        if "pytest" in py_deps_blob:
            commands.setdefault("test", "pytest")
        if "ruff" in py_deps_blob:
            commands.setdefault("lint", "ruff check .")

    cargo_toml = root / "Cargo.toml"
    if cargo_toml.is_file() and not cargo_toml.is_symlink():
        coding_score += 3
        _add_tech("Rust")
        raw_cargo = cargo_toml.read_text(encoding="utf-8", errors="replace")
        m_cname = re.search(r'(?m)^\s*name\s*=\s*"([^"]+)"', raw_cargo)
        if not project_name and m_cname:
            project_name = _sanitize_scanned_value(m_cname.group(1), max_len=80)
        commands.setdefault("build", "cargo build")
        commands.setdefault("test", "cargo test")
        commands.setdefault("lint", "cargo clippy")

    go_mod = root / "go.mod"
    if go_mod.is_file() and not go_mod.is_symlink():
        coding_score += 3
        _add_tech("Go")
        raw_go = go_mod.read_text(encoding="utf-8", errors="replace")
        m_mod = re.search(r"(?m)^module\s+(\S+)", raw_go)
        if not project_name and m_mod:
            project_name = _sanitize_scanned_value(m_mod.group(1).rstrip("/").split("/")[-1], max_len=80)
        commands.setdefault("build", "go build ./...")
        commands.setdefault("test", "go test ./...")

    if (root / "wrangler.toml").is_file() or (root / "wrangler.jsonc").is_file() or (root / "wrangler.json").is_file():
        _add_tech("Cloudflare Workers")
        coding_score += 1
    if (root / "Dockerfile").is_file():
        _add_tech("Docker")

    code_exts = sum(ext_counts.get(e, 0) for e in (".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".rs", ".java", ".cs", ".cpp", ".c"))
    data_exts = sum(ext_counts.get(e, 0) for e in (".ipynb", ".csv", ".xlsx", ".xls", ".parquet", ".tsv"))
    media_exts = sum(ext_counts.get(e, 0) for e in (".mp4", ".mov", ".wav", ".mp3", ".mkv", ".srt", ".psd"))
    if code_exts >= 2:
        coding_score += 2
        if ext_counts.get(".py", 0) > 0:
            _add_tech("Python")
            commands.setdefault("test", "python -m unittest discover")
    if data_exts >= 1 or any(d.lower() in ("data", "datasets", "notebooks", "reports") for d in top_dirs):
        data_score += 3
        if ext_counts.get(".ipynb", 0) > 0:
            _add_tech("Jupyter")
    if media_exts >= 1 or any(d.lower() in ("assets", "scenes", "video", "videos", "renders", "storyboards") for d in top_dirs):
        media_score += 3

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

    if not project_name:
        project_name = _sanitize_scanned_value(root.name, max_len=80)
    if not project_objective:
        project_objective = _extract_readme_summary(root / "README.md")

    src_dir = ""
    for cand in ("src", "app", "lib", "packages", "backend", "frontend", "cmd", "pkg", "notebooks", "scenes"):
        if (root / cand).is_dir() and not (root / cand).is_symlink():
            src_dir = f"{cand}/"
            break
    test_dir = ""
    for cand in ("tests", "test", "__tests__", "spec"):
        if (root / cand).is_dir() and not (root / cand).is_symlink():
            test_dir = f"{cand}/"
            break

    protected_list: List[str] = []
    if src_dir:
        protected_list.append(src_dir)
    for mfile in ("package.json", "pyproject.toml", "Cargo.toml", "go.mod"):
        if (root / mfile).is_file():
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

    return {
        "existing_project": existing_project,
        "project_name": project_name,
        "project_objective": project_objective,
        "recommended_profile": recommended_profile,
        "tech_stack": tech_items,
        "key_directories": {
            "src_dir": src_dir,
            "test_dir": test_dir,
            "top_level_dirs": top_dirs[:20],
            "protected_paths": protected_list,
            "workflow_target_glob": target_glob,
        },
        "commands": commands,
        "placeholders": placeholders,
        "scanned_files": scanned_files,
    }


def _escape_placeholder_for_file(path: Path, value: str) -> str:
    if path.suffix.lower() in (".json", ".py"):
        return json.dumps(value, ensure_ascii=False)[1:-1]
    return value


def _validate_python_syntax_if_py(path: Path, content: str) -> None:
    if path.suffix.lower() != ".py":
        return
    flags = ast.PyCF_ALLOW_TOP_LEVEL_AWAIT if path.parent.name == "workflows" else 0
    try:
        compile(content, str(path), "exec", flags=flags)
    except (SyntaxError, ValueError) as exc:
        raise ValueError(f"Refusing to write invalid Python syntax to {path.name}: {exc}") from exc


def run_scan_project(
    apply: bool = False,
    json_output: bool = False,
    create_backup: bool = True,
    repo_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """Scans an existing project and optionally applies detected metadata to workflow placeholders (with Pre-Action Backup)."""
    root = (repo_root or REPO_ROOT).resolve()
    report = scan_project(repo_root=root)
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
                _validate_python_syntax_if_py(p, updated)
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

        for p, updated in candidates:
            p.write_text(updated, encoding="utf-8")
            applied_files.append(p.relative_to(root).as_posix())

        ck = _load_context_json(root)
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

        if ck.get("post_upgrade_placeholders_pending") and not scan_placeholders(repo_root=root, include_optional=False):
            ck["post_upgrade_placeholders_pending"] = False
            ck_changed = True

        if ck_changed:
            ck_path.parent.mkdir(parents=True, exist_ok=True)
            ck_path.write_text(json.dumps(ck, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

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
    value = raw_value.strip()
    if not value:
        raise ValueError(f"Value for {token} must be non-empty.")
    if "{{" in value or "}}" in value:
        raise ValueError(f"Value for {token} must not contain placeholder braces '{{{{' or '}}}}'.")
    if DRIVE_LETTER_RE.search(value):
        raise ValueError(f"Value for {token} must not contain a hardcoded drive letter path.")
    if PLACEHOLDER_SECRET_RE.search(value):
        raise ValueError(f"Refusing to write potential secret/credential into {token}.")
    if token == "{{FORBIDDEN_COMMAND_REGEX}}":
        try:
            re.compile(value)
        except re.error as exc:
            raise ValueError(f"Invalid regex for {token}: {exc}") from exc
    return value


def scan_placeholders(
    repo_root: Optional[Path] = None,
    include_optional: bool = True,
) -> Dict[str, List[Tuple[str, int]]]:
    """Scans active workflow config, rule, agent, skill, hook, workflow, and template files for {{PLACEHOLDERS}}."""
    root = (repo_root or REPO_ROOT).resolve()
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
                if not include_optional and token in OPTIONAL_PLACEHOLDERS:
                    continue
                found.setdefault(token, []).append((rel, idx))
    return dict(sorted(found.items()))


def run_check_placeholders(
    repo_root: Optional[Path] = None,
    fail_on_found: bool = False,
    guide: bool = False,
    json_output: bool = False,
    include_optional: bool = True,
) -> int:
    found = scan_placeholders(repo_root=repo_root, include_optional=include_optional)
    if json_output:
        items = []
        for token, locs in found.items():
            meta = PLACEHOLDER_GUIDE.get(token, {})
            items.append(
                {
                    "token": token,
                    "group": meta.get("group", "Custom / Other"),
                    "optional": token in OPTIONAL_PLACEHOLDERS,
                    "description": meta.get("description", "Custom workflow placeholder"),
                    "example": meta.get("example", ""),
                    "locations": [f"{rel}:{ln}" for rel, ln in locs],
                }
            )
        print(json.dumps({"remaining_count": len(items), "placeholders": items}, indent=2, ensure_ascii=False))
        return 1 if (fail_on_found and found) else 0
    if not found:
        print("[Placeholders] All workflow placeholders have been filled (0 remaining).")
        return 0
    total_refs = sum(len(locs) for locs in found.values())
    print(f"[Placeholders] Found {len(found)} unique placeholder(s) ({total_refs} reference(s)):")
    for token, locs in found.items():
        sample = ", ".join(f"{rel}:{ln}" for rel, ln in locs[:4])
        extra = f" (+{len(locs) - 4} more)" if len(locs) > 4 else ""
        if guide:
            meta = PLACEHOLDER_GUIDE.get(token, {})
            opt_tag = " [optional]" if token in OPTIONAL_PLACEHOLDERS else ""
            desc = meta.get("description", "Custom workflow placeholder")
            ex = meta.get("example", "")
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
                    updated = _replace_configured_language(updated, None, value)
                else:
                    replacement = _escape_placeholder_for_file(path, value)
                    updated = updated.replace(token, replacement)
            if updated != raw:
                _validate_python_syntax_if_py(path, updated)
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
    for path, updated in candidates:
        path.write_text(updated, encoding="utf-8")
        applied_files.append(path.relative_to(root).as_posix())

    ck = _load_context_json(root)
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

    ck_path.parent.mkdir(parents=True, exist_ok=True)
    ck_path.write_text(json.dumps(ck, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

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
    if _is_junction_or_symlink(item):
        return False
    if re.match(r"^\d{8}T\d{6}\d{6}Z", item.name) or re.match(r"^\d{8}(?:[-_]|$)", item.name):
        return True
    if item.is_dir() and (item / "manifest.json").is_file():
        return True
    return False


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
    backup_base = (root / "backup").resolve()
    bdir = (
        (backup_dir if backup_dir.is_absolute() else root / backup_dir).resolve()
        if backup_dir
        else _find_latest_backup(root)
    )
    if not allow_external_backup:
        try:
            bdir.relative_to(backup_base)
        except ValueError as exc:
            raise ValueError(f"Refusing backup directory outside {backup_base}: {bdir}") from exc

    manifest_path = bdir / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Backup manifest not found: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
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
            if raw_dest.is_symlink():
                raise ValueError(f"Refusing to overwrite symlink during rollback: {rel_path}")
            dest = raw_dest.resolve()
            try:
                dest.relative_to(root)
            except ValueError as exc:
                raise ValueError(f"Refusing path outside repo root: {rel_path}") from exc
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
            if raw_dest.is_symlink():
                planned_remove.append((rel_path, raw_dest))
            else:
                dest = raw_dest.resolve()
                try:
                    dest.relative_to(root)
                except ValueError as exc:
                    raise ValueError(f"Refusing path outside repo root: {rel_path}") from exc
                if dest.is_file():
                    planned_remove.append((rel_path, dest))
                else:
                    unchanged.append(rel_path)

    restored: List[str] = []
    removed: List[str] = []
    for rel_path, src, dest in planned_restore:
        if apply:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
        restored.append(rel_path)
    for rel_path, dest in planned_remove:
        if apply:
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


def run_inspect(
    mode: str = "quick",
    tools: Optional[Sequence[str]] = None,
    timeout: int = 120,
    fail_fast: bool = False,
    json_output: bool = False,
    report: Optional[Path] = None,
    repo_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """Runs standardized workflow health gates and optional --tool scripts in one command."""
    root = (repo_root or REPO_ROOT).resolve()
    gates: List[Tuple[str, str, List[str]]] = []

    if mode in ("quick", "full"):
        verifier = root / ".agents" / "scripts" / "verify_workflow.py"
        if verifier.is_file():
            gates.append(("verify_workflow", "workflow", [sys.executable, str(verifier), "--root", str(root)]))
        scripts_dir = root / ".agents" / "scripts"
        if scripts_dir.is_dir() and list(scripts_dir.glob("test_*.py")):
            gates.append(
                (
                    "workflow_unittest",
                    "test",
                    [sys.executable, "-m", "unittest", "discover", "-s", ".agents/scripts", "-p", "test_*.py"],
                )
            )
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

    wf_info = _load_workflow_version(root)
    summary: Dict[str, Any] = {
        "timestamp": _format_rfc3339_utc(_utc_now()),
        "workflow_name": wf_info["workflow_name"],
        "workflow_version": wf_info["workflow_version"],
        "mode": mode,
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


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Portable Agent Workflow — Unified Ops CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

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
    ins.add_argument("--timeout", type=int, default=120, help="Per-gate timeout in seconds (default: 120)")
    ins.add_argument("--fail-fast", action="store_true", help="Stop immediately on first failing gate")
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
    su.add_argument("--no-backup", action="store_true", help="Skip automatic Pre-Action Backup before applying")
    su.add_argument("--repo-root", default=None, help="Override repository root")

    sp = subparsers.add_parser(
        "scan-project",
        help="Analyze an existing project (nature, name, objective, tech stack, key directories, commands) and optionally populate workflow placeholders (--apply)",
    )
    sp.add_argument("--apply", action="store_true", help="Populate detected placeholders in workflow files (creates Pre-Action Backup first)")
    sp.add_argument("--json", action="store_true", dest="json_output", help="Output scan results as JSON")
    sp.add_argument("--no-backup", action="store_true", help="Skip Pre-Action Backup when using --apply")
    sp.add_argument("--repo-root", default=None, help="Override repository root")

    sl = subparsers.add_parser("set-language", help="Configure chat/artifacts language for first-time setup")
    sl.add_argument("--lang", required=True, help="Preferred user chat & artifacts language (e.g., English, Thai)")
    sl.add_argument("--no-backup", action="store_true", help="Skip automatic Pre-Action Backup before replacing")
    sl.add_argument("--repo-root", default=None, help="Override repository root")

    cp = subparsers.add_parser("check-placeholders", help="List remaining {{PLACEHOLDERS}} in workflow files")
    cp.add_argument("--fail-on-found", action="store_true", help="Exit 1 if unfilled placeholders remain")
    cp.add_argument("--guide", action="store_true", help="Show plain-language description and example for each placeholder")
    cp.add_argument("--active-only", action="store_true", help="Exclude optional MCP/hook extras from scan")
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
    ho.add_argument("--conversation-id", default=None, help="Source Antigravity conversation ID for targeted context lookup")
    ho.add_argument("--repo-root", default=None, help="Override repository root")

    tk = subparsers.add_parser("task", help="Log, track, and update persistent tasks (.agents/ck/tasks.json)")
    tk.add_argument("action", choices=("add", "update", "list", "done"), help="Task operation")
    tk.add_argument("--id", dest="task_id", default=None, help="Task ID (e.g., T-001)")
    tk.add_argument("--title", default=None, help="Task title")
    tk.add_argument("--status", choices=TASK_VALID_STATUSES, default=None, help="Task status or list filter")
    tk.add_argument("--progress", type=int, default=None, help="Completion percentage (0-100)")
    tk.add_argument("--blocker", default=None, help="Current blocker note")
    tk.add_argument("--next", dest="next_step", default=None, help="Next concrete step")
    tk.add_argument("--json", action="store_true", dest="json_output", help="Output JSON for list")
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

    icp = subparsers.add_parser(
        "install-context-plugin",
        help="Install the bundled Context & Quota Pie-Chart sidecar plugin into ~/.gemini/config/plugins/context-meter",
    )
    icp.add_argument("--dest", default=None, help="Override plugin destination directory")
    icp.add_argument("--repo-root", default=None, help="Override repository root")
    return parser


TASK_VALID_STATUSES = ("pending", "in_progress", "blocked", "done")


def _load_tasks_store(tasks_path: Path) -> Dict[str, Any]:
    if not tasks_path.is_file():
        return {"schema_version": "1.0.0", "updated_at": "", "tasks": []}
    try:
        data = json.loads(tasks_path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("tasks"), list):
            return data
    except (OSError, json.JSONDecodeError):
        pass
    raise ValueError(f"Corrupt or unsupported tasks store: {tasks_path}")


def _save_tasks_store(tasks_path: Path, store: Dict[str, Any]) -> None:
    tasks_path.parent.mkdir(parents=True, exist_ok=True)
    store["updated_at"] = _format_rfc3339_utc(_utc_now())
    tasks_path.write_text(json.dumps(store, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _next_task_id(tasks: List[Dict[str, Any]]) -> str:
    max_num = 0
    for item in tasks:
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
    json_output: bool = False,
    repo_root: Optional[Path] = None,
) -> Dict[str, Any]:
    root = (repo_root or REPO_ROOT).resolve()
    tasks_path = root / ".agents" / "ck" / "tasks.json"
    store = _load_tasks_store(tasks_path)
    tasks: List[Dict[str, Any]] = store["tasks"]
    now_iso = _format_rfc3339_utc(_utc_now())

    if progress is not None and not (0 <= progress <= 100):
        raise ValueError("Progress must be between 0 and 100")
    if status is not None and status not in TASK_VALID_STATUSES:
        raise ValueError(f"Invalid status '{status}'. Expected one of: {', '.join(TASK_VALID_STATUSES)}")

    if action == "add":
        if not title or not title.strip():
            raise ValueError("Task 'add' requires --title")
        new_id = (task_id or _next_task_id(tasks)).strip()
        if any(str(t.get("id")) == new_id for t in tasks):
            raise ValueError(f"Task ID '{new_id}' already exists")
        item: Dict[str, Any] = {
            "id": new_id,
            "title": title.strip(),
            "status": status or "pending",
            "progress": 100 if (status == "done") else (progress if progress is not None else 0),
            "blocker": (blocker or "").strip(),
            "next_step": (next_step or "").strip(),
            "updated_at": now_iso,
        }
        tasks.append(item)
        _save_tasks_store(tasks_path, store)
        print(f"[Task Added] {item['id']} [{item['status']} {item['progress']}%] {item['title']}")
        return item

    if action in ("update", "done"):
        if not task_id:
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
                if status == "done" and progress is None:
                    target["progress"] = 100
            if progress is not None:
                target["progress"] = progress
            if blocker is not None:
                target["blocker"] = blocker.strip()
            if next_step is not None:
                target["next_step"] = next_step.strip()
        target["updated_at"] = now_iso
        _save_tasks_store(tasks_path, store)
        tag = "Task Done" if action == "done" else "Task Updated"
        print(f"[{tag}] {target['id']} [{target['status']} {target['progress']}%] {target['title']}")
        return target

    if action == "list":
        filtered = [t for t in tasks if not status or t.get("status") == status]
        result = {"total": len(filtered), "tasks": filtered}
        if json_output:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        elif not filtered:
            print("[Tasks] No matching tasks.")
        else:
            print(f"[Tasks] total={len(filtered)}")
            for t in filtered:
                extra = f" | blocker={t['blocker']}" if t.get("blocker") else ""
                nxt = f" | next={t['next_step']}" if t.get("next_step") else ""
                print(f"  - {t['id']} [{t['status']} {t['progress']}%] {t['title']}{extra}{nxt}")
        return result

    raise ValueError(f"Unsupported task action: {action}")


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
    )
    if json_output:
        _safe_print(json.dumps(usage, indent=2, ensure_ascii=False))
    elif not usage.get("available"):
        _safe_print(f'[Context Usage] Unavailable: {usage.get("reason", "unknown")}')
    else:
        _safe_print(workflow_hooks.render_context_usage_markdown(usage))
    return usage


def run_install_context_plugin(
    dest: Optional[Path] = None,
    repo_root: Optional[Path] = None,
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
    if target.exists():
        if not target.is_dir():
            raise ValueError(f"Refusing to overwrite non-directory destination: {target}")
        if any(target.iterdir()):
            manifest_file = target / "plugin.json"
            is_same_plugin = False
            if manifest_file.is_file() and not _is_junction_or_symlink(manifest_file):
                try:
                    existing_meta = json.loads(manifest_file.read_text(encoding="utf-8"))
                    is_same_plugin = isinstance(existing_meta, dict) and existing_meta.get("name") == "context-meter"
                except (OSError, json.JSONDecodeError):
                    is_same_plugin = False
            if not is_same_plugin:
                raise ValueError(
                    f"Refusing to overwrite non-empty directory that is not an existing context-meter plugin: {target}"
                )
        try:
            shutil.rmtree(target)
        except PermissionError as exc:
            raise PermissionError(
                f"Cannot overwrite locked plugin directory '{target}'. "
                "Please close Antigravity completely and retry."
            ) from exc
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src, target, dirs_exist_ok=True)
    print(f"[Plugin Installed] {target}")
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
            auto_preset=args.auto_preset,
            auto_features=auto_overrides if any(v is not None for v in auto_overrides.values()) else None,
            swarm_pool=args.swarm_pool,
            swarm_trigger=args.swarm_trigger,
            swarm_min_files=args.swarm_min_files,
            swarm_min_streams=args.swarm_min_streams,
            swarm_min_quota=args.swarm_min_quota,
            repo_root=root,
            create_backup=not args.no_backup,
        )
        return 0
    if args.command == "scan-project":
        run_scan_project(
            apply=args.apply,
            json_output=args.json_output,
            create_backup=not args.no_backup,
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
    if args.command == "install-context-plugin":
        run_install_context_plugin(
            dest=Path(args.dest) if args.dest else None,
            repo_root=root,
        )
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
