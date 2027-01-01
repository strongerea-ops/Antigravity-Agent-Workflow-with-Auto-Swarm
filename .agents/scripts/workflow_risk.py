#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Portable Agent Workflow — 3-Tier Command Risk Engine & Anti-Quick-Fix Diff Gate
Provides deterministic Red/Amber/Green shell command classification with plain-language
4-part guidance (what it does, risk, dry-run alternative, rollback plan), PreToolUse Red
patterns, and Anti-Quick-Fix diff auditing across 5 shortcut anti-patterns.
Pure Python 3.10+ Standard Library only.
"""

from __future__ import annotations

import ast
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

CODE_EXTENSIONS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
    ".go", ".rs", ".java", ".kt", ".cs", ".rb", ".php", ".sh", ".ps1",
}

_PIPE_SHELL_WRAPPERS = (
    r"(?:(?:"
    r"(?:[A-Za-z0-9_./\\-]*[\\/])?(?:sudo|env)"
    r"|[A-Za-z_][A-Za-z0-9_]*=\S+"
    r"|--[A-Za-z0-9_-]+(?:=\S+)?"
    r"|-[ugChprtTUaDR]\s+(?!(?:[A-Za-z0-9_./\\-]*[\\/])?(?:sudo|env|(?:ba|z|da|k|a)?sh|pwsh|powershell(?:\.exe)?)\b|-)[A-Za-z0-9_./-]+"
    r"|-[A-Za-z0-9]+"
    r")\s+)*"
)

REMOTE_PIPE_EXEC_RE = re.compile(
    r"(?:"
    rf"\b(?:curl|wget)\b[^\n;&|]*\|\s*{_PIPE_SHELL_WRAPPERS}(?:[A-Za-z0-9_./\\-]*[\\/])?(?:ba|z|da|k|a)?sh\b"
    rf"|\b(?:curl|wget)\b[^\n;&|]*\|\s*{_PIPE_SHELL_WRAPPERS}(?:[A-Za-z0-9_./\\-]*[\\/])?(?:pwsh|powershell)(?:\.exe)?\b"
    r"|\b(?:iex|invoke-expression)\b[^\n;&|]*\b(?:irm|iwr|invoke-restmethod|invoke-webrequest)\b"
    r"|\b(?:irm|iwr|invoke-restmethod|invoke-webrequest)\b[^\n;&|]*\|\s*(?:iex|invoke-expression)\b"
    r")",
    re.IGNORECASE,
)

_GIT_OPT_PREFIX = (
    r"(?:\s+(?:"
    r"-[Cc](?:\s+(?:\"[^\"]*\"|'[^']*'|\S+)|(?:\"[^\"]*\"|'[^']*'|\S+))"
    r"|-[pP]\b"
    r"|--(?:git-dir|work-tree|namespace|super-prefix|exec-path|config-env|attr-source)(?:=(?:\"[^\"]*\"|'[^']*'|\S+)|\s+(?:\"[^\"]*\"|'[^']*'|\S+))"
    r"|--[a-z-]+(?:=(?:\"[^\"]*\"|'[^']*'|\S+))?"
    r"))*"
)

GIT_UNLEASED_FORCE_PUSH_RE = re.compile(
    rf"\bgit(?:\.exe)?{_GIT_OPT_PREFIX}\s+push\b[^\n;&|]*(?:--force(?=$|[\s;&|)'\"`])|(?<![\w-])-[a-zA-Z]*f[a-zA-Z]*(?=$|[\s;&|)'\"`])|\s['\"]?\+[A-Za-z0-9_./:-]+['\"]?|\s['\"]?[^\s;&|'\"]*:\+[A-Za-z0-9_./-]+['\"]?)",
    re.IGNORECASE,
)

_RM_RECURSIVE_FORCE_COMBO = (
    r"(?:"
    r"(?:[^\n;&|]*\s-(?:[a-zA-Z]*r[a-zA-Z]*f|[a-zA-Z]*f[a-zA-Z]*r)[a-zA-Z]*(?=$|[\s;&|)'\"`]))"
    r"|(?:(?=[^\n;&|]*\s(?:-[a-zA-Z]*[rR][a-zA-Z]*|--recursive)(?=$|[\s;&|)'\"`]))(?=[^\n;&|]*\s(?:-[a-zA-Z]*f[a-zA-Z]*|--force)(?=$|[\s;&|)'\"`]))[^\n;&|]*)"
    r")"
)
_RM_CATASTROPHIC_TARGET = r"['\"]?(?:/\*?|~(?:/\*?)?|\$HOME(?:/\*?)?)['\"]?(?=$|[\s;&|)'\"`])"
_PS_CATASTROPHIC_TARGET = r"['\"]?(?:/|\\|[A-Za-z]:[\\/]\*?|~(?:/\*?|\\\*?)?|\$HOME(?:/\*?|\\\*?)?|\$env:USERPROFILE(?:/\*?|\\\*?)?)['\"]?(?=$|[\s;&|)'\"`])"

CATASTROPHIC_DELETE_RE = re.compile(
    rf"(?:"
    rf"\brm\b(?=[^\n;&|]*\s{_RM_CATASTROPHIC_TARGET}){_RM_RECURSIVE_FORCE_COMBO}"
    rf"|\b(?:remove-item|ri)\b(?=[^\n;&|]*\s{_PS_CATASTROPHIC_TARGET})(?=[^\n;&|]*-recurse\b)(?=[^\n;&|]*-force\b)[^\n;&|]*"
    rf")",
    re.IGNORECASE,
)

_FILE_REDIRECT_PAT = (
    r"(?<![<>-])(?:>>|>\||>(?!&(?:[0-9]+|-)(?=$|[\s;|&)]))(?!=)(?![\])])"
    r"(?!\s*-?\d+(?:\.\d+)?(?=$|[\s)\]}:;,'\"&|])))"
)
_SED_INPLACE_PAT = r"\bsed\b[^\n;|&]*\s(?:-[nErzsu]*i\S*|--in-place(?:=\S*)?\b)"
_OPEN_WRITE_MODE_PAT = r"['\"](?:[rwa]\+?|\+?[wa]|x)[bt]?['\"]"
_GIT_BRANCH_CREATE_OPT = (
    r"(?:-(?:[a-zA-Z]*[qvfFt]|vv)\b"
    r"|--(?:quiet|verbose|force|track|no-track|create-reflog|no-color|no-column|all|remotes|color=\S+|column=\S+|abbrev=\S+))"
)
GIT_BRANCH_CREATE_RE = re.compile(
    rf"\bgit(?:\.exe)?{_GIT_OPT_PREFIX}\s+(?:"
    rf"checkout\s+(?:[^\n;|&]*\s)?(?:-[a-zA-Z]*[bB]\S*|--orphan\b)"
    rf"|switch\s+(?:[^\n;|&]*\s)?(?:-[a-zA-Z]*[cC]\S*|--create\b|--force-create\b|--orphan\b)"
    rf"|worktree\s+add\b[^\n;|&]*\s(?:-[a-zA-Z]*[bB]\S*|--orphan\b)"
    rf"|branch\s+(?:[^\n;|&]*\s)?(?:-[a-zA-Z]*[cC]\b|--copy\b)"
    rf"|branch(?:\s+{_GIT_BRANCH_CREATE_OPT})*\s+(?:['\"](?![-`])[A-Za-z0-9_./:-]+['\"]|(?![-`])[A-Za-z0-9_./:-]+)(?=$|[\s;&|)'\"])"
    rf")",
    re.IGNORECASE,
)
_PROTECTED_TARGET_PAT = (
    r"(?:(?:^|(?<=[\s/\\'\"=>|]))AGENTS\.md\b"
    r"|(?:^|(?<=[\s/\\'\"=>|]))\.agents[\\/]+(?:rules|agents|skills|scripts|workflows|templates|hooks\.json|version\.json)(?:[\\/:]|$|\s|['\"*):;|&])"
    r"|(?:^|(?<=[\s/\\'\"=>|]))\.agents[\\/]+ck[\\/]+context\.json\b"
    r"|(?:^|(?<=[\s/\\'\"=>|]))hooks\.json\b"
    r"|(?:^|(?<=[\s/\\'\"=>|]))\.agents(?:[\\/]*\*?)(?=$|[\s'\";|&):])"
    r"|(?:^|(?<=[\s/\\'\"=>|]))backup(?:[\\/]+[^\s'\"|;&)]*|[\\/]*\*?(?=$|[\s'\";|&):])))"
)
_PROTECTED_QUOTED_PATH_INNER = (
    r"(?:AGENTS\.md"
    r"|\.agents(?:[\\/](?:(?:rules|agents|skills|scripts|workflows|templates)(?:[\\/][^'\"]*)?|ck[\\/]context\.json|hooks\.json|version\.json))?"
    r"|\.agents[\\/]*"
    r"|hooks\.json"
    r"|backup(?:[\\/][^'\"]*)?)"
)
_PROTECTED_PATH_CALL_ARG = (
    r"(?:['\"](?:[^'\"]*[\\/])?" + _PROTECTED_QUOTED_PATH_INNER + r"['\"]"
    r"|['\"](?:[^'\"]*[\\/])?\.agents['\"]\s*(?:,|\)\s*/)\s*['\"](?:rules|agents|skills|scripts|workflows|templates|hooks\.json|version\.json)['\"][^)]*"
    r"|['\"](?:[^'\"]*[\\/])?\.agents['\"]\s*(?:,\s*['\"]ck['\"]\s*,\s*|\)\s*/\s*['\"]ck['\"]\s*/\s*)['\"]context\.json['\"][^)]*"
    r"|['\"](?:[^'\"]*[\\/])?\.agents[\\/]+ck['\"]\s*(?:,|/|\)\s*/)\s*['\"]context\.json['\"][^)]*"
    r"|['\"](?:[^'\"]*[\\/])?backup['\"](?:\s*,[^)]*)?)"
)
PROTECTED_WORKFLOW_MUTATION_RE = re.compile(
    r"(?:"
    r"(?:(?:^|(?<=[\s;|&(]))(?:set-content|add-content|out-file|clear-content|remove-item|move-item|rename-item|copy-item|new-item|sc|ac|clc|ni|cpi|rni|rm|del|erase|rd|rmdir|ri|mv|ren|mi|cp|tee)\b|"
    + _SED_INPLACE_PAT
    + r"|"
    + _FILE_REDIRECT_PAT
    + r")[^\n;|&]*"
    + _PROTECTED_TARGET_PAT
    + r"|\bfind\b[^\n;|&]*"
    + _PROTECTED_TARGET_PAT
    + r"[^\n;|&]*(?<=\s)-delete\b"
    + rf"|\bgit(?:\.exe)?{_GIT_OPT_PREFIX}\s+checkout\s+(?![-])[A-Za-z0-9_./:~^{{}}-]+\s+[^\n;|&]*(?:AGENTS\.md\b|\.agents(?:[\\/](?:rules|agents|skills|scripts|workflows|templates|hooks\.json|version\.json|ck[\\/]context\.json)\b|[\\/]*$|\s|:)|backup(?:[\\/]|$|\s|:)|Ref(?:[\\/]|$|\s|:)|artifacts(?:[\\/]|$|\s|:))"
    + r"|(?:(?:^|(?<=[\s/\\'\"=>|]))AGENTS\.md\b|(?:^|(?<=[\s/\\'\"=>|]))\.agents(?:[\\/]+(?:rules|agents|skills|scripts|workflows|templates|hooks\.json|version\.json|ck[\\/]context\.json)(?:[\\/][^\n;|&]*)?)?|(?:^|(?<=[\s/\\'\"=>|]))backup(?:[\\/][^\n;|&]*)?)[^\n;&]*\|\s*(?:(?:xargs\b[^\n;|&]*\s+)?(?:rm|del|mv|cp)\b|(?:remove-item|move-item|rename-item|clear-content|set-content|out-file|sc|ac|clc|ni|cpi|rni|rm|del|ri|mv)\b)"
    + r"|(?:pathlib\.)?Path\s*\([^)]*" + _PROTECTED_PATH_CALL_ARG + r"[^)]*\)\s*\.\s*(?:write_text|write_bytes|unlink|rmdir|rename|replace|open\s*\([^)]*(?:mode\s*=\s*)?" + _OPEN_WRITE_MODE_PAT + r")"
    + r"|\.rename\s*\([^)]*" + _PROTECTED_PATH_CALL_ARG
    + r"|\.\s*replace\s*\(\s*(?:(?:(?:pathlib\.)?(?:Posix|Windows|Pure)?Path|os\.path\.join)\s*\([^\n]*?" + _PROTECTED_PATH_CALL_ARG + r"|[^,\n)]*" + _PROTECTED_PATH_CALL_ARG + r"[^,\n)]*\))"
    + r"|open\s*\([^)]*" + _PROTECTED_PATH_CALL_ARG + r"\s*,\s*(?:mode\s*=\s*)?" + _OPEN_WRITE_MODE_PAT
    + r"|(?:os\.(?:remove|unlink|rmdir|replace|rename|truncate)|shutil\.(?:rmtree|copy|copy2|copyfile|copytree|move))\s*\([^\n)]*" + _PROTECTED_PATH_CALL_ARG
    + r"|\[(?:System\.)?IO\.(?:File|Directory)\]::(?:Write\w*|Append\w*|Create\w*|OpenWrite|Delete|Move|Copy|Replace)\s*\([^\n]*" + _PROTECTED_PATH_CALL_ARG
    + r"|(?:require\s*\(\s*['\"](?:node:)?fs(?:/promises)?['\"]\s*\)|\bfs(?:\.promises)?)\.(?:writeFile|appendFile|unlink|rm|rmdir|rename|copyFile|cp|truncate)(?:Sync)?\s*\([^\n]*" + _PROTECTED_PATH_CALL_ARG
    + r")",
    re.IGNORECASE,
)

PRETOOL_RED_COMMAND_PATTERNS: Tuple[Tuple[str, re.Pattern[str], str], ...] = (
    (
        "remote_pipe_exec",
        REMOTE_PIPE_EXEC_RE,
        "Blocked: Piping remote scripts directly into a shell (curl/wget | sh/bash or irm | iex) is prohibited. Download, inspect, and verify checksums first.",
    ),
    (
        "destructive_git",
        GIT_UNLEASED_FORCE_PUSH_RE,
        "Blocked: Unleased git push --force / -f can silently erase remote history. Use git push --force-with-lease only after explicit /approve.",
    ),
    (
        "catastrophic_delete",
        CATASTROPHIC_DELETE_RE,
        "Blocked: Catastrophic recursive deletion targeting filesystem root or home directory is prohibited.",
    ),
)

_RISK_RULES: Tuple[Dict[str, Any], ...] = (
    {
        "rule_id": "RED-remote-pipe-exec",
        "tier": "red",
        "category": "remote_execution",
        "pattern": REMOTE_PIPE_EXEC_RE,
        "what_it_does": "Downloads remote content from the internet and executes it immediately in your shell.",
        "risk_impact": "Arbitrary code execution with no chance to review or verify integrity; a compromised URL or MITM can takeover your machine.",
        "dry_run_alternative": "Download to a file first (`curl -fsSL <url> -o installer.sh`), inspect the file, and verify its SHA-256 checksum.",
        "rollback_plan": "Stop execution; if already run, audit modified files/PATH/shell profiles and rotate exposed credentials.",
    },
    {
        "rule_id": "RED-git-force-push",
        "tier": "red",
        "category": "git_history",
        "pattern": GIT_UNLEASED_FORCE_PUSH_RE,
        "what_it_does": "Force-overwrites a remote Git branch without checking if teammates pushed newer commits.",
        "risk_impact": "Permanently discards remote commits pushed by others or CI without warning.",
        "dry_run_alternative": "Run `git fetch && git log --oneline HEAD..origin/<branch>` and preview with `git push --dry-run --force-with-lease`.",
        "rollback_plan": "Recover overwritten commit SHA via `git reflog` or remote PR/event logs and push it back to a recovery branch.",
    },
    {
        "rule_id": "RED-destructive-git-reset",
        "tier": "red",
        "category": "git_history",
        "pattern": re.compile(
            rf"\bgit(?:\.exe)?{_GIT_OPT_PREFIX}\s+(?:reset\s+[^\n;&|]*--hard\b|clean\s+[^\n;&|]*(?:-[a-zA-Z]*f|--force\b)|checkout(?:\s+[^\n;&|]*)?\s+(?:--\s+\S+|\.(?:\s|$))|restore\b)",
            re.IGNORECASE,
        ),
        "what_it_does": "Discards uncommitted working-tree changes or permanently deletes untracked files.",
        "risk_impact": "Uncommitted work cannot be recovered from Git once overwritten or deleted.",
        "dry_run_alternative": "Run `git status --short`, `git diff`, or `git clean -nd` to preview affected files without modifying anything.",
        "rollback_plan": "Restore from Pre-Action Backup (`workflow_ops.py rollback --backup <dir> --apply`) if backed up; untracked deletions are otherwise irreversible.",
    },
    {
        "rule_id": "RED-catastrophic-delete",
        "tier": "red",
        "category": "filesystem",
        "pattern": CATASTROPHIC_DELETE_RE,
        "what_it_does": "Recursively deletes files starting at the filesystem root or home directory.",
        "risk_impact": "Destroys the operating system, user documents, and all local repositories.",
        "dry_run_alternative": "Target a specific relative subfolder and list contents first (`ls <subdir>` or `Get-ChildItem <subdir>`).",
        "rollback_plan": "Restore from external/OS backups; local undo is not possible.",
    },
    {
        "rule_id": "RED-artifacts-or-ref-delete",
        "tier": "red",
        "category": "workflow_protection",
        "pattern": re.compile(
            r"(?:"
            r"(?:^|(?<=[\s;|&(]))(?:remove-item|rm|del|erase|rd|rmdir|ri)\b[^\n;|&]*\b(?:artifacts|ref)(?:[\\/*?:]|$|\s|['\"])"
            rf"|\bgit(?:\.exe)?{_GIT_OPT_PREFIX}\s+rm\b[^\n;|&]*\b(?:artifacts|ref)(?:[\\/*?:]|$|\s|['\"])"
            r"|\bfind\b[^\n;|&]*\b(?:artifacts|ref)(?:[\\/*?:]|$|\s|['\"])[^\n;|&]*(?<=\s)-delete\b"
            r")",
            re.IGNORECASE,
        ),
        "what_it_does": "Deletes user-managed documents under `artifacts/` or external references under `Ref/`.",
        "risk_impact": "Violates workflow artifact-retention guardrails and destroys audit history or user reference materials.",
        "dry_run_alternative": "List files read-only (`Get-ChildItem artifacts/` or `ls Ref/`) and ask the user how they want to handle outdated docs.",
        "rollback_plan": "Restore from Git or OS recycle bin/backup if available.",
    },
    {
        "rule_id": "AMBER-git-branch-create",
        "tier": "amber",
        "category": "git_history",
        "pattern": GIT_BRANCH_CREATE_RE,
        "what_it_does": "Creates, copies, or renames a Git branch or worktree branch.",
        "risk_impact": "Can fragment local working state away from the tracked branch unless explicitly requested.",
        "dry_run_alternative": "Inspect existing branches read-only with `git branch --list` or `git status --short`; confirm before creating a branch.",
        "rollback_plan": "If created accidentally, confirm clean state before running `git branch -d <branch>` after explicit user review.",
    },
    {
        "rule_id": "RED-protected-workflow-mutation",
        "tier": "red",
        "category": "workflow_protection",
        "pattern": PROTECTED_WORKFLOW_MUTATION_RE,
        "what_it_does": "Mutates or deletes protected workflow files (`AGENTS.md`, `.agents/`, `hooks.json`, `.agents/ck/context.json`, or `backup/`).",
        "risk_impact": "Bypasses Pre-Action Backup and `/approve` guardrails or corrupts workflow configuration and hooks.",
        "dry_run_alternative": "Inspect target files read-only, create a Pre-Action Backup (`workflow_ops.py backup`), and use approved edit tools.",
        "rollback_plan": "Restore from Pre-Action Backup (`workflow_ops.py rollback --backup <dir> --apply`).",
    },
    {
        "rule_id": "AMBER-sql-destructive-ddl",
        "tier": "amber",
        "category": "database",
        "pattern": re.compile(
            r"\b(?:DROP\s+(?:TABLE|DATABASE|SCHEMA)|TRUNCATE\s+(?:TABLE\s+)?[A-Za-z0-9_.\"`]+)\b",
            re.IGNORECASE,
        ),
        "what_it_does": "Permanently drops a database/table/schema or truncates all rows in a table.",
        "risk_impact": "Immediate, irreversible data loss across the target table or entire database.",
        "dry_run_alternative": "Inspect row counts (`SELECT COUNT(*) FROM <table>`) and export a database dump/snapshot first.",
        "rollback_plan": "Restore from a verified pre-change database dump or point-in-time recovery snapshot.",
    },
    {
        "rule_id": "AMBER-sql-delete-without-where",
        "tier": "amber",
        "category": "database",
        "pattern": re.compile(
            r"\bDELETE\s+FROM\s+[A-Za-z0-9_.\"`]+(?![^\n;\"']*?\bWHERE\b)",
            re.IGNORECASE,
        ),
        "what_it_does": "Executes a SQL `DELETE FROM` statement with no `WHERE` filter.",
        "risk_impact": "Deletes EVERY row in the table rather than a scoped subset.",
        "dry_run_alternative": "Run `SELECT COUNT(*) FROM <table>` and add an explicit `WHERE` clause (or test inside a rolled-back transaction).",
        "rollback_plan": "If wrapped in a transaction, run `ROLLBACK`; otherwise restore from a database snapshot.",
    },
    {
        "rule_id": "AMBER-db-migration-reset",
        "tier": "amber",
        "category": "database",
        "pattern": re.compile(
            r"(?:\bprisma\s+(?:migrate\s+reset|db\s+push[^\n;&|]*--force-reset)\b|\balembic\s+downgrade\b|\bmanage\.py\s+flush\b|\bknex\s+migrate:rollback\b)",
            re.IGNORECASE,
        ),
        "what_it_does": "Resets, flushes, or downgrades database schema migrations.",
        "risk_impact": "Drops tables/columns or wipes data in the connected database environment.",
        "dry_run_alternative": "Verify `DATABASE_URL` points to local dev, run `prisma migrate status` or `alembic current`, and dump the DB first.",
        "rollback_plan": "Re-apply forward migrations (`alembic upgrade head` / `prisma migrate deploy`) and restore from pre-migration backup.",
    },
    {
        "rule_id": "AMBER-recursive-force-delete",
        "tier": "amber",
        "category": "filesystem",
        "pattern": re.compile(
            rf"(?:\brm\b{_RM_RECURSIVE_FORCE_COMBO}|\b(?:remove-item|ri)\b(?=[^\n;&|]*-recurse\b)(?=[^\n;&|]*-force\b)[^\n;&|]*)",
            re.IGNORECASE,
        ),
        "what_it_does": "Recursively and forcefully deletes a directory tree without confirmation prompts.",
        "risk_impact": "Bypasses recycle bin/confirmation; a typo in the path can wipe source code or configs.",
        "dry_run_alternative": "Preview exact targets first (`ls -la <target>` or `Remove-Item <target> -Recurse -WhatIf`).",
        "rollback_plan": "Create a Pre-Action Backup first (`workflow_ops.py backup`) or recover tracked files via Git.",
    },
    {
        "rule_id": "AMBER-permissive-chmod-chown",
        "tier": "amber",
        "category": "permissions",
        "pattern": re.compile(
            r"(?:\bchmod\b[^\n;&|]*\s(?:0?777|a\+rwx)\b|\bchown\b[^\n;&|]*\s-[a-zA-Z]*R\b)",
            re.IGNORECASE,
        ),
        "what_it_does": "Opens world-writable permissions (`chmod 777`) or recursively changes file ownership (`chown -R`).",
        "risk_impact": "Weakens security boundaries or breaks service/SSH file ownership requirements.",
        "dry_run_alternative": "Inspect current permissions (`ls -la <path>`) and apply minimal permissions (`755` for dirs, `644` for files).",
        "rollback_plan": "Record current owner/mode (`stat`) before changing so you can restore exact modes/owners.",
    },
    {
        "rule_id": "AMBER-git-history-or-lease-push",
        "tier": "amber",
        "category": "git_history",
        "pattern": re.compile(
            rf"\bgit(?:\.exe)?{_GIT_OPT_PREFIX}\s+(?:push\b[^\n;&|]*--force-with-lease\b|rebase\b|commit\b[^\n;&|]*--amend\b|stash\s+(?:drop|clear)\b|tag\s+-d\b|push\b[^\n;&|]*--delete\b|clean\b(?![^\n;&|]*(?:-[a-zA-Z]*n|--dry-run))[^\n;&|]*-[a-zA-Z]*d)",
            re.IGNORECASE,
        ),
        "what_it_does": "Rewrites Git commit history, drops stashed work, deletes tags/remote refs, or cleans directories.",
        "risk_impact": "Can diverge shared branch history, lose stashed changes, or remove release tags.",
        "dry_run_alternative": "Inspect `git status`, `git log -n 5`, `git stash list`, or pass `--dry-run` where supported.",
        "rollback_plan": "Locate the previous HEAD SHA in `git reflog` and recover safely (create a backup branch only if explicitly requested).",
    },
    {
        "rule_id": "AMBER-package-publish",
        "tier": "amber",
        "category": "release_publish",
        "pattern": re.compile(
            r"(?:\b(?:npm|pnpm|yarn)\s+publish\b(?![^\n;&|]*--dry-run)|\btwine\s+upload\b|\bpoetry\s+publish\b(?![^\n;&|]*--dry-run)|\bcargo\s+publish\b(?![^\n;&|]*--dry-run))",
            re.IGNORECASE,
        ),
        "what_it_does": "Publishes a package version to a public or private package registry.",
        "risk_impact": "Published package versions are usually immutable and immediately visible to downstream users; leaked secrets become public.",
        "dry_run_alternative": "Run with `--dry-run` (e.g. `npm publish --dry-run` or `twine check dist/*`) and inspect archive contents first.",
        "rollback_plan": "Publish a patched follow-up version or deprecate/yank the release on the registry.",
    },
    {
        "rule_id": "AMBER-infra-or-cluster-mutation",
        "tier": "amber",
        "category": "infrastructure",
        "pattern": re.compile(
            r"(?:\bterraform\s+(?:apply|destroy)\b|\bkubectl\s+(?:delete|apply[^\n;&|]*--force)\b|\bdocker\s+(?:system|volume|image)\s+prune\b)",
            re.IGNORECASE,
        ),
        "what_it_does": "Mutates or destroys live cloud infrastructure, Kubernetes resources, or Docker volumes/images.",
        "risk_impact": "Can cause service downtime, delete stateful volumes, or alter production networking/IAM.",
        "dry_run_alternative": "Run `terraform plan`, `kubectl delete ... --dry-run=client`, or `docker system df` first.",
        "rollback_plan": "Apply previous Terraform state/plan or re-apply declarative Kubernetes manifests from Git.",
    },
    {
        "rule_id": "AMBER-system-or-package-force",
        "tier": "amber",
        "category": "system_config",
        "pattern": re.compile(
            r"(?:\bset-executionpolicy\b|\bpip(?:3)?\s+install\b[^\n;&|]*--force-reinstall\b|\buv\s+pip\s+install\b[^\n;&|]*--reinstall\b)",
            re.IGNORECASE,
        ),
        "what_it_does": "Changes host PowerShell execution policy or forcibly reinstalls Python packages.",
        "risk_impact": "Can weaken host script-security settings or break pinned dependency versions in your environment.",
        "dry_run_alternative": "Check current state (`Get-ExecutionPolicy -List` or `pip list`) and scope changes to `-Scope Process` or a fresh `.venv`.",
        "rollback_plan": "Restore previous execution policy or reinstall pinned versions from your lockfile/requirements.",
    },
)


def check_pretool_red_command(cmd: str) -> Optional[Tuple[str, str]]:
    """Checks deterministic Tier-Red patterns enforced by PreToolUse hook."""
    for policy_code, pat, reason in PRETOOL_RED_COMMAND_PATTERNS:
        if pat.search(cmd):
            return policy_code, reason
    return None


def check_pretool_amber_command(cmd: str) -> Optional[Tuple[str, str]]:
    """Checks Tier-Amber patterns for PreToolUse runtime confirmation with 4-part plain guidance."""
    raw = str(cmd or "").strip()
    if not raw:
        return None
    result = classify_command_risk(raw)
    if result["tier"] != "amber" or not result["findings"]:
        return None
    primary = result["findings"][0]
    extra_ids = [f["rule_id"] for f in result["findings"][1:]]
    extra_note = f" (+{', '.join(extra_ids)})" if extra_ids else ""
    reason = (
        f"[Tier Amber Risk Warning: {primary['rule_id']}{extra_note}] "
        f"(1) What: {primary['what_it_does']} "
        f"(2) Risk: {primary['risk_impact']} "
        f"(3) Dry-Run: {primary['dry_run_alternative']} "
        f"(4) Rollback: {primary['rollback_plan']}"
    )
    return "amber_command_warn", reason


_SQL_COMMENT_RE = re.compile(r"(?:--(?:\s|$)[^\n]*|/\*[\s\S]*?\*/)")
_QUOTE_ESCAPE_RE = re.compile(r'\\["\'$]|`["\']')
_SAFE_DQ_INNER = r'(?:[^"\\`\r\n$]|\$(?![({])|\\[^"\'$\r\n`])'
_SAFE_SQ_INNER = r"(?:''|[^'\r\n])"
_SAFE_LITERAL_ARG_PAT = rf'(?:"{_SAFE_DQ_INNER}*"|\'{_SAFE_SQ_INNER}*\')'
_SAFE_LITERAL_ARG_RE = re.compile(rf"^{_SAFE_LITERAL_ARG_PAT}$")
_SHELL_SEG_DELIM_RE = re.compile(r"&&|\|\||[;|\r\n]")
_GIT_SUBCMD_HEAD_RE = re.compile(
    r"^\s*(?:&\s*)?['\"]?(?:[A-Za-z0-9_.:/\\-]*[\\/])?git(?:\.exe)?['\"]?"
    r"(?:\s+(?:-[Cc](?:\s+(?:\"[^\"]*\"|'[^']*'|\S+))|--(?:git-dir|work-tree|namespace|no-pager|paginate|bare|literal-pathspecs)(?:=(?:\"[^\"]*\"|'[^']*'|\S+))?))*"
    r"\s+(commit|tag|merge|revert|log)\b",
    re.IGNORECASE,
)
_SEARCH_CMD_HEAD_RE = re.compile(
    r"^\s*(?:&\s*)?['\"]?(?:[A-Za-z0-9_.:/\\-]*[\\/])?(select-string|sls|rg|grep|egrep|fgrep)(?:\.exe)?['\"]?(?=\s|$)",
    re.IGNORECASE,
)
_GIT_MSG_FLAG_RE = re.compile(rf"((?:^|\s)(?-i:-am|-ma|-m|--message)(?:\s+|=)){_SAFE_LITERAL_ARG_PAT}")
_GIT_GREP_FLAG_RE = re.compile(rf"((?:^|\s)--grep(?:\s+|=)){_SAFE_LITERAL_ARG_PAT}")
_SEARCH_TOKEN_RE = re.compile(r"""--?[A-Za-z0-9-]+=(?:@?"[^"]*"@?|@?'[^']*'@?)|@?"[^"]*"@?|@?'[^']*'@?|<\(|>>|>\|?|\||\S+""")
_SEARCH_SHORT_BOOL_CLUSTER_RE = re.compile(r"^-[inlcwvrRHhoqsFEPxSu]+$")
_SEARCH_BOOL_LONG_FLAGS = frozenset({
    "--ignore-case",
    "--line-number",
    "--fixed-strings",
    "--word-regexp",
    "--invert-match",
    "--quiet",
    "--silent",
    "--files-with-matches",
    "--count",
    "--recursive",
    "--no-heading",
    "--with-filename",
    "-simplematch",
    "-casesensitive",
    "-allmatches",
    "-quiet",
    "-notmatch",
    "-list",
})
_SEARCH_EXEC_FLAG_RE = re.compile(r"(?:^|\s)--(?:pre|hostname-bin|pager)(?:=|\s|$)", re.IGNORECASE)


