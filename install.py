#!/usr/bin/env python3
from __future__ import annotations

import argparse
import ast
import hashlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, List, Optional, Sequence, Tuple

REPO_VERSION = "v1.18.0"
REPO_ARCHIVE_NAME = f"Antigravity-Agent-Workflow-with-Auto-Swarm-{REPO_VERSION}.zip"
REPO_ZIP_URL = (
    "https://github.com/strongerea-ops/"
    f"Antigravity-Agent-Workflow-with-Auto-Swarm/releases/download/{REPO_VERSION}/{REPO_ARCHIVE_NAME}"
)
REPO_SHA256SUMS_URL = (
    "https://github.com/strongerea-ops/"
    f"Antigravity-Agent-Workflow-with-Auto-Swarm/releases/download/{REPO_VERSION}/SHA256SUMS.txt"
)
REPO_FALLBACK_TAG_ZIP_URL = (
    "https://github.com/strongerea-ops/"
    f"Antigravity-Agent-Workflow-with-Auto-Swarm/archive/refs/tags/{REPO_VERSION}.zip"
)
WORKFLOW_ITEMS = ("AGENTS.md", ".agents", "artifacts", "Ref", "manual")
MERGE_ONLY_ITEMS = ("artifacts", "Ref")
PROTECTED_EXISTING = ("AGENTS.md", ".agents", "manual")
LEGACY_ROOT_MANUALS = (
    "QUICK_GUIDE_EN.md",
    "QUICK_GUIDE_TH.md",
    "MANUAL_EN.md",
    "MANUAL_TH.md",
    "CAPABILITIES_GUIDE_EN.md",
    "CAPABILITIES_GUIDE_TH.md",
)
UPGRADE_PRESERVE_AGENTS_DIRS = ("ck",)
UPGRADE_PRESERVE_AGENTS_FILES = ("skills/project-tasks/SKILL.md",)
GITIGNORE_ENTRIES = ("backup/", ".agents/ck/last_alert.log", ".agents/ck/*.lock", ".env")
MAX_DOWNLOAD_BYTES = 25 * 1024 * 1024
MAX_ZIP_FILES = 500
MAX_EXTRACTED_BYTES = 50 * 1024 * 1024
MIN_PYTHON_VERSION: Tuple[int, int] = (3, 10)
SHA256_HEX_RE = re.compile(r"^[0-9a-fA-F]{64}$")
LEADING_PYTHON_RE = re.compile(r"^python(\s+)")
WORKFLOW_VERSION_LINE_RE = re.compile(r"^(\s*>\s*\*\*Workflow:\*\*.*?`)(v\d+\.\d+\.\d+)(`.*)$", re.MULTILINE)


def _safe_extract_zip(
    zf: zipfile.ZipFile,
    dest_dir: Path,
    max_files: int = MAX_ZIP_FILES,
    max_extracted_bytes: int = MAX_EXTRACTED_BYTES,
) -> None:
    dest_resolved = dest_dir.resolve()
    members = zf.infolist()
    if len(members) > max_files:
        raise ValueError(f"Archive exceeds maximum entry limit ({len(members)} > {max_files}).")

    total_written = 0
    for member in members:
        mode = (member.external_attr >> 16) & 0o170000
        if mode == stat.S_IFLNK:
            raise ValueError(f"Refusing symlink entry in archive: {member.filename}")
        target = (dest_dir / member.filename).resolve()
        if dest_resolved != target and dest_resolved not in target.parents:
            raise ValueError(f"Unsafe zip member path: {member.filename}")
        if member.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        with zf.open(member, "r") as src, target.open("wb") as dst:
            while True:
                chunk = src.read(65536)
                if not chunk:
                    break
                total_written += len(chunk)
                if total_written > max_extracted_bytes:
                    raise ValueError(
                        f"Archive extracted size exceeds limit ({max_extracted_bytes} bytes)."
                    )
                dst.write(chunk)


def _is_link_or_junction(path: Path, expected_root: Optional[Path] = None) -> bool:
    if path.is_symlink():
        return True
    isjunction = getattr(os.path, "isjunction", None)
    if isjunction is not None:
        try:
            if isjunction(path):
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
    if expected_root is not None and path.exists():
        try:
            path.resolve().relative_to(expected_root.resolve())
        except ValueError:
            return True
    return False


def _merge_directory_missing(src_dir: Path, dst_dir: Path, expected_root: Optional[Path] = None) -> None:
    if _is_link_or_junction(dst_dir, expected_root=expected_root):
        raise ValueError(f"Refusing to install into symlink/junction directory: {dst_dir}")
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst_root = dst_dir.resolve()
    for src_item in sorted(src_dir.rglob("*")):
        rel = src_item.relative_to(src_dir)
        dst_item = dst_dir / rel
        if _is_link_or_junction(dst_item, dst_root):
            if src_item.is_dir():
                raise ValueError(f"Refusing to traverse symlink/junction directory during merge: {dst_item}")
            continue
        parent_cursor = dst_dir
        for part in rel.parts[:-1]:
            parent_cursor = parent_cursor / part
            if _is_link_or_junction(parent_cursor, dst_root):
                raise ValueError(f"Refusing to traverse symlink/junction directory during merge: {parent_cursor}")
        if src_item.is_dir():
            dst_item.mkdir(parents=True, exist_ok=True)
            continue
        if dst_item.exists():
            continue
        dst_item.parent.mkdir(parents=True, exist_ok=True)
        if dst_root != dst_item.parent.resolve() and dst_root not in dst_item.parent.resolve().parents:
            raise ValueError(f"Refusing merge write outside destination root: {dst_item}")
        shutil.copy2(src_item, dst_item)


def _unlink_or_rmdir_link(link_path: Path) -> None:
    if link_path.is_dir() and not link_path.is_symlink():
        link_path.rmdir()
    else:
        link_path.unlink()


def _remove_path_safe(path: Path) -> None:
    if _is_link_or_junction(path):
        _unlink_or_rmdir_link(path)
        return
    if not path.is_dir():
        try:
            path.unlink()
        except PermissionError:
            if _is_link_or_junction(path):
                raise
            os.chmod(path, stat.S_IWRITE)
            path.unlink()
        return
    with os.scandir(path) as it:
        entries = list(it)
    for entry in entries:
        entry_path = Path(entry.path)
        if _is_link_or_junction(entry_path):
            _unlink_or_rmdir_link(entry_path)
        elif entry.is_dir(follow_symlinks=False):
            _remove_path_safe(entry_path)
        else:
            try:
                entry_path.unlink()
            except PermissionError:
                if _is_link_or_junction(entry_path):
                    raise
                os.chmod(entry_path, stat.S_IWRITE)
                entry_path.unlink()
    try:
        path.rmdir()
    except PermissionError:
        if _is_link_or_junction(path):
            raise
        os.chmod(path, stat.S_IWRITE)
        path.rmdir()


def _find_extracted_root(extract_dir: Path) -> Path:
    if (extract_dir / "AGENTS.md").is_file():
        return extract_dir
    for child in sorted(extract_dir.iterdir()):
        if child.is_dir() and (child / "AGENTS.md").is_file():
            return child
    raise RuntimeError("Downloaded archive does not contain AGENTS.md.")


def update_gitignore(target_dir: Path, entries: Iterable[str] = GITIGNORE_ENTRIES) -> List[str]:
    gitignore = target_dir / ".gitignore"
    if gitignore.is_symlink():
        raise ValueError(f"Refusing to write through symlinked .gitignore: {gitignore}")
    existing_text = gitignore.read_text(encoding="utf-8") if gitignore.is_file() else ""
    existing_lines = {line.strip() for line in existing_text.splitlines()}
    added = [entry for entry in entries if entry not in existing_lines]
    if not added:
        return []
    prefix = ""
    if existing_text and not existing_text.endswith("\n"):
        prefix = "\n"
    addition = prefix + "\n".join(added) + "\n"
    gitignore.write_text(existing_text + addition, encoding="utf-8")
    return added


