#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Portable Agent Workflow — Evolutionary Learning, Knowledge Recall & Bug Ledger Engine
Provides learning_memory.json v1.2.0 (backward-compatible with v1.1.0), normalized
root-cause fingerprinting, offline BM25/token+path+tag recall across 4 verified sources,
expanded pattern mining, stale-knowledge auditing, and structured Bug Ledger (.agents/ck/bugs.json).
Pure Python 3.10+ Standard Library only.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import math
import os
import re
import stat
import sys
import tempfile
import threading
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Sequence, Set, Tuple, Union

LEARNING_MEMORY_SCHEMA_VERSION = "1.2.0"
BUG_LEDGER_SCHEMA_VERSION = "1.0.0"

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
LEARNING_FAILED_APPROACHES_MAX = 10

BUG_VALID_ACTIONS: Tuple[str, ...] = ("add", "list", "update", "close", "summary")
BUG_VALID_SEVERITIES: Tuple[str, ...] = ("critical", "major", "minor")
BUG_VALID_STATUSES: Tuple[str, ...] = ("open", "in_progress", "resolved", "wontfix")
BUG_SEVERITY_RANK: Dict[str, int] = {"critical": 0, "major": 1, "minor": 2}
BUG_STATUS_RANK: Dict[str, int] = {"open": 0, "in_progress": 1, "resolved": 2, "wontfix": 3}