def _is_search_pattern_flag(tok: str) -> bool:
    return tok == "-e" or tok.lower() in ("-pattern", "--pattern", "--regexp")


def _is_search_bool_flag(tok: str) -> bool:
    if _SEARCH_SHORT_BOOL_CLUSTER_RE.fullmatch(tok):
        return True
    return tok.lower() in _SEARCH_BOOL_LONG_FLAGS


def _split_shell_segments_quote_aware(cmd: str) -> Optional[List[Tuple[str, str]]]:
    parts: List[Tuple[str, str]] = []
    start = 0
    in_quote: Optional[str] = None
    idx = 0
    n = len(cmd)
    while idx < n:
        ch = cmd[idx]
        if in_quote is None:
            if ch in ("'", '"'):
                in_quote = ch
                idx += 1
                continue
            m = _SHELL_SEG_DELIM_RE.match(cmd, idx)
            if m:
                parts.append((cmd[start:idx], m.group(0)))
                idx = m.end()
                start = idx
                continue
        elif in_quote == "'":
            if ch == "'":
                if idx + 1 < n and cmd[idx + 1] == "'":
                    idx += 2
                    continue
                in_quote = None
        else:
            if ch == '"':
                in_quote = None
        idx += 1
    if in_quote is not None:
        return None
    parts.append((cmd[start:], ""))
    return parts


