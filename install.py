#!/usr/bin/env python3
from __future__ import annotations

import argparse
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
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from typing import Any, Iterable, List, Optional, Tuple

REPO_VERSION = "v1.13.3"
REPO_ZIP_URL = (
    "https://github.com/strongerea-ops/"
    f"Antigravity-Agent-Workflow-with-Auto-Swarm/archive/refs/tags/{REPO_VERSION}.zip"
)
WORKFLOW_ITEMS = ("AGENTS.md", ".agents", "artifacts", "QUICK_GUIDE_EN.md", "QUICK_GUIDE_TH.md", "MANUAL_EN.md", "MANUAL_TH.md")
MERGE_ONLY_ITEMS = ("artifacts",)
PROTECTED_EXISTING = ("AGENTS.md", ".agents", "QUICK_GUIDE_EN.md", "QUICK_GUIDE_TH.md", "MANUAL_EN.md", "MANUAL_TH.md")
GITIGNORE_ENTRIES = ("backup/", ".agents/ck/last_alert.log", ".env")
MAX_DOWNLOAD_BYTES = 25 * 1024 * 1024
MAX_ZIP_FILES = 500
MAX_EXTRACTED_BYTES = 50 * 1024 * 1024
MIN_PYTHON_VERSION: Tuple[int, int] = (3, 10)
SHA256_HEX_RE = re.compile(r"^[0-9a-fA-F]{64}$")
LEADING_PYTHON_RE = re.compile(r"^python(\s+)")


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


def _merge_directory_missing(src_dir: Path, dst_dir: Path) -> None:
    if dst_dir.is_symlink():
        raise ValueError(f"Refusing to install into symlinked directory: {dst_dir}")
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst_root = dst_dir.resolve()
    for src_item in sorted(src_dir.rglob("*")):
        rel = src_item.relative_to(src_dir)
        dst_item = dst_dir / rel
        if dst_item.is_symlink():
            if src_item.is_dir():
                raise ValueError(f"Refusing to traverse symlinked directory during merge: {dst_item}")
            continue
        parent_cursor = dst_dir
        for part in rel.parts[:-1]:
            parent_cursor = parent_cursor / part
            if parent_cursor.is_symlink():
                raise ValueError(f"Refusing to traverse symlinked directory during merge: {parent_cursor}")
        if src_item.is_dir():
            dst_item.mkdir(parents=True, exist_ok=True)
            continue
        if dst_item.exists():
            continue
        dst_item.parent.mkdir(parents=True, exist_ok=True)
        if dst_root != dst_item.parent.resolve() and dst_root not in dst_item.parent.resolve().parents:
            raise ValueError(f"Refusing merge write outside destination root: {dst_item}")
        shutil.copy2(src_item, dst_item)


def _remove_path_safe(path: Path) -> None:
    if path.is_symlink() or not path.is_dir():
        path.unlink()
    else:
        shutil.rmtree(path)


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
        if not _python_meets_min_version("python") and _python_meets_min_version("python3"):
            replacement_cmd = "python3"
    else:
        if not _python_meets_min_version("python") and _command_meets_min_version(["py", "-3"]):
            replacement_cmd = "py -3"
    if not replacement_cmd:
        return False
    data = json.loads(hooks_file.read_text(encoding="utf-8"))
    if not _rewrite_hook_commands(data, replacement_cmd=replacement_cmd):
        return False
    hooks_file.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return True