LEARNING_SECRET_PATTERNS: Tuple[Tuple[str, re.Pattern[str]], ...] = (
    ("github_token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("github_pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("gitlab_pat", re.compile(r"\bglpat-[A-Za-z0-9_-]{16,}\b")),
    ("npm_token", re.compile(r"\bnpm_[A-Za-z0-9]{20,}\b")),
    ("pypi_token", re.compile(r"\bpypi-[A-Za-z0-9_-]{20,}\b")),
    ("sendgrid_key", re.compile(r"\bSG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}\b")),
    ("huggingface_token", re.compile(r"\bhf_[A-Za-z0-9]{20,}\b")),
    ("google_oauth_token", re.compile(r"\bya29\.[0-9A-Za-z_-]{20,}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{10,}\b")),
    ("stripe_key", re.compile(r"\b(?:sk|rk|pk)_(?:live|test)_[0-9A-Za-z]{16,}\b")),
    ("openai_or_api_key", re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("jwt_token", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b")),
    ("url_credentials", re.compile(r"[A-Za-z][A-Za-z0-9+.-]*://[^/\s:@]+:[^/\s@]+@[^\s]+")),
    ("private_key_block", re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")),
    (
        "credential_assignment",
        re.compile(
            r"(?i)\b[A-Za-z0-9_]*(?:password|passwd|pwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token|refresh[_-]?token|client[_-]?secret|private[_-]?key|token)['\"]?\s*[:=]\s*['\"]?[^\s'\",;}{]{4,}"
        ),
    ),
    ("bearer_token", re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._-]{16,}\b")),
    (
        "basic_auth_token",
        re.compile(
            r"\b(?i:basic)\s+(?=[A-Za-z0-9+/=]{8,}(?=$|[\s'\",;)|&]))(?:(?=[A-Za-z0-9+/=]*[a-z][A-Z])|(?=[A-Za-z0-9+/=]*[0-9+/=]))[A-Za-z0-9+/=]{8,}(?=$|[\s'\",;)|&])"
        ),
    ),
    ("basic_auth_header", re.compile(r"(?i)Authorization:\s*Basic\s+[A-Za-z0-9+/=]{8,}")),
)

LEARNING_MINE_RULES: Tuple[Tuple[str, str, re.Pattern[str], str, str], ...] = (
    (
        "PAT-hook-guardrail",
        "PreToolUse hooks and security guardrails",
        re.compile(r"(?:pretooluse|hooks?\.json|workflow_hooks|guard|security)", re.IGNORECASE),
        "hook",
        "Consolidate recurring guard conditions into PreToolUse or add regression tests (0 token/turn).",
    ),
    (
        "PAT-verifier-gate",
        "Workflow audit and regression test gates",
        re.compile(r"(?:verify_workflow|inspect|unittest|pytest|regression|audit)", re.IGNORECASE),
        "test",
        "Convert recurring manual checks into deterministic assertions in verify_workflow.py or tests.",
    ),
    (
        "PAT-handoff-context",
        "Context management, handoff, and checkpoints",
        re.compile(r"(?:handoff|checkpoint|context-usage|context_meter|rehydration)", re.IGNORECASE),
        "cli",
        "Refine checkpoint/handoff CLI automation to keep cross-window recovery O(1).",
    ),
    (
        "PAT-backup-rollback",
        "Backup, unified diff, and rollback operations",
        re.compile(r"(?:backup|rollback|unified diff|\.diff|pre-action)", re.IGNORECASE),
        "cli",
        "Harden backup/diff/rollback scripts and cover edge cases with deterministic unit tests.",
    ),
    (
        "PAT-bug-rca",
        "Root-cause debugging and bug reports",
        re.compile(r"(?:\brca\b|bug-report|sibling risk|confession|regression)", re.IGNORECASE),
        "solution",
        "Archive verified fixes in artifacts/solutions/ and add a regression test to prevent recurrence.",
    ),
)

_VOLATILE_PATTERNS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\b\d{4}-\d{2}-\d{2}(?:[T\s]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)?\b", re.IGNORECASE), "<ts>"),
    (re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.IGNORECASE), "<uuid>"),
    (re.compile(r"\b0x[0-9a-f]{4,}\b", re.IGNORECASE), "<hex>"),
    (re.compile(r"\b[0-9a-f]{12,64}\b", re.IGNORECASE), "<hex>"),
    (re.compile(r"(?:/(?:tmp|var/folders)|\\temp)\\?[^\s'\"`)]*", re.IGNORECASE), "<tmp>"),
    (re.compile(r"\btmp[a-z0-9_]{4,}\b", re.IGNORECASE), "<tmp>"),
    (
        re.compile(
            r"\bline\s+\d+(?:\s*,\s*col(?:umn)?\s+\d+)?(?=$|[\s,;)\"'\[\]])",
            re.IGNORECASE,
        ),
        "<line>",
    ),
    (
        re.compile(
            r"(\.(?:py|ts|tsx|js|jsx|mjs|cjs|go|rs|java|rb|php|cs|c|cpp|h|md|json|yml|yaml|sql|sh|ps1)):\d+(?::\d+)?(?=$|[\s,;)\"'\[\]])",
            re.IGNORECASE,
        ),
        r"\1<line>",
    ),
    (re.compile(r"\bpid[=:\s]+\d+\b", re.IGNORECASE), "pid=<pid>"),
    (re.compile(r"\b\d+(?:\.\d+)?\s*(?:ms|sec|secs|seconds)\b", re.IGNORECASE), "<dur>"),
)

_PATH_REF_RE = re.compile(
    r"`([A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+\.(?:py|ts|tsx|js|jsx|mjs|cjs|json|md|yml|yaml|toml|sql|sh|ps1|css|html))`"
)
_MODULE_MENTION_RE = re.compile(
    r"\b([A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*\.(?:py|ts|tsx|js|jsx|mjs|go|rs|sql|json))\b"
)
_DRIVE_LETTER_RE = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/]")
_STOP_WORDS: Set[str] = {
    "the", "and", "for", "with", "that", "this", "from", "into", "when", "then",
    "only", "also", "have", "has", "was", "were", "are", "not", "but", "can",
    "use", "using", "file", "files", "run", "test", "tests", "none", "true", "false",
}
_THREAD_LOCKS: Dict[str, threading.Lock] = {}
_THREAD_LOCKS_GUARD = threading.Lock()


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _format_rfc3339_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _safe_print(text: str) -> None:
    try:
        print(text)
    except UnicodeEncodeError:
        enc = getattr(sys.stdout, "encoding", None) or "ascii"
        print(text.encode(enc, errors="replace").decode(enc, errors="replace"))


def _is_junction_or_symlink(path: Path) -> bool:
    if path.is_symlink():
        return True
    isjunction = getattr(os.path, "isjunction", None)
    if isjunction is not None:
        try:
            if isjunction(path):
                return True
        except OSError:
            return False
    if os.name == "nt":
        try:
            st = os.lstat(path)
            reparse = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
            if bool(getattr(st, "st_file_attributes", 0) & reparse):
                return True
        except OSError:
            return False
    return False


def _get_thread_lock(lock_path: Path) -> threading.Lock:
    key = str(lock_path.resolve())
    with _THREAD_LOCKS_GUARD:
        lock = _THREAD_LOCKS.get(key)
        if lock is None:
            lock = threading.Lock()
            _THREAD_LOCKS[key] = lock
        return lock


@contextlib.contextmanager
def _file_lock(lock_path: Path, timeout_sec: float = 10.0) -> Iterator[None]:
    if _is_junction_or_symlink(lock_path) or _is_junction_or_symlink(lock_path.parent):
        raise ValueError(f"Refused to lock through symlink/junction: {lock_path}")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    if _is_junction_or_symlink(lock_path) or _is_junction_or_symlink(lock_path.parent):
        raise ValueError(f"Refused to lock through symlink/junction: {lock_path}")
    tlock = _get_thread_lock(lock_path)
    with tlock:
        fh = None
        locked = False
        try:
            fh = open(lock_path, "a+b")
            deadline = time.monotonic() + timeout_sec
            if os.name == "nt":
                import msvcrt

                fh.seek(0, os.SEEK_END)
                if fh.tell() == 0:
                    fh.write(b"0")
                    fh.flush()
                while True:
                    try:
                        fh.seek(0)
                        msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                        locked = True
                        break
                    except OSError:
                        if time.monotonic() >= deadline:
                            raise TimeoutError(f"Timed out acquiring lock: {lock_path}")
                        time.sleep(0.05)
            else:
                import fcntl

                while True:
                    try:
                        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                        locked = True
                        break
                    except BlockingIOError:
                        if time.monotonic() >= deadline:
                            raise TimeoutError(f"Timed out acquiring lock: {lock_path}")
                        time.sleep(0.05)
            yield
        finally:
            if fh is not None:
                if locked:
                    try:
                        if os.name == "nt":
                            import msvcrt

                            fh.seek(0)
                            msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
                        else:
                            import fcntl

                            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
                    except OSError as exc:
                        print(f"[workflow_learning] lock release warning: {exc}", file=sys.stderr)
                fh.close()


def _atomic_write_text(path: Path, content: str) -> None:
    if _is_junction_or_symlink(path) or _is_junction_or_symlink(path.parent):
        raise ValueError(f"Refused atomic write through symlink/junction: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    if _is_junction_or_symlink(path) or _is_junction_or_symlink(path.parent):
        raise ValueError(f"Refused atomic write through symlink/junction: {path}")
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
            fh.flush()
            try:
                os.fsync(fh.fileno())
            except OSError as exc:
                print(f"[workflow_learning] fsync skipped: {exc}", file=sys.stderr)
        for attempt in range(5):
            try:
                os.replace(tmp_path, path)
                break
            except PermissionError:
                if os.name != "nt" or attempt >= 4:
                    raise
                time.sleep(0.02 * (attempt + 1))
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError as exc:
            print(f"[workflow_learning] temp cleanup warning: {exc}", file=sys.stderr)
        raise


def _sanitize_slug(raw: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "_", str(raw or "").strip().lower()).strip("_.-")
    return (cleaned or "item")[:60]


def assert_no_secrets(*values: Optional[str]) -> None:
    for val in values:
        if not val:
            continue
        text = str(val)
        for label, pat in LEARNING_SECRET_PATTERNS:
            if pat.search(text):
                raise ValueError(f"Refused to store entry: potential secret detected ({label}).")


def normalize_tags(raw_tags: Optional[Sequence[str]]) -> List[str]:
    result: List[str] = []
    seen: Set[str] = set()
    for item in raw_tags or ():
        for part in str(item or "").split(","):
            tok = re.sub(r"[^a-zA-Z0-9._/-]+", "-", part.strip().lower()).strip("-")
            if tok and tok not in seen:
                seen.add(tok)
                result.append(tok)
    return result


def normalize_rel_paths(raw_paths: Optional[Sequence[str]]) -> List[str]:
    result: List[str] = []
    seen: Set[str] = set()
    for item in raw_paths or ():
        for part in str(item or "").split(","):
            p = part.strip().replace("\\", "/")
            if not p:
                continue
            if _DRIVE_LETTER_RE.search(p) or p.startswith("/"):
                raise ValueError(f"Refused absolute or drive-letter path in metadata: {p!r}")
            while p.startswith("./"):
                p = p[2:]
            p = re.sub(r"/+", "/", p).rstrip("/")
            if not p or p == ".." or p.startswith("../") or "/../" in p or p.endswith("/.."):
                raise ValueError(f"Refused traversal path in metadata: {part!r}")
            key = p.casefold()
            if key not in seen:
                seen.add(key)
                result.append(p)
    return result


def normalize_context_for_fingerprint(context: str) -> str:
    text = str(context or "").strip().lower()
    for pat, repl in _VOLATILE_PATTERNS:
        text = pat.sub(repl, text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def compute_legacy_signature(error_type: str, context: str) -> str:
    norm_type = re.sub(r"\s+", " ", error_type.strip().lower())
    norm_ctx = re.sub(r"\s+", " ", context.strip().lower())
    return hashlib.sha256(f"{norm_type}::{norm_ctx}".encode("utf-8")).hexdigest()[:12]


def compute_error_signature(error_type: str, context: str) -> str:
    norm_type = re.sub(r"\s+", " ", error_type.strip().lower())
    norm_ctx = normalize_context_for_fingerprint(context)
    return hashlib.sha256(f"{norm_type}::{norm_ctx}".encode("utf-8")).hexdigest()[:12]


def _parse_iso_timestamp(raw: str) -> Optional[datetime]:
    val = str(raw or "").strip()
    if not val:
        return None
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", val):
        try:
            d = date.fromisoformat(val)
            return datetime(d.year, d.month, d.day, tzinfo=timezone.utc)
        except ValueError:
            return None
    try:
        dt = datetime.fromisoformat(val.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


def learning_memory_path(repo_root: Path) -> Path:
    return repo_root / ".agents" / "ck" / "learning_memory.json"


def bugs_store_path(repo_root: Path) -> Path:
    return repo_root / ".agents" / "ck" / "bugs.json"


def _default_recall_telemetry() -> Dict[str, Any]:
    return {
        "total_queries": 0,
        "queries_with_hits": 0,
        "total_hits_returned": 0,
        "last_query_at": "",
    }


def _upgrade_entry_v12(entry: Dict[str, Any]) -> None:
    entry.setdefault("root_cause", "")
    if not isinstance(entry.get("tags"), list):
        entry["tags"] = []
    if not isinstance(entry.get("files"), list):
        entry["files"] = []
    if not isinstance(entry.get("failed_approaches"), list):
        entry["failed_approaches"] = []
    entry.setdefault("verify_cmd", "")
    entry.setdefault("severity", "")


def load_learning_memory(mem_path: Path) -> Dict[str, Any]:
    if _is_junction_or_symlink(mem_path) or _is_junction_or_symlink(mem_path.parent):
        raise ValueError(f"Refused to read learning memory through symlink/junction: {mem_path}")
    if not mem_path.exists():
        return {
            "schema_version": LEARNING_MEMORY_SCHEMA_VERSION,
            "updated_at": _format_rfc3339_utc(_utc_now()),
            "errors": {},
            "patterns": {},
            "corrections": {},
            "user_profile": {},
            "guardrail_blocks": {},
            "recall_telemetry": _default_recall_telemetry(),
        }
    try:
        data = json.loads(mem_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Corrupted learning memory file ({mem_path}): {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("errors"), dict) or not isinstance(data.get("patterns"), dict):
        raise ValueError(f"Invalid learning memory schema in {mem_path}: expected object with 'errors' and 'patterns'.")
    for extra_key in ("corrections", "user_profile", "guardrail_blocks"):
        if extra_key not in data:
            data[extra_key] = {}
        elif not isinstance(data[extra_key], dict):
            raise ValueError(f"Invalid learning memory schema in {mem_path}: '{extra_key}' must be an object.")
    rt = data.get("recall_telemetry")
    if not isinstance(rt, dict):
        data["recall_telemetry"] = _default_recall_telemetry()
    else:
        for k, default_v in _default_recall_telemetry().items():
            rt.setdefault(k, default_v)
    for bucket_name in ("errors", "corrections", "patterns"):
        for item in data[bucket_name].values():
            if isinstance(item, dict):
                _upgrade_entry_v12(item)
    data["schema_version"] = LEARNING_MEMORY_SCHEMA_VERSION
    return data


def save_learning_memory(mem_path: Path, store: Dict[str, Any]) -> None:
    if _is_junction_or_symlink(mem_path) or _is_junction_or_symlink(mem_path.parent):
        raise ValueError(f"Refused to write learning memory through symlink/junction: {mem_path}")
    mem_path.parent.mkdir(parents=True, exist_ok=True)
    store["schema_version"] = LEARNING_MEMORY_SCHEMA_VERSION
    store["updated_at"] = _format_rfc3339_utc(_utc_now())
    _atomic_write_text(mem_path, json.dumps(store, indent=2, ensure_ascii=False) + "\n")


def _insert_readme_bullet(readme_path: Path, bullet: str, default_heading: str) -> None:
    if _is_junction_or_symlink(readme_path) or _is_junction_or_symlink(readme_path.parent):
        raise ValueError(f"Refused to update README through symlink/junction: {readme_path}")
    readme_path.parent.mkdir(parents=True, exist_ok=True)
    if readme_path.is_file():
        lines = readme_path.read_text(encoding="utf-8", errors="replace").splitlines()
    else:
        lines = [default_heading, ""]
    insert_idx = 0
    for idx, ln in enumerate(lines):
        if ln.startswith("#"):
            insert_idx = idx + 1
            break
    while insert_idx < len(lines) and (lines[insert_idx].strip() == "" or lines[insert_idx].startswith(">")):
        insert_idx += 1
    lines.insert(insert_idx, bullet)
    if insert_idx + 1 < len(lines) and lines[insert_idx + 1].strip() != "":
        lines.insert(insert_idx + 1, "")
    _atomic_write_text(readme_path, "\n".join(lines).rstrip() + "\n")


def _ensure_category_linked_in_artifacts_readme(root: Path, category: str, description: str) -> None:
    artifacts_readme = root / "artifacts" / "README.md"
    if not artifacts_readme.is_file() or _is_junction_or_symlink(artifacts_readme):
        return
    text = artifacts_readme.read_text(encoding="utf-8", errors="replace")
    if f"./{category}/README.md" in text or f"[{category}]" in text:
        return
    bullet = f"- [{category}](./{category}/README.md) — {description}"
    lines = text.splitlines()
    lines.append(bullet)
    _atomic_write_text(artifacts_readme, "\n".join(lines).rstrip() + "\n")


def _save_promoted_solution(
    root: Path,
    entry_kind: str,
    entry: Dict[str, Any],
    target: str,
    note: str,
) -> Path:
    now = _utc_now()
    date_str = now.strftime("%Y-%m-%d")
    date_compact = now.strftime("%Y%m%d")
    entry_id = str(entry.get("id") or "item")
    label = str(entry.get("error_type") or entry.get("category") or entry.get("label") or entry_id)
    slug = _sanitize_slug(f"{date_compact}_{entry_id}_{label}")
    context_text = str(entry.get("context") or entry.get("mistake") or entry.get("proposal") or "-")
    root_cause_text = str(entry.get("root_cause") or "").strip()
    resolution_text = str(entry.get("resolution") or entry.get("preferred") or note or entry.get("proposal") or "-")
    verify_cmd = str(entry.get("verify_cmd") or "").strip()
    files = entry.get("files") if isinstance(entry.get("files"), list) else []
    failed = entry.get("failed_approaches") if isinstance(entry.get("failed_approaches"), list) else []
    assert_no_secrets(
        label,
        context_text,
        root_cause_text,
        resolution_text,
        verify_cmd,
        note,
        *(str(x) for x in files),
        *(str(x) for x in failed),
    )
    art_dir = root / "artifacts"
    sol_base = art_dir / "solutions"
    sol_dir = sol_base / date_str
    sol_path = sol_dir / f"{slug}.md"
    for cand in (art_dir, sol_base, sol_dir, sol_path):
        if _is_junction_or_symlink(cand):
            raise ValueError(f"Refused to write promoted solution through symlink/junction: {cand}")
    sol_dir.mkdir(parents=True, exist_ok=True)
    count = int(entry.get("count") or 0)
    lines = [
        f"# Solution: {label} (`{entry_id}`)",
        "",
        f"- **Date:** `{date_str}`",
        f"- **Kind:** `{entry_kind}`",
        f"- **Occurrences:** `{count}`",
        f"- **Promoted To:** `{target}`",
    ]
    if files:
        lines.append(f"- **Affected Files:** {', '.join(f'`{f}`' for f in files)}")
    if verify_cmd:
        lines.append(f"- **Verify Command:** `{verify_cmd}`")
    lines.extend(["", "## Context / Recurring Cause", context_text])
    if root_cause_text:
        lines.extend(["", "## Root Cause", root_cause_text])
    lines.extend(["", "## Resolution & Guardrail", resolution_text])
    if failed:
        lines.extend(["", "## Failed Approaches (Avoid Repeating)"])
        lines.extend(f"- {item}" for item in failed)
    if note and note != resolution_text:
        lines.extend(["", "## Additional Notes", note])
    _atomic_write_text(sol_path, "\n".join(lines).rstrip() + "\n")

    rel_from_solutions = f"{date_str}/{sol_path.name}"
    sol_readme = root / "artifacts" / "solutions" / "README.md"
    already_listed = False
    if sol_readme.is_file():
        existing = sol_readme.read_text(encoding="utf-8", errors="replace")
        already_listed = f"./{rel_from_solutions})" in existing or rel_from_solutions in existing
    if not already_listed:
        safe_label = re.sub(r"[\r\n\[\]]+", " ", label).strip()
        bullet = f"- {date_str} — [`{entry_id}` {safe_label} (`{target}`)](./{rel_from_solutions})"
        _insert_readme_bullet(sol_readme, bullet, default_heading="# Solutions Vault")
    _ensure_category_linked_in_artifacts_readme(
        root, "solutions", "Verified fixes for recurring problems and promoted lessons"
    )
    return sol_path


def _tokenize_search_text(text: str) -> List[str]:
    if not text:
        return []
    tokens: List[str] = []
    for raw in re.findall(r"[A-Za-z0-9_./-]+|[\u0E00-\u0E7F]{2,}", text):
        if re.match(r"^[\u0E00-\u0E7F]+$", raw):
            tokens.append(raw)
            if len(raw) >= 4:
                for i in range(0, len(raw) - 2, 2):
                    tokens.append(raw[i : i + 3])
            continue
        low = raw.lower().strip("._/-")
        if not low:
            continue
        if len(low) >= 2 and low not in _STOP_WORDS:
            tokens.append(low)
        split_camel = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", raw)
        for sub in re.split(r"[^A-Za-z0-9]+", split_camel.lower()):
            if len(sub) >= 2 and sub not in _STOP_WORDS and sub != low:
                tokens.append(sub)
    return tokens


def _extract_stale_paths(root: Path, candidate_paths: Sequence[str]) -> List[str]:
    stale: List[str] = []
    seen: Set[str] = set()
    for raw in candidate_paths:
        p = str(raw or "").strip().replace("\\", "/")
        while p.startswith("./"):
            p = p[2:]
        if not p or p in seen or _DRIVE_LETTER_RE.search(p) or p.startswith("/") or ".." in p.split("/"):
            continue
        seen.add(p)
        if not (root / p).exists():
            stale.append(p)
    return stale


def _collect_recall_documents(root: Path, include_retired: bool = False) -> List[Dict[str, Any]]:
    docs: List[Dict[str, Any]] = []

    mem_path = learning_memory_path(root)
    if (
        (mem_path.is_file() or mem_path.parent.is_dir())
        and not _is_junction_or_symlink(mem_path)
        and not _is_junction_or_symlink(mem_path.parent)
    ):
        try:
            store = load_learning_memory(mem_path)
            for kind, bucket_name in (("correction", "corrections"), ("error", "errors"), ("pattern", "patterns")):
                for item in store.get(bucket_name, {}).values():
                    if not isinstance(item, dict):
                        continue
                    status = str(item.get("status") or "OBSERVING")
                    if status == "DISMISSED":
                        continue
                    if status == "RETIRED" and not include_retired:
                        continue
                    title = (
                        f"{item.get('category', 'workflow')}: {item.get('mistake', '')}"
                        if kind == "correction"
                        else str(item.get("error_type") or item.get("label") or item.get("id") or "")
                    )
                    proven_fix = str(
                        item.get("resolution") or item.get("preferred") or item.get("proposal") or item.get("note") or ""
                    ).strip()
                    root_cause = str(item.get("root_cause") or "").strip()
                    verify_cmd = str(item.get("verify_cmd") or "").strip()
                    failed = [str(x) for x in (item.get("failed_approaches") or []) if str(x).strip()]
                    tags = [str(x).lower() for x in (item.get("tags") or []) if str(x).strip()]
                    files = [str(x) for x in (item.get("files") or []) if str(x).strip()]
                    stale = _extract_stale_paths(root, files)
                    body_parts = [
                        title,
                        str(item.get("context") or ""),
                        root_cause,
                        proven_fix,
                        " ".join(failed),
                        " ".join(tags),
                        " ".join(files),
                        str(item.get("note") or ""),
                    ]
                    docs.append(
                        {
                            "source": "learning_memory",
                            "kind": kind,
                            "id": str(item.get("id") or ""),
                            "title": title,
                            "status": status,
                            "root_cause": root_cause,
                            "resolution": proven_fix,
                            "failed_approaches": failed,
                            "verify_cmd": verify_cmd,
                            "tags": tags,
                            "files": files,
                            "stale_paths": stale,
                            "verified_useful_count": int(item.get("verified_useful_count") or 0),
                            "occurrences": int(item.get("count") or 1),
                            "path": ".agents/ck/learning_memory.json",
                            "search_text": " ".join(p for p in body_parts if p),
                        }
                    )
        except ValueError as exc:
            print(f"[workflow_learning] skipped corrupt learning_memory.json during recall: {exc}", file=sys.stderr)

    sol_dir = root / "artifacts" / "solutions"
    if sol_dir.is_dir() and not _is_junction_or_symlink(sol_dir):
        for md in sorted(sol_dir.rglob("*.md")):
            if md.name.lower() == "readme.md" or _is_junction_or_symlink(md):
                continue
            try:
                text = md.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            rel = md.relative_to(root).as_posix()
            title_m = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
            title = title_m.group(1).strip() if title_m else md.stem
            res_m = re.search(r"^##\s+Resolution[^\n]*\n([\s\S]*?)(?=^##\s+|\Z)", text, re.MULTILINE | re.IGNORECASE)
            rc_m = re.search(r"^##\s+Root Cause[^\n]*\n([\s\S]*?)(?=^##\s+|\Z)", text, re.MULTILINE | re.IGNORECASE)
            fail_m = re.search(r"^##\s+Failed Approaches[^\n]*\n([\s\S]*?)(?=^##\s+|\Z)", text, re.MULTILINE | re.IGNORECASE)
            failed_items = []
            if fail_m:
                for ln in fail_m.group(1).splitlines():
                    cleaned_ln = re.sub(r"^\s*[-*]\s*", "", ln).strip()
                    if cleaned_ln:
                        failed_items.append(cleaned_ln)
            ref_files = sorted({m.group(1) for m in _PATH_REF_RE.finditer(text) if not m.group(1).startswith("artifacts/")})
            stale = _extract_stale_paths(root, ref_files)
            docs.append(
                {
                    "source": "solutions",
                    "kind": "solution",
                    "id": md.stem,
                    "title": title,
                    "status": "VERIFIED_SOLUTION",
                    "root_cause": rc_m.group(1).strip()[:300] if rc_m else "",
                    "resolution": (res_m.group(1).strip() if res_m else text[:300])[:400],
                    "failed_approaches": failed_items,
                    "verify_cmd": "",
                    "tags": [],
                    "files": ref_files,
                    "stale_paths": stale,
                    "verified_useful_count": 1,
                    "occurrences": 1,
                    "path": rel,
                    "search_text": f"{title}\n{text}",
                }
            )

    bugs_path = bugs_store_path(root)
    if bugs_path.is_file() and not _is_junction_or_symlink(bugs_path):
        try:
            bstore = load_bugs_store(bugs_path)
            for item in bstore.get("bugs", {}).values():
                if not isinstance(item, dict):
                    continue
                files = [str(x) for x in (item.get("files") or []) if str(x).strip()]
                tags = [str(x).lower() for x in (item.get("tags") or []) if str(x).strip()]
                failed = [str(x) for x in (item.get("failed_approaches") or []) if str(x).strip()]
                stale = _extract_stale_paths(root, files)
                docs.append(
                    {
                        "source": "bug_ledger",
                        "kind": "bug",
                        "id": str(item.get("id") or ""),
                        "title": str(item.get("title") or ""),
                        "status": str(item.get("status") or "open").upper(),
                        "root_cause": str(item.get("root_cause") or ""),
                        "resolution": str(item.get("resolution") or ""),
                        "failed_approaches": failed,
                        "verify_cmd": str(item.get("verify_cmd") or ""),
                        "tags": tags,
                        "files": files,
                        "stale_paths": stale,
                        "verified_useful_count": 1 if item.get("status") == "resolved" else 0,
                        "occurrences": 1,
                        "path": ".agents/ck/bugs.json",
                        "search_text": " ".join(
                            str(x)
                            for x in (
                                item.get("id"),
                                item.get("title"),
                                item.get("severity"),
                                item.get("symptom"),
                                item.get("root_cause"),
                                item.get("resolution"),
                                " ".join(files),
                                " ".join(tags),
                                " ".join(failed),
                            )
                            if x
                        ),
                    }
                )
        except ValueError as exc:
            print(f"[workflow_learning] skipped corrupt bugs.json during recall: {exc}", file=sys.stderr)

    bug_dir = root / "artifacts" / "bug-reports"
    if bug_dir.is_dir() and not _is_junction_or_symlink(bug_dir):
        for md in sorted(bug_dir.rglob("*.md")):
            if md.name.lower() == "readme.md" or _is_junction_or_symlink(md):
                continue
            try:
                text = md.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            rel = md.relative_to(root).as_posix()
            title_m = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
            title = title_m.group(1).strip() if title_m else md.stem
            ref_files = sorted({m.group(1) for m in _PATH_REF_RE.finditer(text) if not m.group(1).startswith("artifacts/")})
            docs.append(
                {
                    "source": "bug_reports",
                    "kind": "bug_report",
                    "id": md.stem,
                    "title": title,
                    "status": "BUG_REPORT",
                    "root_cause": "",
                    "resolution": text[:300].strip(),
                    "failed_approaches": [],
                    "verify_cmd": "",
                    "tags": [],
                    "files": ref_files,
                    "stale_paths": _extract_stale_paths(root, ref_files),
                    "verified_useful_count": 0,
                    "occurrences": 1,
                    "path": rel,
                    "search_text": f"{title}\n{text}",
                }
            )

    pm_dir = root / "artifacts" / "project-memory"
    if pm_dir.is_dir() and not _is_junction_or_symlink(pm_dir):
        for md in sorted(pm_dir.rglob("*.md")):
            if md.name.lower() == "readme.md" or _is_junction_or_symlink(md):
                continue
            try:
                text = md.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            rel = md.relative_to(root).as_posix()
            sections = re.split(r"(?=^##\s+ADR-\d+\b)", text, flags=re.MULTILINE)
            for sec in sections:
                hdr = re.match(r"^##\s+(ADR-\d+):\s*(.+)$", sec.strip(), re.MULTILINE)
                if not hdr:
                    continue
                adr_id = hdr.group(1).upper()
                adr_title = hdr.group(2).strip()
                dec_m = re.search(r"^\s*-\s*\*\*Decision:\*\*\s*(.+)$", sec, re.MULTILINE)
                ctx_m = re.search(r"^\s*-\s*\*\*Context:\*\*\s*(.+)$", sec, re.MULTILINE)
                ref_files = sorted({m.group(1) for m in _PATH_REF_RE.finditer(sec) if not m.group(1).startswith("artifacts/")})
                docs.append(
                    {
                        "source": "project_memory",
                        "kind": "adr",
                        "id": adr_id,
                        "title": f"{adr_id}: {adr_title}",
                        "status": "ADR",
                        "root_cause": ctx_m.group(1).strip() if ctx_m else "",
                        "resolution": dec_m.group(1).strip() if dec_m else sec[:300].strip(),
                        "failed_approaches": [],
                        "verify_cmd": "",
                        "tags": ["adr"],
                        "files": ref_files,
                        "stale_paths": _extract_stale_paths(root, ref_files),
                        "verified_useful_count": 1,
                        "occurrences": 1,
                        "path": rel,
                        "search_text": sec,
                    }
                )

    return docs


def recall_knowledge(
    root: Path,
    query: Optional[str] = None,
    files: Optional[Sequence[str]] = None,
    tags: Optional[Sequence[str]] = None,
    limit: int = 5,
    include_retired: bool = False,
    exclude_ids: Optional[Union[Sequence[str], Set[str]]] = None,
    record_telemetry: bool = False,
) -> Dict[str, Any]:
    clean_query = (query or "").strip()
    norm_files = normalize_rel_paths(files) if files else []
    norm_tags = normalize_tags(tags) if tags else []
    if not clean_query and not norm_files and not norm_tags:
        raise ValueError("learn recall requires at least one of --query, --file, or --tags.")
    if limit < 1:
        raise ValueError("--limit must be >= 1.")

    docs = _collect_recall_documents(root, include_retired=include_retired)
    if exclude_ids:
        ex_cf = {str(x).casefold() for x in exclude_ids if str(x).strip()}
        docs = [d for d in docs if str(d.get("id") or "").casefold() not in ex_cf]
    query_tokens = _tokenize_search_text(clean_query)
    if norm_tags:
        query_tokens.extend(t for t in norm_tags if t not in query_tokens)

    tokenized_docs: List[List[str]] = [_tokenize_search_text(d["search_text"]) for d in docs]
    doc_count = len(docs)
    avgdl = (sum(len(t) for t in tokenized_docs) / doc_count) if doc_count else 1.0
    df: Dict[str, int] = {}
    for toks in tokenized_docs:
        for tok in set(toks):
            df[tok] = df.get(tok, 0) + 1

    k1 = 1.5
    b = 0.75
    scored: List[Tuple[float, Dict[str, Any]]] = []
    for idx, doc in enumerate(docs):
        toks = tokenized_docs[idx]
        tf: Dict[str, int] = {}
        for tok in toks:
            tf[tok] = tf.get(tok, 0) + 1
        dl = max(1, len(toks))

        bm25 = 0.0
        matched_tokens: List[str] = []
        for qt in set(query_tokens):
            freq = tf.get(qt, 0)
            if freq <= 0:
                continue
            matched_tokens.append(qt)
            idf = math.log(1.0 + (doc_count - df.get(qt, 0) + 0.5) / (df.get(qt, 0) + 0.5))
            bm25 += idf * (freq * (k1 + 1.0)) / (freq + k1 * (1.0 - b + b * dl / max(1.0, avgdl)))

        path_boost = 0.0
        matched_files: List[str] = []
        doc_files_low = [f.casefold() for f in doc.get("files", [])]
        doc_text_low = doc["search_text"].casefold()
        for qf in norm_files:
            qfl = qf.casefold()
            qbase = Path(qf).name.casefold()
            if any(dfp == qfl or dfp.endswith("/" + qbase) or Path(dfp).name == qbase for dfp in doc_files_low):
                path_boost += 4.0
                matched_files.append(qf)
            elif qfl in doc_text_low or (len(qbase) >= 5 and qbase in doc_text_low):
                path_boost += 2.0
                matched_files.append(qf)

        tag_boost = 0.0
        doc_tags = set(doc.get("tags", []))
        matched_tags = sorted(doc_tags.intersection(norm_tags))
        if matched_tags:
            tag_boost += 2.5 * len(matched_tags)

        relevance = bm25 + path_boost + tag_boost
        if relevance <= 0.0:
            continue

        prov_boost = 0.0
        if doc["status"] in ("PROMOTED", "VERIFIED_SOLUTION", "RESOLVED"):
            prov_boost += 1.0
        elif doc["status"] == "AUTO_LEARN_CANDIDATE":
            prov_boost += 0.4
        prov_boost += 0.35 * min(4, int(doc.get("verified_useful_count") or 0))
        if doc.get("failed_approaches"):
            prov_boost += 0.3
        if doc.get("stale_paths"):
            prov_boost -= 0.75

        total_score = round(max(0.01, relevance + prov_boost), 3)
        hit = {
            "score": total_score,
            "source": doc["source"],
            "kind": doc["kind"],
            "id": doc["id"],
            "title": doc["title"],
            "status": doc["status"],
            "root_cause": doc["root_cause"],
            "resolution": doc["resolution"],
            "failed_approaches": doc["failed_approaches"],
            "verify_cmd": doc["verify_cmd"],
            "files": doc["files"],
            "tags": doc["tags"],
            "stale_paths": doc["stale_paths"],
            "path": doc["path"],
            "matched_tokens": sorted(matched_tokens),
            "matched_files": matched_files,
            "matched_tags": matched_tags,
        }
        scored.append((total_score, hit))

    scored.sort(key=lambda pair: (-pair[0], str(pair[1]["source"]), str(pair[1]["id"])))
    hits = [pair[1] for pair in scored[:limit]]

    mem_path = learning_memory_path(root)
    if (
        record_telemetry
        and mem_path.is_file()
        and not _is_junction_or_symlink(mem_path)
        and not _is_junction_or_symlink(mem_path.parent)
    ):
        try:
            with _file_lock(mem_path.parent / ".learning_memory.lock"):
                store = load_learning_memory(mem_path)
                rt = store.setdefault("recall_telemetry", _default_recall_telemetry())
                rt["total_queries"] = int(rt.get("total_queries") or 0) + 1
                if hits:
                    rt["queries_with_hits"] = int(rt.get("queries_with_hits") or 0) + 1
                    rt["total_hits_returned"] = int(rt.get("total_hits_returned") or 0) + len(hits)
                rt["last_query_at"] = _format_rfc3339_utc(_utc_now())
                save_learning_memory(mem_path, store)
        except (OSError, ValueError, TimeoutError) as exc:
            print(f"[workflow_learning] recall telemetry update skipped: {exc}", file=sys.stderr)

    sources_scanned = {
        "learning_memory": sum(1 for d in docs if d["source"] == "learning_memory"),
        "solutions": sum(1 for d in docs if d["source"] == "solutions"),
        "bug_reports": sum(1 for d in docs if d["source"] in ("bug_ledger", "bug_reports")),
        "project_memory": sum(1 for d in docs if d["source"] == "project_memory"),
    }
    return {
        "action": "recall",
        "query": clean_query,
        "files": norm_files,
        "tags": norm_tags,
        "documents_indexed": doc_count,
        "sources_scanned": sources_scanned,
        "count": len(hits),
        "hits": hits,
    }


def collect_mine_records(
    root: Path,
    load_tasks_fn: Optional[Callable[[Path], Dict[str, Any]]] = None,
) -> List[Tuple[str, str, str]]:
    records: List[Tuple[str, str, str]] = []
    for sub in ("Conversations", "bug-reports", "solutions", "agent-confession", "reviews"):
        sub_dir = root / "artifacts" / sub
        if not sub_dir.is_dir() or _is_junction_or_symlink(sub_dir):
            continue
        readme = sub_dir / "README.md"
        if readme.is_file() and not _is_junction_or_symlink(readme):
            for raw_line in readme.read_text(encoding="utf-8", errors="replace").splitlines():
                m = re.match(r"^\s*-\s*(\d{4}-\d{2}-\d{2})\b(.*)$", raw_line)
                if m:
                    records.append((m.group(1), m.group(2).strip(), sub))
        if sub in ("solutions", "agent-confession", "reviews"):
            for md in sorted(sub_dir.rglob("*.md")):
                if md.name.lower() == "readme.md" or _is_junction_or_symlink(md):
                    continue
                try:
                    txt = md.read_text(encoding="utf-8", errors="replace")[:2000]
                except OSError:
                    continue
                dm = re.search(r"(\d{4}-\d{2}-\d{2})", md.as_posix())
                records.append((dm.group(1) if dm else "", txt, sub))

    tasks_path = root / ".agents" / "ck" / "tasks.json"
    if tasks_path.is_file() and not _is_junction_or_symlink(tasks_path):
        try:
            tdata = load_tasks_fn(tasks_path) if load_tasks_fn else json.loads(tasks_path.read_text(encoding="utf-8"))
            if isinstance(tdata, dict):
                for bucket in ("tasks", "archived_tasks"):
                    for item in tdata.get(bucket, []):
                        if not isinstance(item, dict):
                            continue
                        dt_raw = str(item.get("updated_at") or "")[:10]
                        date_str = dt_raw if re.fullmatch(r"\d{4}-\d{2}-\d{2}", dt_raw) else ""
                        text = " ".join(
                            str(item.get(k) or "") for k in ("title", "blocker", "next_step", "blueprint_ref")
                        ).strip()
                        if text:
                            records.append((date_str, text, "tasks"))
        except (ValueError, OSError, json.JSONDecodeError) as exc:
            print(f"[workflow_learning] skipped unreadable tasks.json during mine: {exc}", file=sys.stderr)

    bugs_path = bugs_store_path(root)
    if bugs_path.is_file() and not _is_junction_or_symlink(bugs_path):
        try:
            bstore = load_bugs_store(bugs_path)
            for item in bstore.get("bugs", {}).values():
                if not isinstance(item, dict):
                    continue
                dt_raw = str(item.get("updated_at") or item.get("created_at") or "")[:10]
                date_str = dt_raw if re.fullmatch(r"\d{4}-\d{2}-\d{2}", dt_raw) else ""
                text = " ".join(
                    [
                        str(item.get("title") or ""),
                        str(item.get("symptom") or ""),
                        str(item.get("root_cause") or ""),
                        " ".join(str(f) for f in (item.get("files") or [])),
                    ]
                ).strip()
                if text:
                    records.append((date_str, text, "bug_ledger"))
        except ValueError as exc:
            print(f"[workflow_learning] skipped corrupt bugs.json during mine: {exc}", file=sys.stderr)
    return records


def find_stale_knowledge_warnings(root: Path) -> List[str]:
    warnings: List[str] = []
    sol_dir = root / "artifacts" / "solutions"
    if sol_dir.is_dir() and not _is_junction_or_symlink(sol_dir):
        for md in sorted(sol_dir.rglob("*.md")):
            if md.name.lower() == "readme.md" or _is_junction_or_symlink(md):
                continue
            try:
                text = md.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            refs = sorted({m.group(1) for m in _PATH_REF_RE.finditer(text) if not m.group(1).startswith("artifacts/")})
            missing = _extract_stale_paths(root, refs)
            if missing:
                rel = md.relative_to(root).as_posix()
                warnings.append(
                    f"Stale knowledge in {rel}: referenced path(s) no longer exist: {', '.join(missing[:3])}"
                )

    mem_path = learning_memory_path(root)
    if (
        (mem_path.is_file() or mem_path.parent.is_dir())
        and not _is_junction_or_symlink(mem_path)
        and not _is_junction_or_symlink(mem_path.parent)
    ):
        try:
            store = load_learning_memory(mem_path)
            for bucket in ("errors", "corrections", "patterns"):
                for eid, item in sorted(store.get(bucket, {}).items()):
                    if not isinstance(item, dict):
                        continue
                    if str(item.get("status") or "") in ("RETIRED", "DISMISSED"):
                        continue
                    missing = _extract_stale_paths(root, item.get("files") or [])
                    if missing:
                        warnings.append(
                            f"Stale knowledge in learning_memory ({eid}): referenced path(s) no longer exist: "
                            f"{', '.join(missing[:3])} — run `learn verify-outcome --id {eid} --result obsolete` if outdated"
                        )
        except ValueError as exc:
            warnings.append(f"learning_memory.json unreadable during stale check: {exc}")
    return warnings


def summarize_learning_counts(root: Path) -> Dict[str, Any]:
    mem_path = learning_memory_path(root)
    summary: Dict[str, Any] = {
        "candidates": 0,
        "promoted": 0,
        "dismissed": 0,
        "retired": 0,
        "recurring_promotions": 0,
        "corrections_tracked": 0,
        "errors_tracked": 0,
        "patterns_tracked": 0,
        "user_profile_count": 0,
        "guardrail_blocks_total": 0,
        "guardrail_blocks": {},
        "recall_queries": 0,
        "recall_hits": 0,
        "recall_hit_rate": 0.0,
        "recurrence_rate": 0.0,
        "useful_rate": 0.0,
        "failed_approaches_tracked": 0,
    }
    if not mem_path.is_file() or _is_junction_or_symlink(mem_path):
        return summary
    try:
        store = load_learning_memory(mem_path)
    except ValueError:
        return summary
    corrections = store.get("corrections", {})
    errors = store.get("errors", {})
    patterns = store.get("patterns", {})
    user_profile = store.get("user_profile", {})
    guardrail_blocks = store.get("guardrail_blocks", {})
    rt = store.get("recall_telemetry") if isinstance(store.get("recall_telemetry"), dict) else {}

    summary["corrections_tracked"] = len(corrections)
    summary["errors_tracked"] = len(errors)
    summary["patterns_tracked"] = len(patterns)
    summary["user_profile_count"] = len(user_profile)

    block_counts: Dict[str, int] = {}
    for code, info in guardrail_blocks.items():
        if isinstance(info, dict):
            cnt = int(info.get("count") or 0)
            if cnt > 0:
                block_counts[str(code)] = cnt
    summary["guardrail_blocks"] = block_counts
    summary["guardrail_blocks_total"] = sum(block_counts.values())

    promoted_useful = 0
    promoted_recurred_any = 0
    failed_total = 0
    for bucket in (corrections, errors, patterns):
        for item in bucket.values():
            if not isinstance(item, dict):
                continue
            failed_total += len(item.get("failed_approaches") or [])
            st = str(item.get("status") or "").strip()
            if st == "AUTO_LEARN_CANDIDATE":
                summary["candidates"] += 1
            elif st == "PROMOTED":
                summary["promoted"] += 1
                rec = int(item.get("recurred_after_promotion") or 0)
                if rec >= 2:
                    summary["recurring_promotions"] += 1
                if rec > 0:
                    promoted_recurred_any += 1
                if int(item.get("verified_useful_count") or 0) > 0:
                    promoted_useful += 1
            elif st == "DISMISSED":
                summary["dismissed"] += 1
            elif st == "RETIRED":
                summary["retired"] += 1

    total_q = int(rt.get("total_queries") or 0)
    q_hits = int(rt.get("queries_with_hits") or 0)
    summary["recall_queries"] = total_q
    summary["recall_hits"] = int(rt.get("total_hits_returned") or 0)
    summary["recall_hit_rate"] = round(q_hits / total_q, 3) if total_q > 0 else 0.0
    if summary["promoted"] > 0:
        summary["recurrence_rate"] = round(promoted_recurred_any / summary["promoted"], 3)
        summary["useful_rate"] = round(promoted_useful / summary["promoted"], 3)
    summary["failed_approaches_tracked"] = failed_total
    return summary


def find_learning_entry(store: Dict[str, Any], raw_id: str) -> Tuple[str, str]:
    for kind, bucket_name in (("correction", "corrections"), ("error", "errors"), ("pattern", "patterns")):
        bucket = store[bucket_name]
        if raw_id in bucket:
            return kind, raw_id
        for key in bucket.keys():
            if key.casefold() == raw_id.casefold():
                return kind, key
    return "", ""


def _merge_list_unique(existing: List[str], additions: Sequence[str], max_len: int = 20) -> List[str]:
    merged = list(existing)
    seen = {x.casefold() for x in merged}
    for item in additions:
        cleaned = str(item or "").strip()
        if cleaned and cleaned.casefold() not in seen:
            seen.add(cleaned.casefold())
            merged.append(cleaned)
            if len(merged) >= max_len:
                break
    return merged


def _collect_failed_approaches(
    failed_approach: Optional[Union[str, Sequence[str]]] = None,
    failed_approaches: Optional[Sequence[str]] = None,
) -> List[str]:
    items: List[str] = []
    if failed_approaches:
        for raw in failed_approaches:
            cleaned = str(raw or "").strip()
            if cleaned:
                items.append(cleaned)
    if isinstance(failed_approach, str):
        cleaned = failed_approach.strip()
        if cleaned:
            items.append(cleaned)
    elif isinstance(failed_approach, (list, tuple)):
        for raw in failed_approach:
            cleaned = str(raw or "").strip()
            if cleaned:
                items.append(cleaned)
    return _merge_list_unique([], items, max_len=LEARNING_FAILED_APPROACHES_MAX)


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
    load_tasks_fn: Optional[Callable[[Path], Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Evolutionary Learning CLI (v1.2.0): record-error, record-correction, recall, mine, list, promote, dismiss, verify-outcome, profile, prune."""
    if action not in LEARNING_VALID_ACTIONS:
        raise ValueError(f"Unsupported learn action: {action}")
    root = (repo_root or Path(__file__).resolve().parents[2]).resolve()

    if action == "recall":
        result = recall_knowledge(
            root=root,
            query=query,
            files=files,
            tags=tags,
            limit=limit,
            include_retired=include_retired,
            record_telemetry=record_telemetry,
        )
        if json_output:
            _safe_print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            if not result["hits"]:
                _safe_print(
                    f"[Learn Recall] 0 hits across {result['documents_indexed']} indexed item(s)."
                )
            else:
                _safe_print(
                    f"[Learn Recall] Top {result['count']} hit(s) from {result['documents_indexed']} indexed item(s):"
                )
                for hit in result["hits"]:
                    stale_tag = f" [STALE: {', '.join(hit['stale_paths'])}]" if hit["stale_paths"] else ""
                    _safe_print(
                        f"  - [{hit['score']:.2f}] ({hit['source']}/{hit['kind']}) {hit['id']} [{hit['status']}]{stale_tag}: {hit['title']}"
                    )
                    if hit["root_cause"]:
                        _safe_print(f"      Root cause: {hit['root_cause']}")
                    if hit["resolution"]:
                        _safe_print(f"      Proven fix: {hit['resolution']}")
                    if hit["failed_approaches"]:
                        _safe_print(f"      Avoid (failed before): {'; '.join(hit['failed_approaches'])}")
                    if hit["verify_cmd"]:
                        _safe_print(f"      Verify: {hit['verify_cmd']}")
        return result

    mem_path = learning_memory_path(root)
    if _is_junction_or_symlink(mem_path) or _is_junction_or_symlink(mem_path.parent):
        raise ValueError(f"Refused to access learning memory through symlink/junction: {mem_path}")
    is_read_only = (
        action == "list"
        or (action == "profile" and (profile_op or "list").strip().lower() == "list")
        or (action == "prune" and not apply)
    )
    if is_read_only:
        return _run_learn_locked(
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
            root=root,
            mem_path=mem_path,
            now_utc=now_utc,
            load_tasks_fn=load_tasks_fn,
        )
    with _file_lock(mem_path.parent / ".learning_memory.lock"):
        return _run_learn_locked(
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
            root=root,
            mem_path=mem_path,
            now_utc=now_utc,
            load_tasks_fn=load_tasks_fn,
        )


def _run_learn_locked(
    *,
    action: str,
    error_type: Optional[str],
    context: Optional[str],
    resolution: Optional[str],
    root_cause: Optional[str],
    tags: Optional[Sequence[str]],
    files: Optional[Sequence[str]],
    failed_approach: Optional[Union[str, Sequence[str]]],
    failed_approaches: Optional[Sequence[str]],
    verify_cmd: Optional[str],
    severity: Optional[str],
    category: Optional[str],
    mistake: Optional[str],
    preferred: Optional[str],
    entry_id: Optional[str],
    target: Optional[str],
    outcome: Optional[str],
    profile_op: Optional[str],
    profile_key: Optional[str],
    profile_rule: Optional[str],
    note: Optional[str],
    min_count: int,
    candidates_only: bool,
    save_solution: bool,
    stale_days: int,
    apply: bool,
    force: bool,
    json_output: bool,
    quiet: bool,
    root: Path,
    mem_path: Path,
    now_utc: Optional[datetime],
    load_tasks_fn: Optional[Callable[[Path], Dict[str, Any]]],
) -> Dict[str, Any]:
    now = (now_utc or _utc_now()).astimezone(timezone.utc)
    now_iso = _format_rfc3339_utc(now)

    if action == "record-error":
        et = (error_type or "").strip()
        ctx = (context or "").strip()
        res = (resolution or "").strip()
        rc = (root_cause or "").strip()
        fa_list = _collect_failed_approaches(failed_approach, failed_approaches)
        vcmd = (verify_cmd or "").strip()
        sev = (severity or "").strip().lower()
        if not et or not ctx:
            raise ValueError("learn record-error requires non-empty --type and --context.")
        if sev and sev not in LEARNING_VALID_SEVERITIES:
            raise ValueError(f"Invalid --severity '{sev}'. Expected one of: {', '.join(LEARNING_VALID_SEVERITIES)}")
        norm_tags = normalize_tags(tags)
        norm_files = normalize_rel_paths(files)
        assert_no_secrets(et, ctx, res, rc, vcmd, sev, *fa_list, *norm_tags, *norm_files)

        store = load_learning_memory(mem_path)
        sig = compute_error_signature(et, ctx)
        legacy_sig = compute_legacy_signature(et, ctx)
        eid = f"ERR-{sig}"
        legacy_eid = f"ERR-{legacy_sig}"
        if eid in store["errors"]:
            existing = store["errors"][eid]
        elif legacy_eid in store["errors"]:
            eid = legacy_eid
            existing = store["errors"][legacy_eid]
        else:
            existing = None

        if isinstance(existing, dict):
            _upgrade_entry_v12(existing)
            existing["count"] = int(existing.get("count") or 0) + 1
            existing["last_seen"] = now_iso
            if res:
                existing["resolution"] = res
            if rc:
                existing["root_cause"] = rc
            if vcmd:
                existing["verify_cmd"] = vcmd
            if sev:
                existing["severity"] = sev
            if norm_tags:
                existing["tags"] = _merge_list_unique(existing["tags"], norm_tags)
            if norm_files:
                existing["files"] = _merge_list_unique(existing["files"], norm_files)
            if fa_list:
                existing["failed_approaches"] = _merge_list_unique(
                    existing["failed_approaches"], fa_list, max_len=LEARNING_FAILED_APPROACHES_MAX
                )
            prev_status = str(existing.get("status") or "OBSERVING")
            if prev_status == "PROMOTED" and not force:
                existing["status"] = "PROMOTED"
                existing["recurred_after_promotion"] = int(existing.get("recurred_after_promotion") or 0) + 1
            elif prev_status in ("DISMISSED", "RETIRED") and not force:
                existing["status"] = prev_status
            else:
                existing["status"] = "AUTO_LEARN_CANDIDATE" if existing["count"] >= 2 else "OBSERVING"
            entry = existing
        else:
            entry = {
                "id": eid,
                "signature": sig,
                "error_type": et,
                "context": ctx,
                "normalized_context": normalize_context_for_fingerprint(ctx),
                "root_cause": rc,
                "resolution": res,
                "tags": norm_tags,
                "files": norm_files,
                "failed_approaches": _merge_list_unique([], fa_list, max_len=LEARNING_FAILED_APPROACHES_MAX),
                "verify_cmd": vcmd,
                "severity": sev,
                "count": 1,
                "first_seen": now_iso,
                "last_seen": now_iso,
                "status": "OBSERVING",
                "promoted_to": "",
                "promoted_at": "",
                "recurred_after_promotion": 0,
                "verified_useful_count": 0,
                "last_verified_useful_at": "",
                "note": "",
            }
            store["errors"][eid] = entry
        save_learning_memory(mem_path, store)
        result: Dict[str, Any] = {"action": "record-error", "entry": entry}
        if not quiet:
            if json_output:
                _safe_print(json.dumps(result, indent=2, ensure_ascii=False))
            else:
                rec_suffix = (
                    f" recurred_after_promotion={entry.get('recurred_after_promotion', 0)}"
                    if entry.get("status") == "PROMOTED" and int(entry.get("recurred_after_promotion") or 0) > 0
                    else ""
                )
                _safe_print(
                    f"[Learn] {eid} ({entry['error_type']}) count={entry['count']} status={entry['status']}{rec_suffix}"
                )
        return result

    if action == "record-correction":
        cat = (category or "workflow").strip()
        mst = (mistake or "").strip()
        pref = (preferred or "").strip()
        rc = (root_cause or "").strip()
        fa_list = _collect_failed_approaches(failed_approach, failed_approaches)
        vcmd = (verify_cmd or "").strip()
        sev = (severity or "").strip().lower()
        if not mst or not pref:
            raise ValueError("learn record-correction requires non-empty --mistake and --preferred.")
        if sev and sev not in LEARNING_VALID_SEVERITIES:
            raise ValueError(f"Invalid --severity '{sev}'. Expected one of: {', '.join(LEARNING_VALID_SEVERITIES)}")
        norm_tags = normalize_tags(tags)
        norm_files = normalize_rel_paths(files)
        assert_no_secrets(cat, mst, pref, rc, vcmd, sev, *fa_list, *norm_tags, *norm_files)

        store = load_learning_memory(mem_path)
        sig = compute_error_signature(cat, mst)
        legacy_sig = compute_legacy_signature(cat, mst)
        cid = f"COR-{sig}"
        legacy_cid = f"COR-{legacy_sig}"
        if cid in store["corrections"]:
            existing = store["corrections"][cid]
        elif legacy_cid in store["corrections"]:
            cid = legacy_cid
            existing = store["corrections"][legacy_cid]
        else:
            existing = None

        if isinstance(existing, dict):
            _upgrade_entry_v12(existing)
            existing["count"] = int(existing.get("count") or 0) + 1
            existing["last_seen"] = now_iso
            existing["preferred"] = pref
            if rc:
                existing["root_cause"] = rc
            if vcmd:
                existing["verify_cmd"] = vcmd
            if sev:
                existing["severity"] = sev
            if norm_tags:
                existing["tags"] = _merge_list_unique(existing["tags"], norm_tags)
            if norm_files:
                existing["files"] = _merge_list_unique(existing["files"], norm_files)
            if fa_list:
                existing["failed_approaches"] = _merge_list_unique(
                    existing["failed_approaches"], fa_list, max_len=LEARNING_FAILED_APPROACHES_MAX
                )
            prev_status = str(existing.get("status") or "OBSERVING")
            if prev_status == "PROMOTED" and not force:
                existing["status"] = "PROMOTED"
                existing["recurred_after_promotion"] = int(existing.get("recurred_after_promotion") or 0) + 1
            elif prev_status in ("DISMISSED", "RETIRED") and not force:
                existing["status"] = prev_status
            else:
                existing["status"] = "AUTO_LEARN_CANDIDATE" if existing["count"] >= 2 else "OBSERVING"
            entry = existing
        else:
            entry = {
                "id": cid,
                "signature": sig,
                "category": cat,
                "mistake": mst,
                "preferred": pref,
                "root_cause": rc,
                "tags": norm_tags,
                "files": norm_files,
                "failed_approaches": _merge_list_unique([], fa_list, max_len=LEARNING_FAILED_APPROACHES_MAX),
                "verify_cmd": vcmd,
                "severity": sev,
                "count": 1,
                "first_seen": now_iso,
                "last_seen": now_iso,
                "status": "OBSERVING",
                "promoted_to": "",
                "promoted_at": "",
                "recurred_after_promotion": 0,
                "verified_useful_count": 0,
                "last_verified_useful_at": "",
                "note": "",
            }
            store["corrections"][cid] = entry
        save_learning_memory(mem_path, store)
        result = {"action": "record-correction", "entry": entry}
        if json_output:
            _safe_print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            _safe_print(
                f"[Learn Correction] {cid} ({entry['category']}) count={entry['count']} status={entry['status']}"
            )
        return result

    if action == "mine":
        if min_count < 1:
            raise ValueError("--min-count must be >= 1.")
        store = load_learning_memory(mem_path)
        records = collect_mine_records(root, load_tasks_fn=load_tasks_fn)
        mined_list: List[Dict[str, Any]] = []

        def _upsert_pattern(
            pat_id: str,
            label: str,
            count: int,
            latest_date: str,
            rec_tier: str,
            proposal: str,
            pat_files: Optional[List[str]] = None,
        ) -> Dict[str, Any]:
            existing = store["patterns"].get(pat_id)
            prev_status = str(existing.get("status") or "") if isinstance(existing, dict) else ""
            if prev_status in ("PROMOTED", "DISMISSED", "RETIRED") and not force:
                status = prev_status
                promoted_to = str(existing.get("promoted_to") or "")
                promoted_at = str(existing.get("promoted_at") or "")
                prev_note = str(existing.get("note") or "")
            else:
                status = "AUTO_LEARN_CANDIDATE" if count >= min_count else "OBSERVING"
                promoted_to = ""
                promoted_at = ""
                prev_note = str(existing.get("note") or "") if isinstance(existing, dict) else ""
            entry = {
                "id": pat_id,
                "label": label,
                "count": count,
                "latest_date": latest_date,
                "recommended_tier": rec_tier,
                "proposal": proposal,
                "root_cause": str(existing.get("root_cause") or "") if isinstance(existing, dict) else "",
                "tags": list(existing.get("tags") or []) if isinstance(existing, dict) else [],
                "files": pat_files if pat_files is not None else (list(existing.get("files") or []) if isinstance(existing, dict) else []),
                "failed_approaches": list(existing.get("failed_approaches") or []) if isinstance(existing, dict) else [],
                "verify_cmd": str(existing.get("verify_cmd") or "") if isinstance(existing, dict) else "",
                "severity": str(existing.get("severity") or "") if isinstance(existing, dict) else "",
                "status": status,
                "promoted_to": promoted_to,
                "promoted_at": promoted_at,
                "recurred_after_promotion": int(existing.get("recurred_after_promotion") or 0) if isinstance(existing, dict) else 0,
                "verified_useful_count": int(existing.get("verified_useful_count") or 0) if isinstance(existing, dict) else 0,
                "last_verified_useful_at": str(existing.get("last_verified_useful_at") or "") if isinstance(existing, dict) else "",
                "note": prev_note,
                "updated_at": now_iso,
            }
            store["patterns"][pat_id] = entry
            return entry

        for pat_id, label, regex, rec_tier, proposal in LEARNING_MINE_RULES:
            matches = [d for d, txt, _src in records if regex.search(txt)]
            if not matches:
                continue
            dated = [d for d in matches if d]
            latest_date = max(dated) if dated else now.strftime("%Y-%m-%d")
            mined_list.append(_upsert_pattern(pat_id, label, len(matches), latest_date, rec_tier, proposal))

        for code, info in sorted(store.get("guardrail_blocks", {}).items()):
            if not isinstance(info, dict):
                continue
            cnt = int(info.get("count") or 0)
            if cnt < min_count:
                continue
            pat_id = f"PAT-guardrail-{_sanitize_slug(code)}"
            last_dt = str(info.get("last_seen") or "")[:10] or now.strftime("%Y-%m-%d")
            mined_list.append(
                _upsert_pattern(
                    pat_id,
                    f"Recurring guardrail block: {code}",
                    cnt,
                    last_dt,
                    "rule",
                    f"Clarify pre-command workflow steps so agents avoid triggering '{code}' guardrails.",
                )
            )

        hotspot_counts: Dict[str, List[str]] = {}
        for rec_date, txt, src in records:
            if src not in ("bug-reports", "bug_ledger", "agent-confession", "reviews", "solutions"):
                continue
            found_mods = {
                m.group(1).strip("./")
                for m in _MODULE_MENTION_RE.finditer(txt)
                if not m.group(1).lower().startswith(("readme.", "context.", "learning_memory."))
            }
            for mod in found_mods:
                hotspot_counts.setdefault(mod, []).append(rec_date)
        for mod, dates in sorted(hotspot_counts.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            if len(dates) < min_count:
                continue
            pat_id = f"PAT-module-{_sanitize_slug(mod)}"
            dated = [d for d in dates if d]
            latest_date = max(dated) if dated else now.strftime("%Y-%m-%d")
            mined_list.append(
                _upsert_pattern(
                    pat_id,
                    f"Recurring issue hotspot in module {mod}",
                    len(dates),
                    latest_date,
                    "test",
                    f"Add targeted regression tests and contract checks around {mod}.",
                    pat_files=[mod] if (root / mod).exists() else [],
                )
            )

        mined_list.sort(key=lambda x: (-int(x["count"]), str(x["id"])))
        save_learning_memory(mem_path, store)
        candidates = [p for p in mined_list if p["status"] == "AUTO_LEARN_CANDIDATE"]
        result = {
            "action": "mine",
            "records_scanned": len(records),
            "min_count": min_count,
            "patterns": mined_list,
            "candidates": len(candidates),
        }
        if json_output:
            _safe_print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            _safe_print(
                f"[Learn Mine] Scanned {len(records)} records -> {len(mined_list)} patterns ({len(candidates)} candidates)"
            )
            for item in mined_list:
                _safe_print(
                    f"  - {item['id']} [{item['status']}] count={item['count']} tier={item['recommended_tier']} | {item['label']}"
                )
        return result

    if action == "list":
        store = load_learning_memory(mem_path)
        kind_order = {"correction": 0, "error": 1, "pattern": 2}
        items: List[Dict[str, Any]] = []
        for kind, bucket in (
            ("correction", store["corrections"]),
            ("error", store["errors"]),
            ("pattern", store["patterns"]),
        ):
            for item in bucket.values():
                if not isinstance(item, dict):
                    continue
                is_promoted_recurring = (
                    item.get("status") == "PROMOTED"
                    and int(item.get("recurred_after_promotion") or 0) >= 2
                )
                if candidates_only and item.get("status") != "AUTO_LEARN_CANDIDATE" and not is_promoted_recurring:
                    continue
                row = dict(item)
                row["kind"] = kind
                if is_promoted_recurring:
                    row["promoted_recurring"] = True
                items.append(row)
        items.sort(key=lambda x: (kind_order.get(x["kind"], 9), -int(x.get("count") or 0), str(x.get("id") or "")))
        result = {
            "action": "list",
            "candidates_only": candidates_only,
            "count": len(items),
            "items": items,
            "user_profile": store.get("user_profile", {}),
            "guardrail_blocks": store.get("guardrail_blocks", {}),
            "recall_telemetry": store.get("recall_telemetry", _default_recall_telemetry()),
        }
        if json_output:
            _safe_print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            if not items:
                _safe_print("[Learn] No matching learning memory entries.")
            else:
                _safe_print(f"[Learn] {len(items)} entry(s):")
                for item in items:
                    title = (
                        f"{item.get('category')}: {item.get('mistake')}"
                        if item["kind"] == "correction"
                        else (item.get("error_type") or item.get("label") or item.get("id"))
                    )
                    rec = int(item.get("recurred_after_promotion") or 0)
                    rec_tag = (
                        f" [PROMOTED_RECURRING x{rec}]"
                        if item.get("status") == "PROMOTED" and rec >= 2
                        else (f" [RECURRED x{rec}]" if item.get("status") == "PROMOTED" and rec > 0 else "")
                    )
                    _safe_print(
                        f"  - {item['id']} ({item['kind']}) [{item.get('status')}]{rec_tag} count={item.get('count', 0)} | {title}"
                    )
            if not candidates_only:
                prof = store.get("user_profile", {})
                blocks = store.get("guardrail_blocks", {})
                if prof:
                    _safe_print(f"  User profile preferences: {len(prof)}/{LEARNING_PROFILE_MAX_ITEMS}")
                if blocks:
                    block_summary = ", ".join(
                        f"{k}={int(v.get('count') or 0)}"
                        for k, v in sorted(blocks.items(), key=lambda kv: -int((kv[1] or {}).get("count") or 0))
                        if isinstance(v, dict)
                    )
                    if block_summary:
                        _safe_print(f"  Guardrail blocks: {block_summary}")
        return result

    if action in ("promote", "dismiss"):
        eid_raw = (entry_id or "").strip()
        if not eid_raw:
            raise ValueError(f"learn {action} requires --id.")
        clean_note = (note or "").strip()
        assert_no_secrets(clean_note)
        store = load_learning_memory(mem_path)
        found_kind, found_key = find_learning_entry(store, eid_raw)
        if not found_key:
            raise ValueError(f"Learning memory entry not found: {eid_raw}")
        bucket_map = {"correction": "corrections", "error": "errors", "pattern": "patterns"}
        entry = store[bucket_map[found_kind]][found_key]

        solution_rel: Optional[str] = None
        if action == "promote":
            tgt = (target or "").strip().lower()
            if tgt not in LEARNING_VALID_TARGETS:
                raise ValueError(f"learn promote requires --target in {LEARNING_VALID_TARGETS}.")
            entry["status"] = "PROMOTED"
            entry["promoted_to"] = tgt
            entry["promoted_at"] = now_iso
            entry["recurred_after_promotion"] = 0
            entry.setdefault("verified_useful_count", 0)
            entry.setdefault("last_verified_useful_at", "")
            if clean_note:
                entry["note"] = clean_note
            if save_solution:
                sol_path = _save_promoted_solution(root, found_kind, entry, tgt, clean_note)
                solution_rel = sol_path.relative_to(root).as_posix()
        else:
            entry["status"] = "DISMISSED"
            if clean_note:
                entry["note"] = clean_note

        save_learning_memory(mem_path, store)
        result = {"action": action, "kind": found_kind, "entry": entry}
        if solution_rel:
            result["solution_file"] = solution_rel
        if json_output:
            _safe_print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            suffix = f" | solution={solution_rel}" if solution_rel else ""
            _safe_print(f"[Learn {action.title()}] {found_key} -> {entry['status']}{suffix}")
        return result

    if action == "verify-outcome":
        eid_raw = (entry_id or "").strip()
        res_val = (outcome or "").strip().lower()
        if not eid_raw:
            raise ValueError("learn verify-outcome requires --id.")
        if res_val not in LEARNING_VALID_OUTCOMES:
            raise ValueError(f"learn verify-outcome requires --result in {LEARNING_VALID_OUTCOMES}.")
        clean_note = (note or "").strip()
        assert_no_secrets(clean_note)
        store = load_learning_memory(mem_path)
        found_kind, found_key = find_learning_entry(store, eid_raw)
        if not found_key:
            raise ValueError(f"Learning memory entry not found: {eid_raw}")
        bucket_map = {"correction": "corrections", "error": "errors", "pattern": "patterns"}
        entry = store[bucket_map[found_kind]][found_key]
        if res_val == "effective":
            entry["verified_useful_count"] = int(entry.get("verified_useful_count") or 0) + 1
            entry["last_verified_useful_at"] = now_iso
        elif res_val == "recurred":
            if str(entry.get("status") or "") != "PROMOTED":
                raise ValueError(
                    f"Cannot record 'recurred' outcome for {found_key} with status='{entry.get('status')}' (must be PROMOTED)."
                )
            entry["recurred_after_promotion"] = int(entry.get("recurred_after_promotion") or 0) + 1
            if found_kind == "pattern":
                entry["updated_at"] = now_iso
            else:
                entry["last_seen"] = now_iso
        elif res_val == "obsolete":
            entry["status"] = "RETIRED"
            entry["retired_at"] = now_iso
        if clean_note:
            entry["note"] = clean_note
        save_learning_memory(mem_path, store)
        result = {"action": "verify-outcome", "kind": found_kind, "outcome": res_val, "entry": entry}
        if json_output:
            _safe_print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            _safe_print(
                f"[Learn Outcome] {found_key} result={res_val} status={entry.get('status')} "
                f"(useful={entry.get('verified_useful_count', 0)}, recurred={entry.get('recurred_after_promotion', 0)})"
            )
        return result

    if action == "profile":
        op = (profile_op or "list").strip().lower()
        if op not in LEARNING_PROFILE_OPS:
            raise ValueError(f"learn profile requires --op in {LEARNING_PROFILE_OPS}.")
        store = load_learning_memory(mem_path)
        prof = store["user_profile"]
        if op == "list":
            ordered = [prof[k] for k in sorted(prof.keys()) if isinstance(prof[k], dict)]
            result = {"action": "profile", "op": "list", "count": len(ordered), "preferences": ordered}
            if json_output:
                _safe_print(json.dumps(result, indent=2, ensure_ascii=False))
            else:
                if not ordered:
                    _safe_print("[Learn Profile] No user working preferences saved.")
                else:
                    _safe_print(f"[Learn Profile] {len(ordered)}/{LEARNING_PROFILE_MAX_ITEMS} preference(s):")
                    for p in ordered:
                        _safe_print(f"  - {p['key']}: {p['rule']}")
            return result

        raw_key = (profile_key or "").strip()
        clean_key = re.sub(r"[^a-zA-Z0-9._-]+", "-", raw_key).strip("-").lower()
        if not clean_key:
            raise ValueError(f"learn profile --op {op} requires a valid --key.")
        if op == "set":
            rule_text = (profile_rule or "").strip()
            if not rule_text:
                raise ValueError("learn profile --op set requires non-empty --rule.")
            assert_no_secrets(clean_key, rule_text)
            if clean_key not in prof and len(prof) >= LEARNING_PROFILE_MAX_ITEMS:
                raise ValueError(
                    f"User profile limit reached (max {LEARNING_PROFILE_MAX_ITEMS} preferences). Remove an existing key first."
                )
            pref_entry = {"key": clean_key, "rule": rule_text, "updated_at": now_iso}
            prof[clean_key] = pref_entry
            save_learning_memory(mem_path, store)
            result = {"action": "profile", "op": "set", "preference": pref_entry, "count": len(prof)}
            if json_output:
                _safe_print(json.dumps(result, indent=2, ensure_ascii=False))
            else:
                _safe_print(f"[Learn Profile] Saved {clean_key} ({len(prof)}/{LEARNING_PROFILE_MAX_ITEMS})")
            return result

        if clean_key not in prof:
            raise ValueError(f"User profile preference not found: {clean_key}")
        removed = prof.pop(clean_key)
        save_learning_memory(mem_path, store)
        result = {"action": "profile", "op": "remove", "removed": removed, "count": len(prof)}
        if json_output:
            _safe_print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            _safe_print(f"[Learn Profile] Removed {clean_key} ({len(prof)}/{LEARNING_PROFILE_MAX_ITEMS})")
        return result

    if action == "prune":
        if stale_days < 1:
            raise ValueError("--stale-days must be >= 1.")
        store = load_learning_memory(mem_path)
        cutoff = now - timedelta(days=stale_days)
        stale_corrections: List[str] = []
        stale_errors: List[str] = []
        stale_patterns: List[str] = []
        for cid, item in list(store["corrections"].items()):
            if not isinstance(item, dict) or item.get("status") != "OBSERVING":
                continue
            ts = _parse_iso_timestamp(str(item.get("last_seen") or item.get("first_seen") or ""))
            if ts and ts < cutoff:
                stale_corrections.append(cid)
        for eid, item in list(store["errors"].items()):
            if not isinstance(item, dict) or item.get("status") != "OBSERVING":
                continue
            ts = _parse_iso_timestamp(str(item.get("last_seen") or item.get("first_seen") or ""))
            if ts and ts < cutoff:
                stale_errors.append(eid)
        for pid, item in list(store["patterns"].items()):
            if not isinstance(item, dict) or item.get("status") != "OBSERVING":
                continue
            ts = _parse_iso_timestamp(str(item.get("latest_date") or item.get("updated_at") or ""))
            if ts and ts < cutoff:
                stale_patterns.append(pid)

        if apply and (stale_corrections or stale_errors or stale_patterns):
            for cid in stale_corrections:
                store["corrections"].pop(cid, None)
            for eid in stale_errors:
                store["errors"].pop(eid, None)
            for pid in stale_patterns:
                store["patterns"].pop(pid, None)
            save_learning_memory(mem_path, store)

        result = {
            "action": "prune",
            "mode": "apply" if apply else "dry-run",
            "stale_days": stale_days,
            "pruned_corrections": stale_corrections,
            "pruned_errors": stale_errors,
            "pruned_patterns": stale_patterns,
            "total": len(stale_corrections) + len(stale_errors) + len(stale_patterns),
        }
        if json_output:
            _safe_print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            tag = "APPLIED" if apply else "DRY-RUN"
            _safe_print(
                f"[Learn Prune {tag}] stale>{stale_days}d OBSERVING entries: {result['total']} "
                f"(corrections={len(stale_corrections)}, errors={len(stale_errors)}, patterns={len(stale_patterns)})"
            )
        return result

    raise ValueError(f"Unhandled learn action: {action}")


def load_bugs_store(path: Path) -> Dict[str, Any]:
    if _is_junction_or_symlink(path) or _is_junction_or_symlink(path.parent):
        raise ValueError(f"Refused to read bug ledger through symlink/junction: {path}")
    if not path.exists():
        return {
            "schema_version": BUG_LEDGER_SCHEMA_VERSION,
            "updated_at": _format_rfc3339_utc(_utc_now()),
            "next_seq": 1,
            "bugs": {},
        }
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Corrupted bug ledger ({path}): {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("bugs"), dict):
        raise ValueError(f"Invalid bug ledger schema in {path}: expected object with 'bugs'.")
    data.setdefault("schema_version", BUG_LEDGER_SCHEMA_VERSION)
    if not isinstance(data.get("next_seq"), int) or data["next_seq"] < 1:
        max_num = 0
        for bid in data["bugs"].keys():
            m = re.fullmatch(r"BUG-(\d+)", str(bid), re.IGNORECASE)
            if m:
                max_num = max(max_num, int(m.group(1)))
        data["next_seq"] = max_num + 1
    return data


def save_bugs_store(path: Path, store: Dict[str, Any]) -> None:
    if _is_junction_or_symlink(path) or _is_junction_or_symlink(path.parent):
        raise ValueError(f"Refused to write bug ledger through symlink/junction: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    store["schema_version"] = BUG_LEDGER_SCHEMA_VERSION
    store["updated_at"] = _format_rfc3339_utc(_utc_now())
    _atomic_write_text(path, json.dumps(store, indent=2, ensure_ascii=False) + "\n")


def _sync_bug_entry_to_readme(root: Path, entry: Dict[str, Any]) -> Path:
    bug_dir = root / "artifacts" / "bug-reports"
    bug_readme = bug_dir / "README.md"
    if _is_junction_or_symlink(bug_dir) or _is_junction_or_symlink(bug_readme):
        raise ValueError(f"Refused to sync bug README through symlink/junction: {bug_readme}")
    bug_dir.mkdir(parents=True, exist_ok=True)
    bid = str(entry["id"])
    created_date = str(entry.get("created_at") or "")[:10] or _utc_now().strftime("%Y-%m-%d")
    severity = str(entry.get("severity") or "major").upper()
    status_raw = str(entry.get("status") or "open").lower()
    status = status_raw.upper()
    emoji_map = {
        "open": "🔴",
        "in_progress": "🟡",
        "resolved": "✅",
        "wontfix": "⚪",
    }
    emoji = emoji_map.get(status_raw, "⚪")
    title = re.sub(r"[\r\n]+", " ", str(entry.get("title") or bid)).strip()
    rc = re.sub(r"[\r\n]+", " ", str(entry.get("root_cause") or "")).strip()
    vcmd = re.sub(r"[\r\n]+", " ", str(entry.get("verify_cmd") or "")).strip()
    suffix_parts = []
    if rc:
        suffix_parts.append(f"Root cause: {rc}")
    if vcmd:
        suffix_parts.append(f"Verify: `{vcmd}`")
    extra = f" — {' | '.join(suffix_parts)}" if suffix_parts else ""
    bullet = f"- {created_date} — {emoji} `{bid}` [{severity}] [{status}] {title}{extra}"

    if bug_readme.is_file():
        lines = bug_readme.read_text(encoding="utf-8", errors="replace").splitlines()
    else:
        lines = ["# Bug Reports Ledger", ""]

    bid_pat = re.compile(rf"`{re.escape(bid)}`|\b{re.escape(bid)}\b")
    replaced = False
    for idx, ln in enumerate(lines):
        if ln.lstrip().startswith("-") and bid_pat.search(ln):
            lines[idx] = bullet
            replaced = True
            break
    if replaced:
        _atomic_write_text(bug_readme, "\n".join(lines).rstrip() + "\n")
    else:
        _insert_readme_bullet(bug_readme, bullet, default_heading="# Bug Reports Ledger")
    _ensure_category_linked_in_artifacts_readme(
        root, "bug-reports", "Tracked defects, causal-chain RCA, and resolution verification"
    )
    return bug_readme


def summarize_bug_ledger(root: Path, now_utc: Optional[datetime] = None) -> Dict[str, Any]:
    path = bugs_store_path(root)
    summary: Dict[str, Any] = {
        "total": 0,
        "open": 0,
        "in_progress": 0,
        "resolved": 0,
        "wontfix": 0,
        "open_by_severity": {"critical": 0, "major": 0, "minor": 0},
        "stale_gt_3d": 0,
        "overdue_gt_7d": 0,
    }
    if not path.is_file() or _is_junction_or_symlink(path):
        return summary
    try:
        store = load_bugs_store(path)
    except ValueError:
        return summary
    now = (now_utc or _utc_now()).astimezone(timezone.utc)
    for item in store.get("bugs", {}).values():
        if not isinstance(item, dict):
            continue
        summary["total"] += 1
        st = str(item.get("status") or "open").lower()
        if st in summary:
            summary[st] += 1
        if st in ("open", "in_progress"):
            sev = str(item.get("severity") or "major").lower()
            if sev in summary["open_by_severity"]:
                summary["open_by_severity"][sev] += 1
            created_ts = _parse_iso_timestamp(str(item.get("created_at") or ""))
            if created_ts is not None:
                age_days = (now.date() - created_ts.date()).days
                if age_days > 3:
                    summary["stale_gt_3d"] += 1
                if age_days > 7:
                    summary["overdue_gt_7d"] += 1
    return summary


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
    """Structured Bug Ledger CLI (.agents/ck/bugs.json + artifacts/bug-reports/README.md sync)."""
    if action not in BUG_VALID_ACTIONS:
        raise ValueError(f"Unsupported bug action: {action}")
    root = (repo_root or Path(__file__).resolve().parents[2]).resolve()
    bpath = bugs_store_path(root)
    if _is_junction_or_symlink(bpath) or _is_junction_or_symlink(bpath.parent):
        raise ValueError(f"Refused to access bug ledger through symlink/junction: {bpath}")
    now = (now_utc or _utc_now()).astimezone(timezone.utc)
    now_iso = _format_rfc3339_utc(now)

    if action == "list":
        store = load_bugs_store(bpath)
        filter_status = (status or "").strip().lower()
        filter_sev = (severity or "").strip().lower()
        if filter_status and filter_status not in BUG_VALID_STATUSES:
            raise ValueError(f"Invalid --status '{filter_status}'.")
        if filter_sev and filter_sev not in BUG_VALID_SEVERITIES:
            raise ValueError(f"Invalid --severity '{filter_sev}'.")
        items = []
        for item in store["bugs"].values():
            if not isinstance(item, dict):
                continue
            if filter_status and str(item.get("status") or "").lower() != filter_status:
                continue
            if filter_sev and str(item.get("severity") or "").lower() != filter_sev:
                continue
            items.append(item)
        items.sort(
            key=lambda x: (
                BUG_STATUS_RANK.get(str(x.get("status") or "open").lower(), 9),
                BUG_SEVERITY_RANK.get(str(x.get("severity") or "minor").lower(), 9),
                str(x.get("id") or ""),
            )
        )
        result = {"action": "list", "count": len(items), "bugs": items}
        if json_output:
            _safe_print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            if not items:
                _safe_print("[Bug] No matching bugs.")
            else:
                _safe_print(f"[Bug] {len(items)} bug(s):")
                for b in items:
                    _safe_print(
                        f"  - {b['id']} [{str(b.get('severity', '')).upper()}] [{str(b.get('status', '')).upper()}] {b.get('title')}"
                    )
        return result

    if action == "summary":
        summ = summarize_bug_ledger(root, now_utc=now)
        result = {"action": "summary", "summary": summ}
        if json_output:
            _safe_print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            sev_map = summ["open_by_severity"]
            _safe_print(
                f"[Bug Summary] open={summ['open'] + summ['in_progress']} "
                f"(critical={sev_map['critical']}, major={sev_map['major']}, minor={sev_map['minor']}) | "
                f"resolved={summ['resolved']} | stale>3d={summ['stale_gt_3d']} | overdue>7d={summ['overdue_gt_7d']}"
            )
        return result

    with _file_lock(bpath.parent / ".bugs.lock"):
        store = load_bugs_store(bpath)

        if action == "add":
            clean_title = (title or "").strip()
            sev = (severity or "major").strip().lower()
            clean_sym = (symptom or "").strip()
            clean_rc = (root_cause or "").strip()
            clean_vcmd = (verify_cmd or "").strip()
            fa_list = _collect_failed_approaches(failed_approach)
            if not clean_title:
                raise ValueError("bug add requires non-empty --title.")
            if sev not in BUG_VALID_SEVERITIES:
                raise ValueError(f"Invalid --severity '{sev}'. Expected one of: {', '.join(BUG_VALID_SEVERITIES)}")
            norm_files = normalize_rel_paths(files)
            norm_tags = normalize_tags(tags)
            assert_no_secrets(clean_title, clean_sym, clean_rc, clean_vcmd, *fa_list, *norm_files, *norm_tags)

            seq = int(store.get("next_seq") or 1)
            bid = f"BUG-{seq:03d}"
            while bid in store["bugs"]:
                seq += 1
                bid = f"BUG-{seq:03d}"
            store["next_seq"] = seq + 1
            entry = {
                "id": bid,
                "title": clean_title,
                "severity": sev,
                "status": "open",
                "symptom": clean_sym,
                "root_cause": clean_rc,
                "resolution": "",
                "verify_cmd": clean_vcmd,
                "files": norm_files,
                "tags": norm_tags,
                "failed_approaches": fa_list,
                "created_at": now_iso,
                "updated_at": now_iso,
                "closed_at": "",
                "learning_id": "",
            }
            store["bugs"][bid] = entry
            save_bugs_store(bpath, store)
            _sync_bug_entry_to_readme(root, entry)
            result: Dict[str, Any] = {"action": "add", "bug": entry}
            if json_output:
                _safe_print(json.dumps(result, indent=2, ensure_ascii=False))
            else:
                _safe_print(f"[Bug] Added {bid} [{sev.upper()}] {clean_title}")
            return result

        raw_bid = (bug_id or "").strip().upper()
        if not raw_bid or raw_bid not in store["bugs"]:
            raise ValueError(f"Bug entry not found: {bug_id!r}")
        entry = store["bugs"][raw_bid]

        if action == "update":
            new_status = (status or "").strip().lower()
            new_sev = (severity or "").strip().lower()
            if new_status:
                if new_status not in BUG_VALID_STATUSES:
                    raise ValueError(f"Invalid --status '{new_status}'.")
                if new_status == "resolved":
                    raise ValueError("Use `bug close` to mark a bug resolved so root-cause and verification gates run.")
                entry["status"] = new_status
            if new_sev:
                if new_sev not in BUG_VALID_SEVERITIES:
                    raise ValueError(f"Invalid --severity '{new_sev}'.")
                entry["severity"] = new_sev
            clean_rc = (root_cause or "").strip()
            clean_sym = (symptom or "").strip()
            clean_res = (resolution or "").strip()
            clean_vcmd = (verify_cmd or "").strip()
            fa_list = _collect_failed_approaches(failed_approach)
            norm_files = normalize_rel_paths(files) if files else []
            norm_tags = normalize_tags(tags) if tags else []
            assert_no_secrets(clean_rc, clean_sym, clean_res, clean_vcmd, *fa_list, *norm_files, *norm_tags)
            if clean_rc:
                entry["root_cause"] = clean_rc
            if clean_sym:
                entry["symptom"] = clean_sym
            if clean_res:
                entry["resolution"] = clean_res
            if clean_vcmd:
                entry["verify_cmd"] = clean_vcmd
            if fa_list:
                entry["failed_approaches"] = _merge_list_unique(
                    entry.get("failed_approaches") or [], fa_list, max_len=LEARNING_FAILED_APPROACHES_MAX
                )
            if norm_files:
                entry["files"] = _merge_list_unique(entry.get("files") or [], norm_files)
            if norm_tags:
                entry["tags"] = _merge_list_unique(entry.get("tags") or [], norm_tags)
            entry["updated_at"] = now_iso
            save_bugs_store(bpath, store)
            _sync_bug_entry_to_readme(root, entry)
            result = {"action": "update", "bug": entry}
            if json_output:
                _safe_print(json.dumps(result, indent=2, ensure_ascii=False))
            else:
                _safe_print(f"[Bug] Updated {raw_bid} [{entry['severity'].upper()}] [{entry['status'].upper()}]")
            return result

        if action == "close":
            clean_rc = (root_cause or entry.get("root_cause") or "").strip()
            clean_vcmd = (verify_cmd or entry.get("verify_cmd") or "").strip()
            clean_res = (resolution or entry.get("resolution") or "").strip()
            fa_list = _collect_failed_approaches(failed_approach)
            assert_no_secrets(clean_rc, clean_vcmd, clean_res, *fa_list)
            sev = str(entry.get("severity") or "major").lower()
            if sev in ("critical", "major"):
                missing_fields = []
                if not clean_rc:
                    missing_fields.append("--root-cause")
                if not clean_vcmd:
                    missing_fields.append("--verify-cmd")
                if missing_fields:
                    raise ValueError(
                        f"Refused to close {sev.upper()} bug {raw_bid} without {', '.join(missing_fields)}."
                    )
            entry["root_cause"] = clean_rc
            entry["verify_cmd"] = clean_vcmd
            if clean_res:
                entry["resolution"] = clean_res
            if fa_list:
                entry["failed_approaches"] = _merge_list_unique(
                    entry.get("failed_approaches") or [], fa_list, max_len=LEARNING_FAILED_APPROACHES_MAX
                )
            entry["status"] = "resolved"
            entry["closed_at"] = now_iso
            entry["updated_at"] = now_iso

            learning_entry_id = ""
            if record_learning:
                lrn_res = run_learn(
                    action="record-error",
                    error_type=f"Bug:{entry['title'][:60]}",
                    context=entry.get("symptom") or entry["title"],
                    root_cause=clean_rc,
                    resolution=clean_res or clean_rc,
                    verify_cmd=clean_vcmd,
                    severity=sev,
                    files=entry.get("files") or [],
                    tags=_merge_list_unique(entry.get("tags") or [], ["bug-fix", sev]),
                    failed_approaches=entry.get("failed_approaches") or [],
                    repo_root=root,
                    now_utc=now,
                    json_output=False,
                    quiet=True,
                )
                learning_entry_id = str((lrn_res.get("entry") or {}).get("id") or "")
                entry["learning_id"] = learning_entry_id

            save_bugs_store(bpath, store)
            _sync_bug_entry_to_readme(root, entry)
            result = {"action": "close", "bug": entry, "learning_id": learning_entry_id}
            if json_output:
                _safe_print(json.dumps(result, indent=2, ensure_ascii=False))
            else:
                lrn_suffix = f" | learning={learning_entry_id}" if learning_entry_id else ""
                _safe_print(f"[Bug Closed] {raw_bid} [{sev.upper()}] -> RESOLVED{lrn_suffix}")
            return result

    raise ValueError(f"Unhandled bug action: {action}")