def _blank_search_segment(segment: str) -> str:
    tokens = list(_SEARCH_TOKEN_RE.finditer(segment))
    if not tokens:
        return segment
    replacements: List[Tuple[int, int, str]] = []
    saw_pattern = False
    expect_pattern = False
    skip_next_value = False
    saw_unknown_flag = False
    for idx, tok_match in enumerate(tokens):
        if idx == 0:
            continue
        tok = tok_match.group(0)
        if tok in (">", ">>", ">|", "<(", "|") or tok.startswith((">", "<(")):
            break
        if expect_pattern:
            expect_pattern = False
            if _SAFE_LITERAL_ARG_RE.fullmatch(tok):
                replacements.append((tok_match.start(), tok_match.end(), '""'))
            saw_pattern = True
            continue
        if skip_next_value:
            skip_next_value = False
            continue
        if tok.startswith("-") and not (len(tok) >= 2 and tok[0] in ('"', "'")):
            if tok == "--":
                continue
            if "=" in tok:
                flag_name, _, flag_val = tok.partition("=")
                if _is_search_pattern_flag(flag_name):
                    if _SAFE_LITERAL_ARG_RE.fullmatch(flag_val):
                        val_start = tok_match.start() + len(flag_name) + 1
                        replacements.append((val_start, tok_match.end(), '""'))
                    saw_pattern = True
                elif not _is_search_bool_flag(flag_name):
                    saw_unknown_flag = True
                continue
            if _is_search_pattern_flag(tok):
                expect_pattern = True
                continue
            if _is_search_bool_flag(tok):
                continue
            skip_next_value = True
            saw_unknown_flag = True
            continue
        if not saw_pattern and not saw_unknown_flag:
            saw_pattern = True
            if _SAFE_LITERAL_ARG_RE.fullmatch(tok):
                replacements.append((tok_match.start(), tok_match.end(), '""'))
    if not replacements:
        return segment
    result = segment
    for start, end, rep in reversed(replacements):
        result = result[:start] + rep + result[end:]
    return result