def _command_meets_min_version(cmd_argv: List[str], min_version: Tuple[int, int] = MIN_PYTHON_VERSION) -> bool:
    exe = shutil.which(cmd_argv[0])
    if not exe:
        return False
    try:
        proc = subprocess.run(
            [exe, *cmd_argv[1:], "-c", "import sys; print(f'{sys.version_info[0]}.{sys.version_info[1]}')"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    if proc.returncode != 0:
        return False
    parts = proc.stdout.strip().split(".")
    if len(parts) < 2:
        return False
    try:
        ver = (int(parts[0]), int(parts[1]))
    except ValueError:
        return False
    return ver >= min_version


def _python_meets_min_version(cmd: str, min_version: Tuple[int, int] = MIN_PYTHON_VERSION) -> bool:
    return _command_meets_min_version([cmd], min_version=min_version)


def _rewrite_hook_commands(node: Any, replacement_cmd: str = "python3") -> bool:
    changed = False
    if isinstance(node, dict):
        cmd = node.get("command")
        if isinstance(cmd, str):
            stripped = cmd.lstrip()
            updated = LEADING_PYTHON_RE.sub(lambda m: f"{replacement_cmd}{m.group(1)}", stripped, count=1)
            if updated != stripped:
                node["command"] = updated
                changed = True
        for val in node.values():
            if _rewrite_hook_commands(val, replacement_cmd=replacement_cmd):
                changed = True
    elif isinstance(node, list):
        for item in node:
            if _rewrite_hook_commands(item, replacement_cmd=replacement_cmd):
                changed = True
    return changed


def adjust_hooks_python(target_dir: Path, force_python3: Optional[bool] = None) -> bool:
    hooks_file = target_dir / ".agents" / "hooks.json"
    if not hooks_file.is_file():
        return False
    replacement_cmd: Optional[str] = None
    if force_python3 is True:
        replacement_cmd = "python3"
    elif force_python3 is False:
        return False
    elif os.name != "nt":
        if not _python_meets_min_version("python"):
            if _python_meets_min_version("python3"):
                replacement_cmd = "python3"
            else:
                exe_name = Path(sys.executable).name
                if exe_name and _python_meets_min_version(exe_name):
                    replacement_cmd = exe_name
                else:
                    print(
                        "[Install Warning] No Python >= 3.10 launcher found on PATH for .agents/hooks.json.",
                        file=sys.stderr,
                    )
    else:
        if not _python_meets_min_version("python"):
            if _command_meets_min_version(["py", "-3"]):
                replacement_cmd = "py -3"
            else:
                exe_name = Path(sys.executable).name
                if exe_name and _python_meets_min_version(exe_name):
                    replacement_cmd = exe_name
                else:
                    print(
                        "[Install Warning] No Python >= 3.10 launcher found on PATH for .agents/hooks.json.",
                        file=sys.stderr,
                    )
    if not replacement_cmd:
        return False
    data = json.loads(hooks_file.read_text(encoding="utf-8"))
    if not _rewrite_hook_commands(data, replacement_cmd=replacement_cmd):
        return False
    hooks_file.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return True


def _read_workflow_metadata(root: Path) -> Tuple[Optional[str], Optional[str]]:
    vpath = root / ".agents" / "version.json"
    if not vpath.is_file() or vpath.is_symlink():
        return None, None
    try:
        data = json.loads(vpath.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None, None
    if not isinstance(data, dict):
        return None, None
    name = data.get("workflow_name")
    ver = data.get("workflow_version")
    clean_name = name.strip() if isinstance(name, str) and name.strip() else None
    clean_ver = ver.strip() if isinstance(ver, str) and ver.strip() else None
    return clean_name, clean_ver


def _read_workflow_version(root: Path) -> Optional[str]:
    _, ver = _read_workflow_metadata(root)
    return ver


def _preflight_upgrade_target(target_dir: Path, source_root: Optional[Path] = None) -> None:
    target_root = target_dir.resolve()
    backup_base = target_dir / "backup"
    if _is_link_or_junction(backup_base, target_root):
        raise ValueError(f"Refusing symlink/junction backup/ directory during upgrade: {backup_base}")
    if backup_base.exists() and not backup_base.is_dir():
        raise ValueError(f"Existing non-directory path conflicts with backup/: {backup_base}")

    gitignore_path = target_dir / ".gitignore"
    if _is_link_or_junction(gitignore_path, target_root):
        raise ValueError(f"Refusing symlinked .gitignore during upgrade: {gitignore_path}")
    if gitignore_path.exists() and gitignore_path.is_dir():
        raise ValueError(f"Existing directory conflicts with .gitignore during upgrade: {gitignore_path}")

    for item in WORKFLOW_ITEMS:
        dst = target_dir / item
        if _is_link_or_junction(dst, target_root):
            raise ValueError(f"Refusing symlink/junction path during upgrade: {dst}")
        if not dst.exists():
            continue
        if item in (".agents", "artifacts", "Ref", "manual"):
            if not dst.is_dir():
                raise ValueError(f"Existing non-directory path conflicts with {item}/: {dst}")
            if item in ("artifacts", "Ref"):
                for dirpath, dirnames, filenames in os.walk(dst, followlinks=False):
                    cur_dir = Path(dirpath)
                    if _is_link_or_junction(cur_dir, target_root):
                        raise ValueError(f"Refusing symlink/junction directory inside {item}/: {cur_dir}")
                    for dname in dirnames:
                        cand = cur_dir / dname
                        if _is_link_or_junction(cand, target_root):
                            raise ValueError(f"Refusing symlink/junction directory inside {item}/: {cand}")
            if item in (".agents", "manual"):
                for dirpath, dirnames, filenames in os.walk(dst, followlinks=False):
                    cur_dir = Path(dirpath)
                    if _is_link_or_junction(cur_dir, target_root):
                        raise ValueError(f"Refusing symlink/junction directory inside {item}/: {cur_dir}")
                    for dname in dirnames:
                        cand = cur_dir / dname
                        if _is_link_or_junction(cand, target_root):
                            raise ValueError(f"Refusing symlink/junction directory inside {item}/: {cand}")
                    for fname in filenames:
                        cand = cur_dir / fname
                        if _is_link_or_junction(cand, target_root):
                            raise ValueError(f"Refusing symlink/junction file inside {item}/: {cand}")
                if source_root is not None and (source_root / item).is_dir():
                    src_dir = source_root / item
                    for src_item in sorted(src_dir.rglob("*")):
                        rel = src_item.relative_to(src_dir)
                        dst_item = dst / rel
                        if not dst_item.exists():
                            continue
                        if src_item.is_dir() and not dst_item.is_dir():
                            raise ValueError(f"Existing file conflicts with directory during upgrade: {dst_item}")
                        if src_item.is_file() and dst_item.is_dir():
                            raise ValueError(f"Existing directory conflicts with file during upgrade: {dst_item}")
        else:
            if dst.is_dir():
                raise ValueError(f"Existing directory conflicts with file during upgrade: {dst}")


def _collect_upgrade_tracked_rel_paths(target_dir: Path, source_root: Path) -> List[str]:
    rels: set[str] = set()
    for name in PROTECTED_EXISTING:
        dst = target_dir / name
        if dst.is_file():
            rels.add(name)
        elif dst.is_dir():
            for dirpath, dirnames, filenames in os.walk(dst, followlinks=False):
                dirnames[:] = [d for d in dirnames if d != "__pycache__"]
                for fname in filenames:
                    if fname.endswith(".pyc"):
                        continue
                    fpath = Path(dirpath) / fname
                    rels.add(fpath.relative_to(target_dir).as_posix())
        src = source_root / name
        if src.is_file():
            rels.add(name)
        elif src.is_dir():
            for src_item in src.rglob("*"):
                if src_item.is_file() and "__pycache__" not in src_item.parts and src_item.suffix != ".pyc":
                    rels.add(src_item.relative_to(source_root).as_posix())
    target_root = target_dir.resolve()
    for legacy_name in LEGACY_ROOT_MANUALS:
        legacy_path = target_dir / legacy_name
        if legacy_path.is_file() and not _is_link_or_junction(legacy_path, target_root):
            rels.add(legacy_name)
    if (target_dir / ".gitignore").is_file() or not (target_dir / ".gitignore").exists():
        rels.add(".gitignore")
    return sorted(rels)


def _create_upgrade_backup(target_dir: Path, source_root: Path) -> Optional[Path]:
    existing_any = any((target_dir / name).exists() for name in PROTECTED_EXISTING) or any(
        (target_dir / name).is_file() for name in LEGACY_ROOT_MANUALS
    )
    if not existing_any:
        return None
    target_root = target_dir.resolve()
    now_utc = datetime.now(timezone.utc)
    ts_basic = now_utc.strftime("%Y%m%dT%H%M%S%fZ")
    ts_iso = now_utc.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    backup_base = target_dir / "backup"
    backup_base.mkdir(parents=True, exist_ok=True)
    backup_root = backup_base / f"{ts_basic}_workflow_upgrade"
    seq = 1
    while backup_root.exists():
        backup_root = backup_base / f"{ts_basic}_{seq:02d}_workflow_upgrade"
        seq += 1
    try:
        backup_root.resolve().relative_to(target_root)
    except ValueError as exc:
        raise ValueError(f"Refusing backup outside target directory: {backup_root}") from exc
    backup_root.mkdir(parents=True, exist_ok=True)

    old_ver = _read_workflow_version(target_dir) or "unknown"
    new_ver = _read_workflow_version(source_root) or REPO_VERSION
    manifest_files: dict[str, dict[str, object]] = {}
    for rel_path in _collect_upgrade_tracked_rel_paths(target_dir, source_root):
        src_path = target_dir / rel_path
        if _is_link_or_junction(src_path, target_root):
            raise ValueError(f"Refusing to back up symlink or junction path: {rel_path}")
        if src_path.is_file():
            backup_rel = f"files/{rel_path}"
            dest_path = backup_root / "files" / Path(rel_path)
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
        "project": target_root.name,
        "timestamp": ts_iso,
        "description": f"Pre-upgrade backup ({old_ver} -> {new_ver})",
        "files": manifest_files,
    }
    (backup_root / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return backup_root


def _restore_upgrade_backup(target_dir: Path, backup_dir: Path) -> None:
    manifest_path = backup_dir / "manifest.json"
    if not manifest_path.is_file():
        raise RuntimeError(f"Backup manifest missing for rollback: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    files_map = manifest.get("files") if isinstance(manifest, dict) else None
    if not isinstance(files_map, dict):
        raise RuntimeError(f"Invalid backup manifest format for rollback: {manifest_path}")
    target_root = target_dir.resolve()
    backup_root = backup_dir.resolve()
    failures: List[str] = []
    for raw_rel, entry in files_map.items():
        if not isinstance(entry, dict):
            failures.append(f"{raw_rel}: invalid manifest entry")
            continue
        rel_path = str(raw_rel).replace("\\", "/")
        rel_obj = Path(rel_path)
        if not rel_path or rel_obj.is_absolute() or ".." in rel_obj.parts:
            failures.append(f"{raw_rel}: unsafe relative path")
            continue
        dest = target_dir / rel_obj
        parent_cursor = target_dir
        bad_parent = False
        for part in rel_obj.parts[:-1]:
            parent_cursor = parent_cursor / part
            if _is_link_or_junction(parent_cursor, target_root):
                failures.append(f"{rel_path}: ancestor directory is symlink or junction ({parent_cursor.name})")
                bad_parent = True
                break
        if bad_parent:
            continue
        try:
            dest.parent.resolve().relative_to(target_root)
        except ValueError:
            failures.append(f"{rel_path}: destination outside target root")
            continue
        status = entry.get("status")
        if status == "backed_up":
            bfile = str(entry.get("backup_file") or "")
            src = (backup_root / bfile).resolve()
            try:
                src.relative_to(backup_root)
            except ValueError:
                failures.append(f"{rel_path}: backup path outside backup root")
                continue
            expected_sha = str(entry.get("sha256") or "").strip()
            if not src.is_file() or not SHA256_HEX_RE.match(expected_sha):
                failures.append(f"{rel_path}: missing backup file or invalid sha256")
                continue
            if hashlib.sha256(src.read_bytes()).hexdigest().lower() != expected_sha.lower():
                failures.append(f"{rel_path}: backup sha256 mismatch")
                continue
            if _is_link_or_junction(dest, target_root):
                failures.append(f"{rel_path}: destination is symlink or junction")
                continue
            try:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.parent.resolve().relative_to(target_root)
                shutil.copy2(src, dest)
            except (OSError, ValueError) as exc:
                failures.append(f"{rel_path}: restore failed ({exc})")
        elif status == "absent":
            if _is_link_or_junction(dest, target_root):
                failures.append(f"{rel_path}: absent path is symlink or junction")
                continue
            if dest.is_file():
                try:
                    dest.unlink(missing_ok=True)
                except OSError as exc:
                    failures.append(f"{rel_path}: cleanup failed ({exc})")
        else:
            failures.append(f"{rel_path}: unsupported backup status {status!r}")
    if failures:
        sample = "; ".join(failures[:5])
        extra = f" (+{len(failures) - 5} more)" if len(failures) > 5 else ""
        raise RuntimeError(
            f"Incomplete rollback from {backup_dir}: {len(failures)} entry/entries failed ({sample}{extra})"
        )


def _extract_hook_customizations(hooks_py_path: Path) -> Tuple[List[str], List[Tuple[str, str]], List[str]]:
    if not hooks_py_path.is_file() or hooks_py_path.is_symlink():
        return [], [], []
    try:
        tree = ast.parse(hooks_py_path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, SyntaxError):
        return [], [], []
    custom_prefixes: List[str] = []
    custom_patterns: List[Tuple[str, str]] = []
    skipped_dynamic: List[str] = []
    for node in tree.body:
        target_name: Optional[str] = None
        value_node: Optional[ast.AST] = None
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            target_name = node.target.id
            value_node = node.value
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            target_name = node.targets[0].id
            value_node = node.value
        if value_node is None:
            continue
        if target_name == "CUSTOM_PROTECTED_PREFIXES":
            try:
                val = ast.literal_eval(value_node)
            except (ValueError, SyntaxError):
                skipped_dynamic.append("CUSTOM_PROTECTED_PREFIXES")
                continue
            if isinstance(val, (list, tuple)):
                for item in val:
                    if isinstance(item, str) and item.strip() and "{{" not in item and "}}" not in item:
                        custom_prefixes.append(item)
        elif target_name == "FORBIDDEN_COMMAND_PATTERNS":
            try:
                val = ast.literal_eval(value_node)
            except (ValueError, SyntaxError):
                skipped_dynamic.append("FORBIDDEN_COMMAND_PATTERNS")
                continue
            if isinstance(val, (list, tuple)):
                for pair in val:
                    if (
                        isinstance(pair, (list, tuple))
                        and len(pair) == 2
                        and isinstance(pair[0], str)
                        and isinstance(pair[1], str)
                        and pair[0].strip()
                        and "{{" not in pair[0]
                        and "}}" not in pair[0]
                    ):
                        custom_patterns.append((pair[0], pair[1]))
    return custom_prefixes, custom_patterns, skipped_dynamic


def _splice_hook_customizations(
    hooks_py_path: Path,
    custom_prefixes: List[str],
    custom_patterns: List[Tuple[str, str]],
) -> List[str]:
    if (not custom_prefixes and not custom_patterns) or not hooks_py_path.is_file() or hooks_py_path.is_symlink():
        return []
    raw = hooks_py_path.read_text(encoding="utf-8", errors="replace")
    try:
        tree = ast.parse(raw)
    except SyntaxError:
        return []
    lines = raw.splitlines(keepends=True)
    newline = "\r\n" if "\r\n" in raw else "\n"
    replacements: List[Tuple[int, int, str, str]] = []
    for node in tree.body:
        target_name: Optional[str] = None
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            target_name = node.target.id
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            target_name = node.targets[0].id
        if target_name == "CUSTOM_PROTECTED_PREFIXES" and custom_prefixes and node.end_lineno is not None:
            body_lines = [f"    {p!r},{newline}" for p in custom_prefixes]
            block = f"CUSTOM_PROTECTED_PREFIXES: Tuple[str, ...] = ({newline}" + "".join(body_lines) + f"){newline}"
            replacements.append((node.lineno, node.end_lineno, block, "CUSTOM_PROTECTED_PREFIXES"))
        elif target_name == "FORBIDDEN_COMMAND_PATTERNS" and custom_patterns and node.end_lineno is not None:
            entries = [
                f"    ({newline}        {pat!r},{newline}        {msg!r},{newline}    ),{newline}"
                for pat, msg in custom_patterns
            ]
            block = f"FORBIDDEN_COMMAND_PATTERNS: List[Tuple[str, str]] = [{newline}" + "".join(entries) + f"]{newline}"
            replacements.append((node.lineno, node.end_lineno, block, "FORBIDDEN_COMMAND_PATTERNS"))
    if not replacements:
        return []
    applied: List[str] = []
    for start_ln, end_ln, block, label in sorted(replacements, key=lambda r: r[0], reverse=True):
        lines[start_ln - 1 : end_ln] = [block]
        applied.append(label)
    new_src = "".join(lines)
    try:
        ast.parse(new_src)
    except SyntaxError:
        return []
    hooks_py_path.write_text(new_src, encoding="utf-8")
    return sorted(applied)


def _find_alert_stop_gate(node: Any) -> Optional[dict]:
    if isinstance(node, dict):
        named_gate = node.get("alert-stop-gate")
        if isinstance(named_gate, dict):
            return named_gate
        if node.get("name") == "alert-stop-gate":
            return node
        for val in node.values():
            found = _find_alert_stop_gate(val)
            if found is not None:
                return found
    elif isinstance(node, list):
        for item in node:
            found = _find_alert_stop_gate(item)
            if found is not None:
                return found
    return None


def _read_hooks_json_dict(hooks_path: Path) -> Optional[dict]:
    if not hooks_path.is_file() or hooks_path.is_symlink():
        return None
    try:
        data = json.loads(hooks_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _preserve_hooks_json_customizations(
    prev_hooks: Optional[dict],
    prev_stop_gate: Optional[bool],
    hooks_path: Path,
) -> List[str]:
    new_hooks = _read_hooks_json_dict(hooks_path)
    if new_hooks is None:
        return []
    preserved_items: List[str] = []
    changed = False
    if isinstance(prev_hooks, dict):
        for group_name, group_spec in prev_hooks.items():
            if not isinstance(group_name, str) or not group_name.strip():
                continue
            if group_name in new_hooks or not isinstance(group_spec, dict):
                continue
            new_hooks[group_name] = group_spec
            preserved_items.append(f".agents/hooks.json[{group_name}]")
            changed = True
    if prev_stop_gate is not None:
        gate = _find_alert_stop_gate(new_hooks)
        if gate is not None:
            if gate.get("enabled") != prev_stop_gate:
                gate["enabled"] = prev_stop_gate
                changed = True
            preserved_items.append(f".agents/hooks.json[alert-stop-gate={str(prev_stop_gate).lower()}]")
    if changed:
        hooks_path.write_text(json.dumps(new_hooks, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return preserved_items


def _read_alert_stop_gate_enabled(hooks_path: Path) -> Optional[bool]:
    data = _read_hooks_json_dict(hooks_path)
    if data is None:
        return None
    gate = _find_alert_stop_gate(data)
    if gate is not None and isinstance(gate.get("enabled"), bool):
        return bool(gate["enabled"])
    return None


def _apply_alert_stop_gate_enabled(hooks_path: Path, enabled: bool) -> bool:
    data = _read_hooks_json_dict(hooks_path)
    if data is None:
        return False
    gate = _find_alert_stop_gate(data)
    if gate is None or gate.get("enabled") == enabled:
        return False
    gate["enabled"] = enabled
    hooks_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return True


def _sync_agents_md_on_upgrade(
    src_agents_md: Path,
    dst_agents_md: Path,
    new_version: Optional[str],
    workflow_name: Optional[str] = None,
) -> str:
    if dst_agents_md.is_symlink():
        raise ValueError(f"Refusing to upgrade symlinked AGENTS.md: {dst_agents_md}")
    if not dst_agents_md.exists():
        shutil.copy2(src_agents_md, dst_agents_md)
        return "installed"
    if not new_version:
        return "preserved"
    raw_with_bom = dst_agents_md.read_text(encoding="utf-8", errors="replace")
    had_bom = raw_with_bom.startswith("\ufeff")
    raw = raw_with_bom.lstrip("\ufeff")
    updated = WORKFLOW_VERSION_LINE_RE.sub(lambda m: f"{m.group(1)}{new_version}{m.group(3)}", raw, count=1)
    if updated != raw:
        dst_agents_md.write_text(updated, encoding="utf-8")
        return "version-synced"
    if new_version in raw:
        if had_bom:
            dst_agents_md.write_text(raw, encoding="utf-8")
            return "bom-cleaned"
        return "preserved"
    wf_label = workflow_name or "Antigravity Agent Workflow with Auto-Swarm"
    badge_line = f"> **Workflow:** `{wf_label}` `{new_version}` ([.agents/version.json](./.agents/version.json))"
    newline = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.splitlines(keepends=True)
    insert_idx = 0
    if lines and lines[0].strip() == "---":
        fm_end: Optional[int] = None
        for idx in range(1, len(lines)):
            if lines[idx].strip() in ("---", "..."):
                fm_end = idx
                break
        if fm_end is not None:
            insert_idx = fm_end + 1
            scan = insert_idx
            while scan < len(lines) and not lines[scan].strip():
                scan += 1
            if scan < len(lines) and lines[scan].lstrip().startswith("#"):
                insert_idx = scan + 1
    elif lines and lines[0].lstrip().startswith("#"):
        insert_idx = 1

    if insert_idx > 0:
        prefix = "".join(lines[:insert_idx])
        if not prefix.endswith(("\n", "\r")):
            prefix += newline
        suffix = "".join(lines[insert_idx:])
        patched = f"{prefix}{badge_line}{newline}{suffix}"
    else:
        patched = f"{badge_line}{newline}{raw}"
    dst_agents_md.write_text(patched, encoding="utf-8")
    return "version-inserted"


def _upgrade_agents_directory(src_agents: Path, dst_agents: Path) -> Tuple[List[str], List[str], List[str]]:
    if dst_agents.is_symlink():
        raise ValueError(f"Refusing to upgrade symlinked .agents/ directory: {dst_agents}")
    if dst_agents.exists() and not dst_agents.is_dir():
        raise ValueError(f"Existing non-directory path conflicts with .agents/: {dst_agents}")
    prev_hooks_data = _read_hooks_json_dict(dst_agents / "hooks.json")
    prev_stop_gate = _read_alert_stop_gate_enabled(dst_agents / "hooks.json")
    prev_custom_prefixes, prev_custom_patterns, skipped_dynamic = _extract_hook_customizations(
        dst_agents / "scripts" / "workflow_hooks.py"
    )
    dst_agents.mkdir(parents=True, exist_ok=True)
    dst_root = dst_agents.resolve()
    preserved: List[str] = []
    updated: List[str] = []
    for src_item in sorted(src_agents.rglob("*")):
        rel = src_item.relative_to(src_agents)
        rel_posix = rel.as_posix()
        dst_item = dst_agents / rel
        if _is_link_or_junction(dst_item, dst_root):
            raise ValueError(f"Refusing to overwrite symlink/junction during upgrade: {dst_item}")
        parent_cursor = dst_agents
        for part in rel.parts[:-1]:
            parent_cursor = parent_cursor / part
            if _is_link_or_junction(parent_cursor, dst_root):
                raise ValueError(f"Refusing to traverse symlink/junction directory during upgrade: {parent_cursor}")
        if src_item.is_dir():
            dst_item.mkdir(parents=True, exist_ok=True)
            continue
        if rel.parts[0] in UPGRADE_PRESERVE_AGENTS_DIRS and dst_item.exists():
            preserved.append(f".agents/{rel_posix}")
            continue
        if rel_posix in UPGRADE_PRESERVE_AGENTS_FILES and dst_item.exists():
            preserved.append(f".agents/{rel_posix}")
            continue
        dst_item.parent.mkdir(parents=True, exist_ok=True)
        if dst_root != dst_item.parent.resolve() and dst_root not in dst_item.parent.resolve().parents:
            raise ValueError(f"Refusing upgrade write outside .agents root: {dst_item}")
        shutil.copy2(src_item, dst_item)
        updated.append(f".agents/{rel_posix}")
    preserved.extend(
        _preserve_hooks_json_customizations(prev_hooks_data, prev_stop_gate, dst_agents / "hooks.json")
    )
    spliced_hooks = _splice_hook_customizations(
        dst_agents / "scripts" / "workflow_hooks.py",
        prev_custom_prefixes,
        prev_custom_patterns,
    )
    for label in spliced_hooks:
        preserved.append(f".agents/scripts/workflow_hooks.py[{label}]")
    return updated, preserved, skipped_dynamic


def _upgrade_manual_directory(src_manual: Path, dst_manual: Path) -> List[str]:
    if _is_link_or_junction(dst_manual, expected_root=dst_manual.parent):
        raise ValueError(f"Refusing to upgrade symlink/junction manual/ directory: {dst_manual}")
    if dst_manual.exists() and not dst_manual.is_dir():
        raise ValueError(f"Existing non-directory path conflicts with manual/: {dst_manual}")
    dst_manual.mkdir(parents=True, exist_ok=True)
    dst_root = dst_manual.resolve()
    updated: List[str] = []
    for src_item in sorted(src_manual.rglob("*")):
        rel = src_item.relative_to(src_manual)
        dst_item = dst_manual / rel
        if _is_link_or_junction(dst_item, expected_root=dst_root):
            raise ValueError(f"Refusing to overwrite symlink/junction during upgrade: {dst_item}")
        parent_cursor = dst_item.parent
        while parent_cursor != dst_manual and parent_cursor != parent_cursor.parent:
            if _is_link_or_junction(parent_cursor, expected_root=dst_root):
                raise ValueError(f"Refusing to traverse symlink/junction directory during upgrade: {parent_cursor}")
            parent_cursor = parent_cursor.parent
        try:
            dst_item.resolve().relative_to(dst_root)
        except ValueError as exc:
            raise ValueError(f"Refusing upgrade write outside manual root: {dst_item}") from exc
        if src_item.is_dir():
            if dst_item.exists() and not dst_item.is_dir():
                raise ValueError(f"Existing file conflicts with directory during upgrade: {dst_item}")
            dst_item.mkdir(parents=True, exist_ok=True)
        elif src_item.is_file():
            if dst_item.exists() and dst_item.is_dir():
                raise ValueError(f"Existing directory conflicts with file during upgrade: {dst_item}")
            dst_item.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_item, dst_item)
            updated.append(f"manual/{rel.as_posix()}")
    return updated


def _valid_rel_src_dir(raw_val: Any, target_root: Path) -> Optional[str]:
    if not isinstance(raw_val, str):
        return None
    cleaned = raw_val.strip().replace("\\", "/").strip("/")
    if not cleaned or "{{" in cleaned or "}}" in cleaned:
        return None
    cand = Path(cleaned)
    if cand.is_absolute() or ".." in cand.parts:
        return None
    try:
        (target_root / cand).resolve().relative_to(target_root)
    except ValueError:
        return None
    return f"{cleaned}/"


def _reapply_saved_setup_on_upgrade(target_dir: Path) -> bool:
    ck_path = target_dir / ".agents" / "ck" / "context.json"
    ops_script = target_dir / ".agents" / "scripts" / "workflow_ops.py"
    if not ck_path.is_file() or not ops_script.is_file():
        return False
    try:
        ck = json.loads(ck_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(
            f"[Upgrade Warning] Could not read/parse .agents/ck/context.json ({exc}); skipping saved setup re-apply.",
            file=sys.stderr,
        )
        return False
    if not isinstance(ck, dict):
        return False
    if ck.get("setup_completed") is not True:
        lang = ck.get("chat_language")
        valid_lang = isinstance(lang, str) and bool(lang.strip()) and "{{" not in lang and "}}" not in lang
        agents_md = target_dir / "AGENTS.md"
        if (
            "setup_completed" not in ck
            and valid_lang
            and agents_md.is_file()
            and not _is_link_or_junction(agents_md)
        ):
            meta_lang_re = re.compile(
                r"(?:(?:where|when|if|spot\s+unfilled|unfilled|missing|check(?:s|ing)?|placeholder|token|replace|replacing)\s+[(`'\"]?\{\{CHAT_AND_ARTIFACTS_LANGUAGE\}\}[`'\"]?"
                r"|[(`'\"]?\{\{CHAT_AND_ARTIFACTS_LANGUAGE\}\}[`'\"]?\s+(?:is\s+(?:still\s+)?unfilled|unfilled|placeholder|token))",
                re.IGNORECASE,
            )
            cleaned_agents = meta_lang_re.sub("", agents_md.read_text(encoding="utf-8", errors="replace"))
            if "{{CHAT_AND_ARTIFACTS_LANGUAGE}}" not in cleaned_agents:
                lang_proc = subprocess.run(
                    [
                        sys.executable,
                        str(ops_script),
                        "set-language",
                        "--lang",
                        lang.strip(),
                        "--no-backup",
                        "--repo-root",
                        str(target_dir),
                    ],
                    cwd=str(target_dir),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    check=False,
                )
                if lang_proc.returncode == 0:
                    return True
                print(
                    f"[Upgrade Warning] Could not automatically re-apply legacy language: "
                    f"{lang_proc.stderr.strip() or lang_proc.stdout.strip()}"
                )
        return False
    lang = ck.get("chat_language")
    profile = ck.get("workflow_profile")
    raw_prefixes = ck.get("protected_prefixes")
    valid_lang = isinstance(lang, str) and lang.strip() and "{{" not in lang and "}}" not in lang
    valid_profile = isinstance(profile, str) and profile.strip().lower() in ("coding", "visual-video", "docs-data", "all-in-one")
    target_root = target_dir.resolve()
    first_src_dir: Optional[str] = None
    saved_ph = ck.get("placeholder_values")
    if isinstance(saved_ph, dict):
        first_src_dir = _valid_rel_src_dir(
            saved_ph.get("SRC_DIR") if "SRC_DIR" in saved_ph else saved_ph.get("{{SRC_DIR}}"),
            target_root,
        )
    if not first_src_dir:
        for raw_p in (raw_prefixes if isinstance(raw_prefixes, list) else []):
            first_src_dir = _valid_rel_src_dir(raw_p, target_root)
            if first_src_dir:
                break
    if not valid_lang and not valid_profile and not first_src_dir:
        return False
    cmd = [sys.executable, str(ops_script), "setup", "--no-backup", "--repo-root", str(target_dir)]
    if valid_lang:
        cmd.extend(["--lang", lang.strip()])
    if valid_profile:
        cmd.extend(["--profile", profile.strip().lower()])
    if first_src_dir:
        cmd.extend(["--src-dir", first_src_dir])
    proc = subprocess.run(
        cmd,
        cwd=str(target_dir),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if proc.returncode != 0:
        print(f"[Upgrade Warning] Could not automatically re-apply saved setup: {proc.stderr.strip() or proc.stdout.strip()}")
        return False
    return True


OPTIONAL_UPGRADE_PLACEHOLDERS = {
    "{{FORBIDDEN_COMMAND_REGEX}}",
    "{{MCP_SERVER_NAME}}",
    "{{MCP_STDIO_COMMAND}}",
    "{{MCP_HTTP_URL}}",
}
PROFILE_OPTIONAL_UPGRADE_PLACEHOLDERS = {
    "coding": set(),
    "all-in-one": set(),
    "visual-video": {
        "{{INSTALL_COMMAND}}",
        "{{RUN_COMMAND}}",
        "{{BUILD_COMMAND}}",
        "{{TEST_COMMAND}}",
        "{{LINT_COMMAND}}",
        "{{TEST_DIR}}",
        "{{NAMING_CONVENTIONS}}",
    },
    "docs-data": {
        "{{RUN_COMMAND}}",
        "{{BUILD_COMMAND}}",
        "{{LINT_COMMAND}}",
        "{{TEST_DIR}}",
        "{{NAMING_CONVENTIONS}}",
    },
}


def _reapply_saved_placeholders_on_upgrade(target_dir: Path) -> int:
    ck_path = target_dir / ".agents" / "ck" / "context.json"
    ops_script = target_dir / ".agents" / "scripts" / "workflow_ops.py"
    if not ck_path.is_file() or not ops_script.is_file():
        return 0
    try:
        ck = json.loads(ck_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return 0
    if not isinstance(ck, dict):
        return 0
    saved = ck.get("placeholder_values")
    if not isinstance(saved, dict) or not saved:
        return 0
    valid_pairs: List[Tuple[str, str]] = []
    for raw_k, raw_v in saved.items():
        if not isinstance(raw_k, str) or not isinstance(raw_v, str):
            continue
        k = raw_k.strip()
        bare = k[2:-2] if k.startswith("{{") and k.endswith("}}") else k
        v = raw_v.strip()
        if not bare or not v or "{{" in v or "}}" in v:
            continue
        if re.search(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/]", v):
            continue
        if not re.fullmatch(r"[A-Z0-9_]+", bare):
            continue
        if f"{{{{{bare}}}}}" in OPTIONAL_UPGRADE_PLACEHOLDERS:
            continue
        valid_pairs.append((bare, v))
    if not valid_pairs:
        return 0
    base_cmd = [sys.executable, str(ops_script), "set-placeholders", "--no-backup", "--repo-root", str(target_dir)]
    batch_cmd = list(base_cmd)
    for bare, v in valid_pairs:
        batch_cmd.extend(["--set", f"{bare}={v}"])
    proc = subprocess.run(
        batch_cmd,
        cwd=str(target_dir),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if proc.returncode == 0:
        return len(valid_pairs)
    applied = 0
    for bare, v in valid_pairs:
        single_proc = subprocess.run(
            [*base_cmd, "--set", f"{bare}={v}"],
            cwd=str(target_dir),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if single_proc.returncode == 0:
            applied += 1
        else:
            print(
                f"[Upgrade Warning] Skipped saved placeholder {bare}: "
                f"{single_proc.stderr.strip() or single_proc.stdout.strip()}",
                file=sys.stderr,
            )
    return applied


def _find_remaining_active_placeholders_after_upgrade(target_dir: Path) -> List[str]:
    ph_re = re.compile(r"\{\{[A-Z0-9_]+\}\}")
    active_profile = "coding"
    ck_path = target_dir / ".agents" / "ck" / "context.json"
    if ck_path.is_file() and not _is_link_or_junction(ck_path):
        try:
            ck_data = json.loads(ck_path.read_text(encoding="utf-8"))
            if isinstance(ck_data, dict):
                raw_prof = ck_data.get("workflow_profile")
                if isinstance(raw_prof, str) and raw_prof.strip().lower() in PROFILE_OPTIONAL_UPGRADE_PLACEHOLDERS:
                    active_profile = raw_prof.strip().lower()
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            print(
                f"[Upgrade Warning] .agents/ck/context.json is unreadable or invalid JSON ({exc}); falling back to 'coding' profile.",
                file=sys.stderr,
            )
    optional_tokens = OPTIONAL_UPGRADE_PLACEHOLDERS | PROFILE_OPTIONAL_UPGRADE_PLACEHOLDERS.get(active_profile, set())

    targets: List[Path] = []
    agents_md = target_dir / "AGENTS.md"
    if agents_md.is_file() and not _is_link_or_junction(agents_md):
        targets.append(agents_md)
    for folder, pattern in (
        (target_dir / ".agents" / "rules", "*.md"),
        (target_dir / ".agents" / "agents", "*.md"),
        (target_dir / ".agents" / "skills", "*/SKILL.md"),
        (target_dir / ".agents" / "workflows", "*"),
        (target_dir / ".agents" / "templates", "*.json"),
    ):
        if folder.is_dir() and not _is_link_or_junction(folder):
            for p in sorted(folder.glob(pattern)):
                if p.is_file() and not _is_link_or_junction(p):
                    targets.append(p)
    for extra in (
        target_dir / ".agents" / "ck" / "context.json",
        target_dir / "artifacts" / "README.md",
    ):
        if extra.is_file() and not _is_link_or_junction(extra):
            targets.append(extra)

    meta_lang_re = re.compile(
        r"(?:(?:where|when|if|spot\s+unfilled|unfilled|missing|check(?:s|ing)?|placeholder|token|replace|replacing)\s+[(`'\"]?\{\{CHAT_AND_ARTIFACTS_LANGUAGE\}\}[`'\"]?"
        r"|[(`'\"]?\{\{CHAT_AND_ARTIFACTS_LANGUAGE\}\}[`'\"]?\s+(?:is\s+(?:still\s+)?unfilled|unfilled|placeholder|token))",
        re.IGNORECASE,
    )
    found = set()
    for p in targets:
        text = meta_lang_re.sub("", p.read_text(encoding="utf-8", errors="replace"))
        for token in ph_re.findall(text):
            if token in ("{{PLACEHOLDER}}", "{{PLACEHOLDERS}}"):
                continue
            if token in optional_tokens:
                continue
            found.add(token)
    return sorted(found)


def _count_remaining_placeholders_after_upgrade(target_dir: Path) -> int:
    return len(_find_remaining_active_placeholders_after_upgrade(target_dir))


def _record_post_upgrade_placeholder_state(
    target_dir: Path,
    remaining_tokens: Sequence[str],
    upgraded_version: Optional[str] = None,
) -> None:
    ck_path = target_dir / ".agents" / "ck" / "context.json"
    if _is_link_or_junction(ck_path):
        return
    ck: dict = {}
    if ck_path.is_file():
        try:
            loaded = json.loads(ck_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            return
        if not isinstance(loaded, dict):
            return
        ck = loaded
    ck["post_upgrade_placeholders_pending"] = bool(remaining_tokens)
    ck["post_upgrade_version"] = upgraded_version or REPO_VERSION
    ck_path.parent.mkdir(parents=True, exist_ok=True)
    ck_path.write_text(json.dumps(ck, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def install_from_zip_bytes(
    zip_bytes: bytes,
    target_dir: Path,
    force: bool = False,
    upgrade: bool = False,
    skip_verify: bool = False,
    expected_sha256: Optional[str] = None,
) -> int:
    if force and upgrade:
        raise ValueError("Cannot combine --force and --upgrade. Use --upgrade to preserve user settings, or --force for a clean overwrite.")
    if expected_sha256 is not None:
        cleaned_sha = expected_sha256.strip()
        if not SHA256_HEX_RE.match(cleaned_sha):
            raise ValueError("expected_sha256 must be a valid 64-character hex string.")
        actual_sha = hashlib.sha256(zip_bytes).hexdigest()
        if actual_sha.lower() != cleaned_sha.lower():
            raise ValueError(f"Archive SHA-256 mismatch: expected {cleaned_sha}, got {actual_sha}")

    target_dir = target_dir.resolve()
    if target_dir == target_dir.parent:
        raise ValueError(f"Refusing unsafe filesystem root installation target: {target_dir}")
    target_dir.mkdir(parents=True, exist_ok=True)

    conflicts = [
        name
        for name in PROTECTED_EXISTING
        if (target_dir / name).exists() or (target_dir / name).is_symlink()
    ]
    has_legacy_manuals = any(
        (target_dir / name).is_file() and not _is_link_or_junction(target_dir / name, target_dir)
        for name in LEGACY_ROOT_MANUALS
    )
    if conflicts and not force and not upgrade:
        joined = ", ".join(conflicts)
        print(
            f"[Install Aborted] Existing workflow files detected ({joined}) in {target_dir}. "
            "Re-run with --upgrade to safely update while preserving your AGENTS.md, .agents/ck/, and customizations "
            "(or --force for a clean overwrite; files inside artifacts/ and Ref/ are always preserved)."
        )
        return 1

    backup_dir: Optional[Path] = None
    preserved_notes: List[str] = []
    skipped_dynamic_hooks: List[str] = []
    cleaned_legacy_manuals: List[str] = []
    reapplied_setup = False
    reapplied_placeholders = 0
    added_ignores: List[str] = []
    patched_hooks = False

    with tempfile.TemporaryDirectory() as tmp:
        extract_dir = Path(tmp)
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
            _safe_extract_zip(zf, extract_dir)
        source_root = _find_extracted_root(extract_dir)
        new_wf_name, new_version = _read_workflow_metadata(source_root)

        if upgrade or force:
            _preflight_upgrade_target(target_dir, source_root)
            if conflicts or (upgrade and has_legacy_manuals):
                backup_dir = _create_upgrade_backup(target_dir, source_root)

        copied: List[str] = []
        try:
            for item in WORKFLOW_ITEMS:
                src = source_root / item
                dst = target_dir / item
                if not src.exists():
                    continue
                if item in MERGE_ONLY_ITEMS and src.is_dir():
                    if _is_link_or_junction(dst, expected_root=target_dir):
                        raise ValueError(f"Refusing to install into symlink/junction {item}/ directory: {dst}")
                    if dst.exists() and not dst.is_dir():
                        raise ValueError(f"Existing non-directory path conflicts with {item}/: {dst}")
                    _merge_directory_missing(src, dst, expected_root=target_dir)
                    copied.append(item)
                    continue
                if upgrade and item == "AGENTS.md":
                    mode = _sync_agents_md_on_upgrade(src, dst, new_version, workflow_name=new_wf_name)
                    copied.append(f"AGENTS.md ({mode})")
                    if mode != "installed":
                        preserved_notes.append(f"AGENTS.md ({mode})")
                    continue
                if upgrade and item == ".agents" and src.is_dir():
                    _, kept, skipped_dyn = _upgrade_agents_directory(src, dst)
                    copied.append(".agents (upgraded)")
                    preserved_notes.extend(kept)
                    skipped_dynamic_hooks.extend(skipped_dyn)
                    continue
                if upgrade and item == "manual" and src.is_dir():
                    _upgrade_manual_directory(src, dst)
                    copied.append("manual (upgraded)")
                    continue
                if upgrade:
                    if dst.is_symlink() or dst.is_dir():
                        raise ValueError(f"Refusing to overwrite symlink or directory during upgrade: {dst}")
                    shutil.copy2(src, dst)
                    copied.append(item)
                    continue
                if dst.exists() or dst.is_symlink():
                    _remove_path_safe(dst)
                if src.is_dir():
                    shutil.copytree(src, dst)
                else:
                    shutil.copy2(src, dst)
                copied.append(item)
            if upgrade and (source_root / "manual").is_dir():
                for legacy_name in LEGACY_ROOT_MANUALS:
                    legacy_path = target_dir / legacy_name
                    if legacy_path.is_file() and not _is_link_or_junction(legacy_path, expected_root=target_dir):
                        legacy_path.unlink()
                        cleaned_legacy_manuals.append(legacy_name)
            added_ignores = update_gitignore(target_dir)
            patched_hooks = adjust_hooks_python(target_dir)
            if upgrade:
                reapplied_setup = _reapply_saved_setup_on_upgrade(target_dir)
                reapplied_placeholders = _reapply_saved_placeholders_on_upgrade(target_dir)
        except Exception:
            if (upgrade or force) and backup_dir is not None:
                _restore_upgrade_backup(target_dir, backup_dir)
                label = "Upgrade" if upgrade else "Force Install"
                print(
                    f"[{label} Rolled Back] Restored pre-operation snapshot from "
                    f"{backup_dir.relative_to(target_dir).as_posix()} after error."
                )
            raise

    tag = "[Upgrade OK]" if upgrade else "[Install OK]"
    print(f"{tag} Updated {target_dir}: {', '.join(copied)}")
    if backup_dir is not None:
        print(
            f"[Backup] Saved rollback-compatible SHA-256 snapshot to "
            f"{backup_dir.relative_to(target_dir).as_posix()}"
        )
    if preserved_notes:
        sample_preserved = ", ".join(preserved_notes[:6])
        extra_preserved = f" (+{len(preserved_notes) - 6} more)" if len(preserved_notes) > 6 else ""
        print(
            f"[Preserved] Kept user state ({len(preserved_notes)} item(s)): "
            f"{sample_preserved}{extra_preserved}"
        )
    if cleaned_legacy_manuals:
        print(
            f"[Migrated] Removed legacy root manual(s) now consolidated under manual/ "
            f"(previous copies saved in backup): {', '.join(cleaned_legacy_manuals)}"
        )
    if skipped_dynamic_hooks:
        backup_hint = (
            f"{backup_dir.relative_to(target_dir).as_posix()}/files/.agents/scripts/workflow_hooks.py"
            if backup_dir is not None
            else "your backup snapshot"
        )
        print(
            f"[Upgrade Warning] Dynamic (non-literal) {', '.join(skipped_dynamic_hooks)} in workflow_hooks.py "
            f"could not be auto-migrated. Review and re-apply manually from {backup_hint}."
        )
    if reapplied_setup:
        print("[Setup] Automatically re-applied saved language, profile, and protected source dir from .agents/ck/context.json.")
    if reapplied_placeholders > 0:
        print(f"[Setup] Automatically re-applied {reapplied_placeholders} saved placeholder value(s) from .agents/ck/context.json.")
    if upgrade:
        remaining_tokens = _find_remaining_active_placeholders_after_upgrade(target_dir)
        _record_post_upgrade_placeholder_state(target_dir, remaining_tokens, new_version)
        if remaining_tokens:
            sample_tokens = ", ".join(remaining_tokens[:6])
            extra = f" (+{len(remaining_tokens) - 6} more)" if len(remaining_tokens) > 6 else ""
            print(
                f"[Placeholder Notice] {len(remaining_tokens)} active placeholder(s) remain after upgrade ({sample_tokens}{extra}). "
                "Open your Antigravity chat to follow the interactive placeholder guidance menu (triggered automatically via SessionStart), "
                "or run `python .agents/scripts/workflow_ops.py check-placeholders --guide` / `scan-project --apply`."
            )
    if added_ignores:
        print(f"[Gitignore] Added entries: {', '.join(added_ignores)}")
    if patched_hooks:
        print("[Hooks] Adjusted .agents/hooks.json Python launcher command.")

    if not skip_verify:
        verifier = target_dir / ".agents" / "scripts" / "verify_workflow.py"
        if verifier.is_file():
            proc = subprocess.run([sys.executable, str(verifier)], cwd=str(target_dir), check=False)
            if proc.returncode != 0:
                print(f"[Verify FAIL] verify_workflow.py exited with code {proc.returncode}")
                return proc.returncode

    if upgrade:
        plugin_dir = Path.home() / ".gemini" / "config" / "plugins" / "context-meter"
        plugin_hint = (
            " Also refresh the Context Memory Usage sidecar plugin: "
            "python .agents/scripts/workflow_ops.py install-context-plugin"
            if plugin_dir.is_dir()
            else ""
        )
        print(
            "[Next Step] Upgrade complete! Review changes or run: "
            "python .agents/scripts/workflow_ops.py inspect --mode quick."
            f"{plugin_hint}"
        )
    else:
        print(
            "[Next Step] Open this folder in Antigravity for the interactive Initial Setup Wizard "
            "(language, task profile: coding|visual-video|docs-data|all-in-one, optional .diff saving, "
            "optional Auto systems: minimal|balanced|full|custom — plus Tier 2 swarm pool/criteria when auto_swarm is enabled), "
            "or run: python .agents/scripts/workflow_ops.py setup --lang \"English\" --profile coding --save-diff on --auto-preset balanced. "
            "On existing projects, run: python .agents/scripts/workflow_ops.py scan-project [--apply] to auto-populate project metadata. "
            "Once installation is complete, use /plan to begin project planning, or /grill-me to elicit requirements step-by-step."
        )
    return 0


class _HttpsOnlyRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str) -> Any:
        parsed = urllib.parse.urlparse(newurl)
        if parsed.scheme.lower() != "https" or not parsed.netloc:
            raise ValueError(f"Refusing non-HTTPS redirect target: {newurl}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def parse_sha256sums_text(text: str, archive_name: str = REPO_ARCHIVE_NAME) -> str:
    expected_name = archive_name.strip()
    if not expected_name:
        raise ValueError("archive_name must be non-empty.")
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            continue
        digest, raw_file = parts[0].strip(), parts[1].strip()
        if raw_file.startswith("*"):
            raw_file = raw_file[1:].strip()
        if raw_file == expected_name:
            if not SHA256_HEX_RE.match(digest):
                raise ValueError(f"Invalid SHA-256 format in SHA256SUMS.txt for {expected_name}: {digest!r}")
            return digest.lower()
    raise ValueError(f"Archive entry '{expected_name}' not found in SHA256SUMS.txt.")


def _fetch_https_bytes(url: str, timeout: int = 30, max_bytes: int = MAX_DOWNLOAD_BYTES) -> bytes:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme.lower() != "https" or not parsed.netloc:
        raise ValueError(f"Refusing non-HTTPS archive URL: {url}")
    opener = urllib.request.build_opener(_HttpsOnlyRedirectHandler())
    req = urllib.request.Request(url, headers={"User-Agent": "Antigravity-Workflow-Installer/1.0"})
    buf = bytearray()
    with opener.open(req, timeout=timeout) as resp:
        final_parsed = urllib.parse.urlparse(resp.geturl())
        if final_parsed.scheme.lower() != "https":
            raise ValueError(f"Refusing non-HTTPS final archive URL: {resp.geturl()}")
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            buf.extend(chunk)
            if len(buf) > max_bytes:
                raise ValueError(f"Downloaded archive exceeds size limit ({max_bytes} bytes).")
    return bytes(buf)


def fetch_release_sha256(
    url: str = REPO_SHA256SUMS_URL,
    archive_name: str = REPO_ARCHIVE_NAME,
    timeout: int = 30,
) -> str:
    raw = _fetch_https_bytes(url, timeout=timeout, max_bytes=65536)
    return parse_sha256sums_text(raw.decode("utf-8", errors="strict"), archive_name=archive_name)


def download_zip(
    url: str = REPO_ZIP_URL,
    timeout: int = 30,
    max_bytes: int = MAX_DOWNLOAD_BYTES,
    expected_sha256: Optional[str] = None,
    fallback_url: Optional[str] = None,
) -> bytes:
    if expected_sha256 is not None and not SHA256_HEX_RE.match(expected_sha256.strip()):
        raise ValueError("expected_sha256 must be a valid 64-character hex string.")

    try:
        data = _fetch_https_bytes(url, timeout=timeout, max_bytes=max_bytes)
    except urllib.error.HTTPError as exc:
        if exc.code == 404 and fallback_url and expected_sha256 is None:
            print(
                f"[Installer] Release asset not ready (HTTP 404 at {url}); falling back to tag archive {fallback_url}.",
                file=sys.stderr,
            )
            data = _fetch_https_bytes(fallback_url, timeout=timeout, max_bytes=max_bytes)
        else:
            raise

    if expected_sha256 is not None:
        actual_sha = hashlib.sha256(data).hexdigest()
        if actual_sha.lower() != expected_sha256.strip().lower():
            raise ValueError(f"Archive SHA-256 mismatch: expected {expected_sha256}, got {actual_sha}")
    return data


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Install Antigravity Agent Workflow directly into a project folder."
    )
    parser.add_argument("--target", default=".", help="Target project folder (default: current directory)")
    parser.add_argument("--url", default=REPO_ZIP_URL, help="HTTPS archive ZIP URL (defaults to immutable GitHub Release asset matching SHA256SUMS.txt)")
    parser.add_argument("--sha256", default=None, help="Optional expected 64-hex SHA-256 checksum for the archive")
    parser.add_argument(
        "--verify-release",
        action="store_true",
        help="Fetch SHA256SUMS.txt from the matching GitHub Release and enforce fail-closed SHA-256 verification",
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--upgrade",
        action="store_true",
        help="Safely upgrade an existing installation: saves SHA-256 rollback-compatible backup to backup/<ts>_workflow_upgrade/, preserves AGENTS.md, .agents/ck/, artifacts/, Ref/, project-tasks/SKILL.md, custom rules/agents, alert-stop-gate, and custom hook policies",
    )
    mode_group.add_argument(
        "--force",
        action="store_true",
        help="Clean overwrite of existing AGENTS.md, .agents/, and manual/ (preserves existing files in artifacts/ and Ref/)",
    )
    parser.add_argument("--skip-verify", action="store_true", help="Skip post-install verify_workflow.py check")
    parser.add_argument(
        "--allow-unverified-scripts",
        action="store_true",
        help="Allow executing extracted post-install/upgrade scripts when using a custom --url without --sha256",
    )
    args = parser.parse_args(argv)

    effective_sha256: Optional[str] = args.sha256.strip() if isinstance(args.sha256, str) and args.sha256.strip() else None
    if args.verify_release:
        if args.url != REPO_ZIP_URL:
            raise ValueError(
                "--verify-release can only be used with the default release archive URL (pass --sha256 with custom --url)."
            )
        release_sha = fetch_release_sha256()
        if effective_sha256 is not None and effective_sha256.lower() != release_sha.lower():
            raise ValueError(
                f"Provided --sha256 ({effective_sha256}) does not match release SHA256SUMS.txt ({release_sha})."
            )
        effective_sha256 = release_sha

    is_custom_unverified = args.url != REPO_ZIP_URL and not effective_sha256 and not args.allow_unverified_scripts
    if is_custom_unverified and args.upgrade:
        raise ValueError(
            "Refusing --upgrade from custom --url without --sha256 (pass --sha256 or --allow-unverified-scripts)."
        )
    effective_skip_verify = args.skip_verify or is_custom_unverified
    if is_custom_unverified and not args.skip_verify:
        print(
            "[Security] Custom --url provided without --sha256: skipping automatic execution of extracted verify_workflow.py "
            "(pass --sha256 or --allow-unverified-scripts to run it).",
            file=sys.stderr,
        )

    fallback = REPO_FALLBACK_TAG_ZIP_URL if (args.url == REPO_ZIP_URL and effective_sha256 is None) else None
    zip_bytes = download_zip(args.url, expected_sha256=effective_sha256, fallback_url=fallback)
    return install_from_zip_bytes(
        zip_bytes,
        target_dir=Path(args.target),
        force=args.force,
        upgrade=args.upgrade,
        skip_verify=effective_skip_verify,
        expected_sha256=effective_sha256,
    )


if __name__ == "__main__":
    raise SystemExit(main())