def install_from_zip_bytes(
    zip_bytes: bytes,
    target_dir: Path,
    force: bool = False,
    skip_verify: bool = False,
    expected_sha256: Optional[str] = None,
) -> int:
    if expected_sha256 is not None:
        cleaned_sha = expected_sha256.strip()
        if not SHA256_HEX_RE.match(cleaned_sha):
            raise ValueError("expected_sha256 must be a valid 64-character hex string.")
        actual_sha = hashlib.sha256(zip_bytes).hexdigest()
        if actual_sha.lower() != cleaned_sha.lower():
            raise ValueError(f"Archive SHA-256 mismatch: expected {cleaned_sha}, got {actual_sha}")

    target_dir = target_dir.resolve()
    target_dir.mkdir(parents=True, exist_ok=True)

    conflicts = [
        name
        for name in PROTECTED_EXISTING
        if (target_dir / name).exists() or (target_dir / name).is_symlink()
    ]
    if conflicts and not force:
        joined = ", ".join(conflicts)
        print(
            f"[Install Aborted] Existing workflow files detected ({joined}) in {target_dir}. "
            "Re-run with --force to overwrite (existing files inside artifacts/ are always preserved)."
        )
        return 1

    with tempfile.TemporaryDirectory() as tmp:
        extract_dir = Path(tmp)
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
            _safe_extract_zip(zf, extract_dir)
        source_root = _find_extracted_root(extract_dir)

        copied: List[str] = []
        for item in WORKFLOW_ITEMS:
            src = source_root / item
            dst = target_dir / item
            if not src.exists():
                continue
            if item in MERGE_ONLY_ITEMS and src.is_dir():
                if dst.is_symlink():
                    raise ValueError(f"Refusing to install into symlinked {item}/ directory: {dst}")
                if dst.exists() and not dst.is_dir():
                    raise ValueError(f"Existing non-directory path conflicts with {item}/: {dst}")
                _merge_directory_missing(src, dst)
                copied.append(item)
                continue
            if dst.exists() or dst.is_symlink():
                _remove_path_safe(dst)
            if src.is_dir():
                shutil.copytree(src, dst)
            else:
                shutil.copy2(src, dst)
            copied.append(item)

    added_ignores = update_gitignore(target_dir)
    patched_hooks = adjust_hooks_python(target_dir)

    print(f"[Install OK] Installed into {target_dir}: {', '.join(copied)}")
    if added_ignores:
        print(f"[Gitignore] Added entries: {', '.join(added_ignores)}")
    if patched_hooks:
        print("[Hooks] Adjusted .agents/hooks.json to use python3.")

    if not skip_verify:
        verifier = target_dir / ".agents" / "scripts" / "verify_workflow.py"
        if verifier.is_file():
            proc = subprocess.run([sys.executable, str(verifier)], cwd=str(target_dir), check=False)
            if proc.returncode != 0:
                print(f"[Verify FAIL] verify_workflow.py exited with code {proc.returncode}")
                return proc.returncode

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


def download_zip(
    url: str = REPO_ZIP_URL,
    timeout: int = 30,
    max_bytes: int = MAX_DOWNLOAD_BYTES,
    expected_sha256: Optional[str] = None,
) -> bytes:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme.lower() != "https" or not parsed.netloc:
        raise ValueError(f"Refusing non-HTTPS archive URL: {url}")
    if expected_sha256 is not None and not SHA256_HEX_RE.match(expected_sha256.strip()):
        raise ValueError("expected_sha256 must be a valid 64-character hex string.")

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

    data = bytes(buf)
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
    parser.add_argument("--url", default=REPO_ZIP_URL, help="HTTPS archive ZIP URL (pin a tag/commit URL for immutable installs)")
    parser.add_argument("--sha256", default=None, help="Optional expected 64-hex SHA-256 checksum for the archive")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing AGENTS.md, .agents/, QUICK_GUIDE_*.md, and MANUAL_*.md (preserves existing files in artifacts/)",
    )
    parser.add_argument("--skip-verify", action="store_true", help="Skip post-install verify_workflow.py check")
    args = parser.parse_args(argv)

    zip_bytes = download_zip(args.url, expected_sha256=args.sha256)
    return install_from_zip_bytes(
        zip_bytes,
        target_dir=Path(args.target),
        force=args.force,
        skip_verify=args.skip_verify,
        expected_sha256=args.sha256,
    )


if __name__ == "__main__":
    raise SystemExit(main())