def _strip_benign_literal_args(cmd: str) -> str:
    if _QUOTE_ESCAPE_RE.search(cmd):
        return cmd
    parts = _split_shell_segments_quote_aware(cmd)
    if parts is None:
        return cmd
    out: List[str] = []
    for seg, delim in parts:
        cleaned = seg
        gm = _GIT_SUBCMD_HEAD_RE.match(seg)
        if gm:
            sub = gm.group(1).lower()
            head = seg[: gm.end()]
            tail = seg[gm.end() :]
            if sub in ("commit", "tag", "merge", "revert"):
                tail = _GIT_MSG_FLAG_RE.sub(r'\1""', tail)
            elif sub == "log":
                tail = _GIT_GREP_FLAG_RE.sub(r'\1""', tail)
            cleaned = head + tail
        else:
            sm = _SEARCH_CMD_HEAD_RE.match(seg)
            if sm and not _SEARCH_EXEC_FLAG_RE.search(seg):
                cleaned = _blank_search_segment(cleaned)
        out.append(cleaned + delim)
    return "".join(out)


def classify_command_risk(command: str) -> Dict[str, Any]:
    """Classifies a shell command into Tier Red, Tier Amber, or Tier Green with 4-part plain guidance."""
    raw = str(command or "").strip()
    if not raw:
        raise ValueError("check-command requires a non-empty command string.")
    scan_text = _strip_benign_literal_args(raw)
    sql_clean = _SQL_COMMENT_RE.sub(" ", scan_text)

    findings: List[Dict[str, Any]] = []
    seen_ids: set[str] = set()
    for rule in _RISK_RULES:
        target_text = sql_clean if rule["rule_id"].startswith("AMBER-sql-") else scan_text
        if rule["pattern"].search(target_text) and rule["rule_id"] not in seen_ids:
            seen_ids.add(rule["rule_id"])
            findings.append(
                {
                    "rule_id": rule["rule_id"],
                    "tier": rule["tier"],
                    "category": rule["category"],
                    "what_it_does": rule["what_it_does"],
                    "risk_impact": rule["risk_impact"],
                    "dry_run_alternative": rule["dry_run_alternative"],
                    "rollback_plan": rule["rollback_plan"],
                }
            )

    tiers = {f["tier"] for f in findings}
    if "red" in tiers:
        overall_tier = "red"
        enforcement = "hook_hard_block"
        requires_approval = True
        summary = "HIGH RISK (Tier Red): Blocked by PreToolUse hook / prohibited without safe alternative."
    elif "amber" in tiers:
        overall_tier = "amber"
        enforcement = "warn_and_approve"
        requires_approval = True
        summary = "CAUTION (Tier Amber): Explain risk, preview with Dry-Run, and obtain clickable /approve before running."
    else:
        overall_tier = "green"
        enforcement = "allow"
        requires_approval = False
        summary = "SAFE (Tier Green): Normal development, read, or test command."

    tier_order = {"red": 0, "amber": 1, "green": 2}
    findings.sort(key=lambda f: (tier_order.get(f["tier"], 9), f["rule_id"]))
    return {
        "command": raw,
        "tier": overall_tier,
        "enforcement": enforcement,
        "requires_approval": requires_approval,
        "summary": summary,
        "finding_count": len(findings),
        "findings": findings,
    }


def _safe_print(text: str) -> None:
    try:
        print(text)
    except UnicodeEncodeError:
        enc = getattr(sys.stdout, "encoding", None) or "ascii"
        print(text.encode(enc, errors="replace").decode(enc, errors="replace"))


def run_check_command(
    command: str,
    fail_on: Optional[str] = None,
    json_output: bool = False,
) -> Dict[str, Any]:
    """CLI handler for 3-tier command risk inspection."""
    result = classify_command_risk(command)
    exit_code = 0
    if fail_on == "red" and result["tier"] == "red":
        exit_code = 3
    elif fail_on == "amber" and result["tier"] in ("amber", "red"):
        exit_code = 3 if result["tier"] == "red" else 2
    result["exit_code"] = exit_code

    if json_output:
        _safe_print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        badge = {"red": "[RED - HARD BLOCK]", "amber": "[AMBER - WARN & APPROVE]", "green": "[GREEN - SAFE]"}[
            result["tier"]
        ]
        _safe_print(f"[Command Risk] {badge} ({result['enforcement']})")
        _safe_print(f"  Summary: {result['summary']}")
        for idx, item in enumerate(result["findings"], 1):
            _safe_print(f"  {idx}. {item['rule_id']} ({item['category']}):")
            _safe_print(f"     (1) What it does: {item['what_it_does']}")
            _safe_print(f"     (2) Risk/impact : {item['risk_impact']}")
            _safe_print(f"     (3) Dry-Run     : {item['dry_run_alternative']}")
            _safe_print(f"     (4) Rollback    : {item['rollback_plan']}")
    return result


_IS_TEST_FILE_RE = re.compile(
    r"(?:^|/)(?:test_[^/]+\.py|[^/]+_test\.(?:py|go|rs|ts|js)|[^/]+\.(?:test|spec)\.(?:ts|tsx|js|jsx|mjs|cjs))$",
    re.IGNORECASE,
)
_ASSERT_LINE_RE = re.compile(
    r"(?:\bself\.assert[A-Za-z0-9_]*\s*\(|\bassert\s+|\bexpect\s*\([^)]*\)\s*\.)",
)
_RELAXED_ASSERT_RE = re.compile(
    r"(?:\bself\.assert(?:True|IsNotNone|In)\s*\(|\bassert\s+True\b|\bexpect\s*\([^)]*\)\.toBeDefined\s*\(|\bexpect\s*\([^)]*\)\.toBeTruthy\s*\()",
)
_STRICT_ASSERT_RE = re.compile(
    r"(?:\bself\.assert(?:Equal|Exact|Raises|CountEqual|DictEqual|ListEqual)\s*\(|\bexpect\s*\([^)]*\)\.(?:toBe|toEqual|toStrictEqual|toThrow)\s*\(|\bassert\s+[^=\n]+==)",
)
_PY_SWALLOW_INLINE_RE = re.compile(
    r"^\s*except(?:(?:\s+[A-Za-z0-9_.,\s()]+)?(?:\s+as\s+[A-Za-z0-9_]+)?\s*:\s*(?:pass|\.\.\.)|(?:(?:\s+(?:Exception|BaseException))?(?:\s+as\s+[A-Za-z0-9_]+)?\s*:\s*return(?:\s+None)?))\s*(?:#.*)?$"
)
_PY_EXCEPT_HEADER_RE = re.compile(
    r"^\s*except(?:\s+[A-Za-z0-9_.,\s()]+)?(?:\s+as\s+[A-Za-z0-9_]+)?\s*:\s*(?:#.*)?$"
)
_PY_BROAD_EXCEPT_HEADER_RE = re.compile(
    r"^\s*except(?:\s+(?:Exception|BaseException))?(?:\s+as\s+[A-Za-z0-9_]+)?\s*:\s*(?:#.*)?$"
)
_PY_SWALLOW_BODY_RE = re.compile(r"^\s*(?:pass|\.\.\.)\s*(?:#.*)?$")
_PY_BROAD_RETURN_BODY_RE = re.compile(r"^\s*return(?:\s+None)?\s*(?:#.*)?$")
_TAUTOLOGY_ASSERT_RE = re.compile(
    r"(?:\bself\.assert(?:Equal|Is|AlmostEqual)\s*\(\s*([A-Za-z_][A-Za-z0-9_.]*)\s*,\s*\1\s*\)"
    r"|\bassert\s+([A-Za-z_][A-Za-z0-9_.]*)\s*(?:==|is)\s*\2(?=$|[\s,#])"
    r"|\bexpect\s*\(\s*([A-Za-z_][A-Za-z0-9_.]*)\s*\)\.(?:toBe|toEqual|toStrictEqual)\s*\(\s*\3\s*\))"
)
_JS_EMPTY_CATCH_INLINE_RE = re.compile(r"\bcatch\s*(?:\([^)]*\))?\s*\{\s*(?://[^\n]*)?\s*\}")
_JS_CATCH_OPEN_RE = re.compile(r"\bcatch\s*(?:\([^)]*\))?\s*\{\s*$")
_SKIP_TEST_RE = re.compile(
    r"(?:@(?:unittest\.skip(?:If|Unless)?|pytest\.mark\.(?:skip|skipif|xfail))\b"
    r"|\b(?:it|test|describe)\.skip\s*\("
    r"|\b(?:xit|xtest|xdescribe)\s*\("
    r"|\bt\.Skip\s*\()",
)
_SUPPRESSION_RE = re.compile(
    r"(?:#\s*noqa\b(?![^\n]*reason[:=])"
    r"|#\s*type:\s*ignore\b(?![^\n]*reason[:=])"
    r"|#\s*pylint:\s*disable="
    r"|//\s*@ts-(?:ignore|nocheck)\b"
    r"|//\s*@ts-expect-error\s*$"
    r"|(?://|/\*)\s*eslint-disable\b)",
    re.IGNORECASE,
)
_SHORTCUT_MARKER_RE = re.compile(
    r"(?:#|//|/\*|\*)\s*(?:HACK|WORKAROUND|FIXME|KLUDGE|TEMP_FIX|QUICK_FIX)\s*:",
    re.IGNORECASE,
)
_ASSERT_LITERAL_RE = re.compile(r"""(?:==\s*['"\d]|assert(?:Almost)?Equal\s*\([^,]+,\s*['"\d]|toBe\s*\(\s*['"\d]|toEqual\s*\(\s*['"\d])""")
_QUOTED_STRING_RE = re.compile(r"""(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')""")
_PY_ASSERT_MAX_LINE_LEN = 2000
_PY_ASSERT_MSG_POS_INDEX: Dict[str, int] = {
    "assertTrue": 1,
    "assertFalse": 1,
    "assertIsNone": 1,
    "assertIsNotNone": 1,
    "assertEqual": 2,
    "assertNotEqual": 2,
    "assertIs": 2,
    "assertIsNot": 2,
    "assertIn": 2,
    "assertNotIn": 2,
    "assertIsInstance": 2,
    "assertNotIsInstance": 2,
    "assertGreater": 2,
    "assertGreaterEqual": 2,
    "assertLess": 2,
    "assertLessEqual": 2,
    "assertRegex": 2,
    "assertNotRegex": 2,
    "assertCountEqual": 2,
    "assertListEqual": 2,
    "assertDictEqual": 2,
    "assertSetEqual": 2,
    "assertTupleEqual": 2,
    "assertMultiLineEqual": 2,
    "assertSequenceEqual": 2,
}


def _is_pure_assert_msg(node: ast.AST) -> bool:
    for sub in ast.walk(node):
        if isinstance(sub, (ast.Call, ast.NamedExpr, ast.Yield, ast.YieldFrom, ast.Await)):
            return False
    return True


def _canonical_py_assert_signature(line: str) -> Optional[str]:
    stripped = line.strip()
    if not stripped or len(stripped) > _PY_ASSERT_MAX_LINE_LEN:
        return None
    try:
        tree = ast.parse(stripped, mode="exec")
    except (SyntaxError, ValueError, RecursionError):
        return None
    if len(tree.body) != 1:
        return None
    stmt = tree.body[0]
    if isinstance(stmt, ast.Assert):
        if stmt.msg is not None and not _is_pure_assert_msg(stmt.msg):
            return None
        return "assert:" + ast.dump(stmt.test, include_attributes=False)
    if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
        call = stmt.value
        if (
            not isinstance(call.func, ast.Attribute)
            or not isinstance(call.func.value, ast.Name)
            or call.func.value.id != "self"
            or not call.func.attr.startswith("assert")
        ):
            return None
        if any(isinstance(a, ast.Starred) for a in call.args):
            return None
        if any(kw.arg is None for kw in call.keywords):
            return None
        method = call.func.attr
        non_msg_kws: List[ast.keyword] = []
        for kw in call.keywords:
            if kw.arg == "msg":
                if not _is_pure_assert_msg(kw.value):
                    return None
            else:
                non_msg_kws.append(kw)
        core_args = list(call.args)
        msg_pos = _PY_ASSERT_MSG_POS_INDEX.get(method)
        if msg_pos is not None and len(core_args) == msg_pos + 1:
            if not _is_pure_assert_msg(core_args[-1]):
                return None
            core_args = core_args[:-1]
        args_dump = ",".join(ast.dump(a, include_attributes=False) for a in core_args)
        kw_dump = ",".join(
            f"{kw.arg}={ast.dump(kw.value, include_attributes=False)}"
            for kw in sorted(non_msg_kws, key=lambda k: k.arg or "")
        )
        return f"call:{method}|args:({args_dump})|kw:({kw_dump})"
    return None


def _strip_quoted_strings(line: str) -> str:
    return _QUOTED_STRING_RE.sub('""', line)


def _is_auditable_code_file(rel_path: str) -> bool:
    norm = rel_path.replace("\\", "/").lstrip("./")
    if not norm or norm.startswith(("artifacts/", "backup/", "manual/", "Ref/")):
        return False
    return Path(norm).suffix.lower() in CODE_EXTENSIONS


def audit_diff_text(diff_text: str) -> Dict[str, Any]:
    """Audits unified diff text across 5 Anti-Quick-Fix patterns on added/modified code lines only."""
    findings: List[Dict[str, Any]] = []
    current_file = ""
    current_line = 0
    in_hunk = False
    hunk_added: List[Tuple[int, str]] = []
    hunk_removed: List[str] = []
    files_audited: List[str] = []

    def _flush_hunk() -> None:
        if not current_file or not _is_auditable_code_file(current_file):
            return
        is_test = bool(_IS_TEST_FILE_RE.search(current_file))
        for idx, (lineno, code) in enumerate(hunk_added):
            code_no_strings = _strip_quoted_strings(code)
            if _PY_SWALLOW_INLINE_RE.match(code) or _JS_EMPTY_CATCH_INLINE_RE.search(code_no_strings):
                findings.append(
                    {
                        "rule": "swallowed_error",
                        "severity": "critical",
                        "file": current_file,
                        "line": lineno,
                        "snippet": code.strip()[:140],
                        "message": "Silently swallows exceptions (except: pass / empty catch {}). Handle or propagate the root error.",
                    }
                )
            elif _PY_EXCEPT_HEADER_RE.match(code):
                look_idx = idx + 1
                expected_lineno = lineno + 1
                while look_idx < len(hunk_added) and hunk_added[look_idx][0] == expected_lineno:
                    look_stripped = hunk_added[look_idx][1].strip()
                    if not look_stripped or look_stripped.startswith("#"):
                        look_idx += 1
                        expected_lineno += 1
                        continue
                    break
                if (
                    look_idx < len(hunk_added)
                    and hunk_added[look_idx][0] == expected_lineno
                    and (
                        _PY_SWALLOW_BODY_RE.match(hunk_added[look_idx][1])
                        or (
                            _PY_BROAD_EXCEPT_HEADER_RE.match(code)
                            and _PY_BROAD_RETURN_BODY_RE.match(hunk_added[look_idx][1])
                        )
                    )
                ):
                    next_line = hunk_added[look_idx][1]
                    findings.append(
                        {
                            "rule": "swallowed_error",
                            "severity": "critical",
                            "file": current_file,
                            "line": lineno,
                            "snippet": f"{code.strip()} -> {next_line.strip()}"[:140],
                            "message": "Multi-line exception handler swallows errors with pass/... or broad return None instead of handling root cause.",
                        }
                    )
            elif _JS_CATCH_OPEN_RE.search(code_no_strings):
                look_idx = idx + 1
                expected_lineno = lineno + 1
                while look_idx < len(hunk_added) and hunk_added[look_idx][0] == expected_lineno:
                    look_stripped = hunk_added[look_idx][1].strip()
                    if (
                        not look_stripped
                        or look_stripped.startswith("//")
                        or (look_stripped.startswith("/*") and look_stripped.endswith("*/"))
                    ):
                        look_idx += 1
                        expected_lineno += 1
                        continue
                    break
                if (
                    look_idx < len(hunk_added)
                    and hunk_added[look_idx][0] == expected_lineno
                    and hunk_added[look_idx][1].strip() == "}"
                ):
                    findings.append(
                        {
                            "rule": "swallowed_error",
                            "severity": "critical",
                            "file": current_file,
                            "line": lineno,
                            "snippet": f"{code.strip()} }}"[:140],
                            "message": "Empty catch block silently swallows errors.",
                        }
                    )

            if _SKIP_TEST_RE.search(code_no_strings) or (is_test and _TAUTOLOGY_ASSERT_RE.search(code_no_strings)):
                findings.append(
                    {
                        "rule": "skipped_or_weakened_test",
                        "severity": "critical",
                        "file": current_file,
                        "line": lineno,
                        "snippet": code.strip()[:140],
                        "message": "Newly added test skip/xfail or tautological self-comparison assertion disables real verification.",
                    }
                )

            if _SUPPRESSION_RE.search(code_no_strings):
                findings.append(
                    {
                        "rule": "unjustified_suppression",
                        "severity": "major",
                        "file": current_file,
                        "line": lineno,
                        "snippet": code.strip()[:140],
                        "message": "Unjustified linter/type suppression added; fix the underlying issue or document an explicit justification.",
                    }
                )

            if _SHORTCUT_MARKER_RE.search(code_no_strings):
                findings.append(
                    {
                        "rule": "shortcut_marker",
                        "severity": "major",
                        "file": current_file,
                        "line": lineno,
                        "snippet": code.strip()[:140],
                        "message": "Shortcut/workaround marker (HACK/WORKAROUND/FIXME) added instead of a clean root-cause fix.",
                    }
                )

        if is_test and hunk_removed:
            rem_asserts = [ln for ln in hunk_removed if _ASSERT_LINE_RE.search(ln)]
            add_asserts = [(lno, ln) for lno, ln in hunk_added if _ASSERT_LINE_RE.search(ln)]
            if len(rem_asserts) > len(add_asserts):
                ref_line = hunk_added[0][0] if hunk_added else max(1, current_line)
                findings.append(
                    {
                        "rule": "skipped_or_weakened_test",
                        "severity": "critical",
                        "file": current_file,
                        "line": ref_line,
                        "snippet": rem_asserts[0].strip()[:140],
                        "message": f"Test assertions removed ({len(rem_asserts)} removed vs {len(add_asserts)} added); verify assertions were not deleted to force a pass.",
                    }
                )
            elif rem_asserts and add_asserts:
                from collections import Counter

                is_py_test = current_file.lower().endswith(".py")

                def _assert_key(ln: str) -> str:
                    if is_py_test:
                        sig = _canonical_py_assert_signature(ln)
                        if sig is not None:
                            return sig
                    return f"raw:{ln.strip()}"

                common = Counter(_assert_key(ln) for ln in rem_asserts) & Counter(
                    _assert_key(ln) for _lno, ln in add_asserts
                )
                rem_cancel = Counter(common)
                net_rem: List[str] = []
                for ln in rem_asserts:
                    key = _assert_key(ln)
                    if rem_cancel[key] > 0:
                        rem_cancel[key] -= 1
                    else:
                        net_rem.append(ln)
                add_cancel = Counter(common)
                net_add: List[Tuple[int, str]] = []
                for lno, ln in add_asserts:
                    key = _assert_key(ln)
                    if add_cancel[key] > 0:
                        add_cancel[key] -= 1
                    else:
                        net_add.append((lno, ln))
                if net_rem and net_add:
                    had_strict = any(_STRICT_ASSERT_RE.search(ln) for ln in net_rem)
                    now_relaxed = any(_RELAXED_ASSERT_RE.search(ln) for _lno, ln in net_add)
                    changed_literal = any(_ASSERT_LITERAL_RE.search(ln) for ln in net_rem) and any(
                        _ASSERT_LITERAL_RE.search(ln) for _lno, ln in net_add
                    )
                    if (had_strict and now_relaxed) or changed_literal:
                        findings.append(
                            {
                                "rule": "test_expectation_tampering",
                                "severity": "major",
                                "file": current_file,
                                "line": net_add[0][0],
                                "snippet": f"- {net_rem[0].strip()} | + {net_add[0][1].strip()}"[:140],
                                "message": "Existing test assertion expectation was modified or relaxed; @verifier must confirm spec intent (not masking a bug).",
                            }
                        )

    last_from_file = ""
    for raw_line in diff_text.splitlines():
        if raw_line.startswith("--- "):
            from_part = raw_line[4:].split("\t", 1)[0].strip()
            if from_part.startswith("a/"):
                from_part = from_part[2:]
            last_from_file = "" if from_part == "/dev/null" else from_part.replace("\\", "/")
            continue
        if raw_line.startswith("+++ "):
            _flush_hunk()
            hunk_added = []
            hunk_removed = []
            in_hunk = False
            path_part = raw_line[4:].split("\t", 1)[0].strip()
            if path_part.startswith("b/"):
                path_part = path_part[2:]
            if path_part == "/dev/null":
                current_file = ""
                if last_from_file and _is_auditable_code_file(last_from_file) and _IS_TEST_FILE_RE.search(last_from_file):
                    if last_from_file not in files_audited:
                        files_audited.append(last_from_file)
                    findings.append(
                        {
                            "rule": "skipped_or_weakened_test",
                            "severity": "critical",
                            "file": last_from_file,
                            "line": 1,
                            "snippet": f"deleted test file: {last_from_file}",
                            "message": "Entire test file was deleted; confirm tests were not removed to mask failures.",
                        }
                    )
                continue
            current_file = path_part.replace("\\", "/")
            if current_file and _is_auditable_code_file(current_file) and current_file not in files_audited:
                files_audited.append(current_file)
            continue
        hunk_m = re.match(r"^@@\s+-\d+(?:,\d+)?\s+\+(\d+)(?:,\d+)?\s+@@", raw_line)
        if hunk_m:
            _flush_hunk()
            hunk_added = []
            hunk_removed = []
            current_line = int(hunk_m.group(1))
            in_hunk = True
            continue
        if not in_hunk:
            continue
        if raw_line.startswith("+"):
            hunk_added.append((current_line, raw_line[1:]))
            current_line += 1
        elif raw_line.startswith("-"):
            hunk_removed.append(raw_line[1:])
        elif raw_line.startswith(" "):
            current_line += 1

    _flush_hunk()
    critical_count = sum(1 for f in findings if f["severity"] == "critical")
    major_count = sum(1 for f in findings if f["severity"] == "major")
    status = "PASS" if not findings else "FAIL"
    return {
        "status": status,
        "exit_code": 0 if not findings else 1,
        "files_audited": files_audited,
        "counts": {
            "total": len(findings),
            "critical": critical_count,
            "major": major_count,
        },
        "findings": findings,
    }


def _is_link_or_junction(path: Path) -> bool:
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


def _collect_diff_for_audit(
    root: Path,
    base: Optional[str] = None,
    diff_file: Optional[Path] = None,
) -> Tuple[str, str]:
    if diff_file is not None:
        if diff_file.is_absolute():
            df = diff_file
        elif (root / diff_file).is_file():
            df = root / diff_file
        else:
            df = diff_file
        if _is_link_or_junction(df) or _is_link_or_junction(df.parent):
            raise ValueError(f"Refused to read diff file through symlink/junction: {df}")
        if not df.is_file():
            raise FileNotFoundError(f"Diff file not found: {df}")
        return df.read_text(encoding="utf-8", errors="replace"), f"file:{df.name}"

    if base:
        clean_base = str(base).strip()
        if not clean_base or clean_base.startswith("-"):
            raise ValueError(f"Refused unsafe --base value (cannot start with '-'): {base!r}")
        if clean_base.lower() == "backup":
            import workflow_ops

            latest_dir = workflow_ops._find_latest_backup(root)
            text = workflow_ops.generate_backup_diff_text(backup_dir=latest_dir, repo_root=root)
            return text, f"backup:{latest_dir.name}"
        cand_dir = Path(clean_base) if Path(clean_base).is_absolute() else (root / clean_base)
        if cand_dir.is_dir() and (cand_dir / "manifest.json").is_file():
            import workflow_ops

            text = workflow_ops.generate_backup_diff_text(backup_dir=cand_dir, repo_root=root)
            return text, f"backup:{cand_dir.name}"
        proc = subprocess.run(
            ["git", "diff", "-U1", clean_base, "--"],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if proc.returncode != 0:
            raise ValueError(f"git diff against base '{clean_base}' failed: {(proc.stderr or '').strip()}")
        return proc.stdout or "", f"git:{clean_base}"

    if (root / ".git").exists():
        p_unstaged = subprocess.run(
            ["git", "diff", "-U1"],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        p_staged = subprocess.run(
            ["git", "diff", "--cached", "-U1"],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if p_unstaged.returncode != 0 or p_staged.returncode != 0:
            err_msg = ((p_staged.stderr or "") + " " + (p_unstaged.stderr or "")).strip()
            raise ValueError(f"git diff on working tree failed: {err_msg or 'non-zero exit'}")
        combined = ((p_staged.stdout or "") + "\n" + (p_unstaged.stdout or "")).strip()
        return combined, "git:working-tree"

    backup_root = root / "backup"
    if backup_root.is_dir() and not _is_link_or_junction(backup_root):
        import workflow_ops

        try:
            latest_dir = workflow_ops._find_latest_backup(root)
        except FileNotFoundError:
            return "", "empty"
        text = workflow_ops.generate_backup_diff_text(backup_dir=latest_dir, repo_root=root)
        return text, f"backup:{latest_dir.name}"

    return "", "empty"


def evaluate_audit_diff(
    base: Optional[str] = None,
    diff_file: Optional[Path] = None,
    repo_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """Evaluates Anti-Quick-Fix diff rules and returns structured report without printing."""
    root = (repo_root or Path(__file__).resolve().parents[2]).resolve()
    diff_text, source_label = _collect_diff_for_audit(root=root, base=base, diff_file=diff_file)
    report = audit_diff_text(diff_text)
    report["source"] = source_label
    return report


def run_audit_diff(
    base: Optional[str] = None,
    diff_file: Optional[Path] = None,
    json_output: bool = False,
    repo_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """CLI handler for Anti-Quick-Fix diff auditing."""
    report = evaluate_audit_diff(base=base, diff_file=diff_file, repo_root=repo_root)
    source_label = str(report.get("source") or "")
    if json_output:
        _safe_print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        counts = report["counts"]
        _safe_print(
            f"[Audit Diff {report['status']}] source={source_label} files={len(report['files_audited'])} "
            f"findings={counts['total']} (critical={counts['critical']}, major={counts['major']})"
        )
        for item in report["findings"]:
            _safe_print(
                f"  - [{item['severity'].upper()}] {item['rule']} @ {item['file']}:{item['line']} — {item['message']}"
            )
            _safe_print(f"      Snippet: {item['snippet']}")
    return report
