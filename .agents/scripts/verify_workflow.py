#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Portable Agent Workflow — Self-Contained Schema & Hygiene Auditor
Validates AGENTS.md byte budget, 10-element agent schema, skills, hooks.json
(resolved from .agents/ CWD), scripts, run_workflow scripts (top-level await),
JSON templates, artifacts catalog parity, UTF-8 BOM=False, and relative links.
Pure Python 3.10+ Standard Library only.
"""

import argparse
import ast
import json
import os
import re
import stat
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import unquote

AGENTS_MD_BYTE_BUDGET = 10000
SKILL_MAX_LINES = 300
LINE_MAX_CHARS_WARN = 650
AGENT_MAX_BYTES_WARN = 10240
VALID_TOOLS = {
    "read_file",
    "edit_file",
    "write_file",
    "run_command",
    "manage_task",
    "search_web",
    "send_message",
    "invoke_subagent",
    "define_subagent",
    "manage_subagents",
    "ask_question",
    "schedule",
    "update_steps",
    "update_focus",
    "run_workflow",
    "call_mcp_tool",
    "list_resources",
    "read_resource",
}
VALID_MODELS = {"inherit", "flash_lite", "flash", "pro"}
VALID_POLICIES = {"off", "auto", "eager", "sandbox"}


def _strip_unquoted_yaml_comment(raw: str) -> str:
    in_quote: Optional[str] = None
    for idx, ch in enumerate(raw):
        if ch in ('"', "'"):
            if in_quote is None:
                in_quote = ch
            elif in_quote == ch:
                in_quote = None
        elif ch == "#" and in_quote is None and (idx == 0 or raw[idx - 1].isspace()):
            return raw[:idx].rstrip()
    return raw.strip()


def _parse_frontmatter(text: str) -> Dict[str, object]:
    match = re.match(r"^---\r?\n(.*?)\r?\n---", text, re.S)
    if not match:
        return {}
    fm = match.group(1)
    result: Dict[str, object] = {}
    current_list_key = ""
    multiline_key = ""
    multiline_parts: List[str] = []

    def _flush_multiline() -> None:
        nonlocal multiline_key, multiline_parts
        if multiline_key:
            result[multiline_key] = " ".join(multiline_parts).strip()
            multiline_key = ""
            multiline_parts = []

    for line in fm.splitlines():
        if multiline_key:
            if line.startswith((" ", "\t")) or not line.strip():
                if line.strip():
                    multiline_parts.append(line.strip())
                continue
            _flush_multiline()
        if re.match(r"^\s*-\s+", line) and current_list_key:
            item = _strip_unquoted_yaml_comment(re.sub(r"^\s*-\s+", "", line)).strip("\"'")
            lst = result.setdefault(current_list_key, [])
            if isinstance(lst, list):
                lst.append(item)
            continue
        kv = re.match(r"^([A-Za-z0-9_]+):\s*(.*)$", line)
        if kv:
            key, val = kv.group(1), _strip_unquoted_yaml_comment(kv.group(2))
            if val in (">", ">-", "|", "|-"):
                current_list_key = ""
                multiline_key = key
                multiline_parts = []
            elif val.startswith("[") and val.endswith("]"):
                current_list_key = ""
                inner = val[1:-1].strip()
                result[key] = [x.strip().strip("\"'") for x in inner.split(",") if x.strip()] if inner else []
            elif val == "":
                current_list_key = key
                result[key] = []
            else:
                current_list_key = ""
                result[key] = val.strip("\"'")
    _flush_multiline()
    return result


def audit_workspace(root: Path, *, fast: bool = False, edited_rel_path: Optional[str] = None) -> List[str]:
    """Audits AGENTS.md, .agents/ (rules, agents, skills, hooks, scripts, workflows, templates, ck), root docs, and artifacts/."""
    errors: List[str] = []
    root_resolved = root.resolve()
    root_abs = Path(os.path.abspath(root))
    resolve_cache: Dict[Tuple[Path, str], Path] = {}
    text_cache: Dict[Path, str] = {}
    edited_norm = (edited_rel_path or "").replace("\\", "/")
    skip_script_compile = fast and edited_norm.endswith(".md")

    seen_error_msgs: Set[str] = set()

    def _add_error_once(msg: str) -> None:
        if msg not in seen_error_msgs:
            seen_error_msgs.add(msg)
            errors.append(msg)

    def _is_link_like(path: Path) -> bool:
        try:
            if os.path.islink(path):
                return True
        except OSError:
            return True
        if hasattr(os.path, "isjunction"):
            try:
                if os.path.isjunction(path):
                    return True
            except OSError:
                return True
        elif os.name == "nt":
            try:
                st = os.lstat(path)
                reparse = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
                if bool(getattr(st, "st_file_attributes", 0) & reparse):
                    return True
            except OSError:
                return False
        return False

    def _rel_label(path: Path) -> str:
        try:
            return path.relative_to(root).as_posix()
        except ValueError:
            return path.name

    def _step_cached(cur: Path, part: str) -> Path:
        if part in ("", "."):
            return cur
        if part == "..":
            return cur.parent
        key = (cur, part)
        cached = resolve_cache.get(key)
        if cached is None:
            nxt = cur / part
            cached = nxt.resolve() if _is_link_like(nxt) else nxt
            resolve_cache[key] = cached
        return cached

    def _resolve_under_root(base_dir: Path, target: str) -> Path:
        try:
            base_rel = Path(os.path.abspath(base_dir)).relative_to(root_abs)
        except ValueError:
            return (base_dir / target).resolve()
        if Path(target).anchor:
            return (base_dir / target).resolve()
        cur = root_resolved
        for part in base_rel.parts:
            cur = _step_cached(cur, part)
        for part in target.replace("\\", "/").split("/"):
            cur = _step_cached(cur, part)
        return cur

    def _is_contained_file(path: Path) -> bool:
        try:
            resolved = _resolve_under_root(path.parent, path.name)
        except OSError as exc:
            _add_error_once(f"{_rel_label(path)}: unreadable path ({exc})")
            return False
        try:
            resolved.relative_to(root_resolved)
        except ValueError:
            _add_error_once(f"{_rel_label(path)}: symlink/junction escapes workspace root")
            return False
        try:
            return path.is_file()
        except OSError as exc:
            _add_error_once(f"{_rel_label(path)}: unreadable path ({exc})")
            return False

    def _safe_read_bytes(path: Path) -> Optional[bytes]:
        if not _is_contained_file(path):
            return None
        try:
            return path.read_bytes()
        except OSError as exc:
            _add_error_once(f"{_rel_label(path)}: failed to read file ({exc})")
            return None

    def _safe_glob(directory: Path, pattern: str, recursive: bool = False) -> List[Path]:
        if not directory.is_dir():
            return []
        try:
            resolved_dir = _resolve_under_root(directory.parent, directory.name)
            resolved_dir.relative_to(root_resolved)
        except (OSError, ValueError):
            _add_error_once(f"{_rel_label(directory)}: symlink/junction escapes workspace root")
            return []
        try:
            iterator = directory.rglob(pattern) if recursive else directory.glob(pattern)
            return sorted(iterator)
        except OSError as exc:
            _add_error_once(f"{_rel_label(directory)}: failed to scan directory ({exc})")
            return []

    def _resolve_link(base_dir: Path, target: str) -> Path:
        key = (base_dir, target)
        hit = resolve_cache.get(key)
        if hit is None:
            hit = _resolve_under_root(base_dir, target)
            resolve_cache[key] = hit
        return hit

    def _read_raw_text(path: Path) -> str:
        cached = text_cache.get(path)
        if cached is None:
            raw_data = _safe_read_bytes(path)
            if raw_data is None:
                return ""
            cached = raw_data.decode("utf-8", errors="replace")
            text_cache[path] = cached
        return cached

    def _read_md(path: Path) -> str:
        return _read_raw_text(path).replace("\r\n", "\n").replace("\r", "\n")

    agents_md = root / "AGENTS.md"
    agents_dir = root / ".agents" / "agents"
    skills_dir = root / ".agents" / "skills"
    rules_dir = root / ".agents" / "rules"
    hooks_json = root / ".agents" / "hooks.json"
    version_json = root / ".agents" / "version.json"
    scripts_dir = root / ".agents" / "scripts"
    workflows_dir = root / ".agents" / "workflows"
    templates_dir = root / ".agents" / "templates"
    ck_dir = root / ".agents" / "ck"
    artifacts_dir = root / "artifacts"

    agents_md_text = ""
    if not agents_md.is_file():
        errors.append("Missing root AGENTS.md")
    else:
        raw = _safe_read_bytes(agents_md)
        if raw is not None:
            if raw.startswith(b"\xef\xbb\xbf"):
                errors.append("AGENTS.md contains UTF-8 BOM")
            if len(raw) > AGENTS_MD_BYTE_BUDGET:
                errors.append(f"AGENTS.md exceeds {AGENTS_MD_BYTE_BUDGET} bytes ({len(raw)} bytes)")
            agents_md_text = raw.decode("utf-8", errors="replace")

    rules_index_file = rules_dir / "rules.md"
    rules_index_text = (
        _read_md(rules_index_file) if rules_index_file.is_file() else ""
    )
    catalog_text = f"{agents_md_text}\n{rules_index_text}"

    existing_skills: Set[str] = set()
    if skills_dir.is_dir():
        for d in sorted(skills_dir.iterdir()):
            if d.is_dir() and (d / "SKILL.md").is_file():
                existing_skills.add(d.name)
    else:
        errors.append("Missing .agents/skills directory")

    md_files: List[Path] = []
    for doc_path in _safe_glob(root, "*.md"):
        if _is_contained_file(doc_path):
            md_files.append(doc_path)
    manual_dir = root / "manual"
    if manual_dir.is_dir():
        md_files.extend(p for p in _safe_glob(manual_dir, "*.md", recursive=True) if _is_contained_file(p))
    if rules_dir.is_dir():
        md_files.extend(p for p in _safe_glob(rules_dir, "*.md") if _is_contained_file(p))
    if agents_dir.is_dir():
        md_files.extend(p for p in _safe_glob(agents_dir, "*.md") if _is_contained_file(p))
    if skills_dir.is_dir():
        md_files.extend(p for p in _safe_glob(skills_dir, "*/SKILL.md") if _is_contained_file(p))
    if ck_dir.is_dir():
        md_files.extend(p for p in _safe_glob(ck_dir, "*.md") if _is_contained_file(p))
    if artifacts_dir.is_dir():
        md_files.extend(p for p in _safe_glob(artifacts_dir, "*.md", recursive=True) if _is_contained_file(p))

    # Validate skills
    for skill_file in (p for p in _safe_glob(skills_dir, "*/SKILL.md") if _is_contained_file(p)):
        text = _read_md(skill_file)
        fm = _parse_frontmatter(text)
        rel = skill_file.relative_to(root).as_posix()
        skill_name = str(fm.get("name", ""))
        if not skill_name or not fm.get("description"):
            errors.append(f"{rel}: missing YAML name or description")
        elif skill_name != skill_file.parent.name:
            errors.append(f"{rel}: YAML name '{skill_name}' does not match folder '{skill_file.parent.name}'")
        line_count = len(text.splitlines())
        if line_count > SKILL_MAX_LINES:
            errors.append(f"{rel}: {line_count} lines exceeds {SKILL_MAX_LINES}-line ceiling")
        if catalog_text.strip() and f"{skill_file.parent.name}/SKILL.md" not in catalog_text:
            errors.append(
                f"AGENTS.md/.agents/rules/rules.md: missing reference to skill '{skill_file.parent.name}/SKILL.md'"
            )

    # Validate 10-element agent schema
    agent_files = [p for p in _safe_glob(agents_dir, "*.md") if _is_contained_file(p)]
    referenced_skills: Set[str] = set()
    for agent_file in agent_files:
        text = _read_md(agent_file)
        fm = _parse_frontmatter(text)
        rel = agent_file.relative_to(root).as_posix()
        required_keys = (
            "name",
            "description",
            "tools",
            "subagent",
            "mainAgent",
            "model",
            "commandExecutionPolicy",
            "skills",
        )
        for key in required_keys:
            if key not in fm:
                errors.append(f"{rel}: missing YAML key '{key}'")
        agent_name = str(fm.get("name", ""))
        if agent_name and agent_name != agent_file.stem:
            errors.append(f"{rel}: YAML name '{agent_name}' does not match filename '{agent_file.stem}'")
        if "subagent" in fm and str(fm.get("subagent")).lower() != "true":
            errors.append(f"{rel}: 'subagent' must be true")
        if "mainAgent" in fm and str(fm.get("mainAgent")).lower() not in {"true", "false"}:
            errors.append(f"{rel}: invalid mainAgent '{fm.get('mainAgent')}'")
        tools = fm.get("tools")
        if not isinstance(tools, list) or not tools:
            errors.append(f"{rel}: 'tools' must be a non-empty list")
        else:
            bad_tools = [t for t in tools if t not in VALID_TOOLS]
            if bad_tools:
                errors.append(f"{rel}: unknown tools {bad_tools}")
        model = str(fm.get("model", ""))
        if model not in VALID_MODELS:
            errors.append(f"{rel}: invalid model '{model}'")
        policy = str(fm.get("commandExecutionPolicy", ""))
        if policy not in VALID_POLICIES:
            errors.append(f"{rel}: invalid commandExecutionPolicy '{policy}'")
        skills = fm.get("skills")
        if not isinstance(skills, list) or not skills:
            errors.append(f"{rel}: 'skills' must be a non-empty list")
        else:
            missing = [s for s in skills if s not in existing_skills]
            if missing:
                errors.append(f"{rel}: references missing skills {missing}")
            referenced_skills.update(s for s in skills if s in existing_skills)
        if "# System Prompt" not in text:
            errors.append(f"{rel}: missing '# System Prompt' heading")
        if "# Review Guidelines" not in text:
            errors.append(f"{rel}: missing '# Review Guidelines' heading")
        if catalog_text.strip() and agent_file.name not in catalog_text:
            errors.append(f"AGENTS.md/.agents/rules/rules.md: missing reference to agent '{agent_file.name}'")

    orphan_skills = sorted(existing_skills - referenced_skills)
    if orphan_skills and agent_files:
        errors.append(f".agents/skills: unreferenced by any agent YAML {orphan_skills}")

    if catalog_text.strip():
        for m in re.finditer(r"`?(\d+)`?\s*Agents\b", catalog_text):
            if int(m.group(1)) != len(agent_files):
                errors.append(f"AGENTS.md/.agents/rules/rules.md: declared agent count '{m.group(0)}' != actual {len(agent_files)}")
        for m in re.finditer(r"`?(\d+)`?\s*Skills\b", catalog_text):
            if int(m.group(1)) != len(existing_skills):
                errors.append(f"AGENTS.md/.agents/rules/rules.md: declared skill count '{m.group(0)}' != actual {len(existing_skills)}")

    ops_script_path = root / ".agents" / "scripts" / "workflow_ops.py"
    has_check_swarm_cli = ops_script_path.is_file() and (
        "def run_check_swarm" in ops_script_path.read_text(encoding="utf-8", errors="replace")
    )
    wf_ops_skill = skills_dir / "workflow-ops" / "SKILL.md"
    if wf_ops_skill.is_file() and existing_skills:
        wf_ops_text = _read_md(wf_ops_skill)
        for m in re.finditer(r"`?(\d+)`?\s*Skills\b", wf_ops_text):
            if int(m.group(1)) != len(existing_skills):
                errors.append(
                    f".agents/skills/workflow-ops/SKILL.md: declared skill count '{m.group(0)}' != actual {len(existing_skills)}"
                )
    cmd_rules_file = rules_dir / "commands-and-tools.md"
    if has_check_swarm_cli and cmd_rules_file.is_file():
        cmd_rules_text = _read_md(cmd_rules_file)
        if "check-swarm" not in cmd_rules_text:
            errors.append(".agents/rules/commands-and-tools.md: missing CLI documentation for 'check-swarm'")
    manual_doc_specs = (
        (
            root / "manual" / "MANUAL_EN.md",
            (r"On-Demand Playbooks \(`?(\d+)`?\s*Skills\)", r"How the `?(\d+)`?\s*Agent Skills Work"),
        ),
        (
            root / "manual" / "MANUAL_TH.md",
            (r"คู่มือขั้นตอนตามงาน \(`?(\d+)`?\s*สกิล\)", r"การทำงานของ Agent Skills ทั้ง `?(\d+)`?\s*สกิล"),
        ),
    )
    for m_path, m_patterns in manual_doc_specs:
        if not m_path.is_file():
            continue
        m_rel = m_path.relative_to(root).as_posix()
        m_text = _read_md(m_path)
        if existing_skills:
            for pat in m_patterns:
                for m in re.finditer(pat, m_text):
                    if int(m.group(1)) != len(existing_skills):
                        errors.append(
                            f"{m_rel}: declared skill count '{m.group(0)}' != actual {len(existing_skills)}"
                        )
        if has_check_swarm_cli and "check-swarm" not in m_text:
            errors.append(f"{m_rel}: missing CLI documentation for 'check-swarm'")
    if (root / "install.py").is_file() and (root / "README.md").is_file():
        readme_text = _read_md(root / "README.md")
        if existing_skills:
            for m in re.finditer(r"#\s*(\d+)\s+on-demand playbooks", readme_text):
                if int(m.group(1)) != len(existing_skills):
                    errors.append(
                        f"README.md: declared skill count '{m.group(0)}' != actual {len(existing_skills)}"
                    )
        if has_check_swarm_cli and "check-swarm" not in readme_text:
            errors.append("README.md: missing CLI documentation for 'check-swarm'")

    # Validate .agents/version.json and sync with AGENTS.md & install.py
    declared_workflow_version = ""
    if not version_json.is_file():
        errors.append("Missing .agents/version.json")
    else:
        v_raw = version_json.read_bytes()
        if v_raw.startswith(b"\xef\xbb\xbf"):
            errors.append(".agents/version.json: contains UTF-8 BOM")
        try:
            v_data = json.loads(v_raw.decode("utf-8"))
            if not isinstance(v_data, dict):
                errors.append(".agents/version.json: root JSON value must be an object")
            else:
                wf_name = str(v_data.get("workflow_name") or "").strip()
                wf_ver = str(v_data.get("workflow_version") or "").strip()
                if not wf_name:
                    errors.append(".agents/version.json: missing non-empty 'workflow_name'")
                if not re.match(r"^v\d+\.\d+\.\d+$", wf_ver):
                    errors.append(f".agents/version.json: invalid 'workflow_version' '{wf_ver}' (expected vX.Y.Z)")
                else:
                    declared_workflow_version = wf_ver
                    if agents_md_text and wf_ver not in agents_md_text:
                        errors.append(f"AGENTS.md: missing matching workflow version '{wf_ver}' from .agents/version.json")
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            errors.append(f".agents/version.json: invalid JSON ({exc})")

    # Validate hooks.json (Antigravity Hook Runner executes with CWD = .agents/)
    if not hooks_json.is_file():
        errors.append("Missing .agents/hooks.json")
    else:
        h_raw = hooks_json.read_bytes()
        if h_raw.startswith(b"\xef\xbb\xbf"):
            errors.append(".agents/hooks.json: contains UTF-8 BOM")
        try:
            hooks_data = json.loads(h_raw.decode("utf-8"))
            if isinstance(hooks_data, dict):
                guard_spec = hooks_data.get("backup-and-command-guard")
                guard_enabled = guard_spec.get("enabled", True) if isinstance(guard_spec, dict) else False
                if not isinstance(guard_spec, dict) or guard_enabled is not True:
                    errors.append(".agents/hooks.json: missing or disabled 'backup-and-command-guard'")
                else:
                    pre_entries = guard_spec.get("PreToolUse")
                    if not isinstance(pre_entries, list) or not pre_entries:
                        errors.append(".agents/hooks.json: 'backup-and-command-guard' missing non-empty PreToolUse list")
                    else:
                        pre_tool_cmd_re = re.compile(r"""['"]?[^'"]*scripts[/\\]workflow_hooks\.py['"]?\s+pre-tool(?:\s|$)""")
                        covered_tools: Set[str] = set()
                        for grp in pre_entries:
                            if not isinstance(grp, dict) or grp.get("enabled", True) is not True:
                                continue
                            grp_hooks = grp.get("hooks")
                            if not isinstance(grp_hooks, list):
                                continue
                            has_active_pre_tool = any(
                                isinstance(h, dict)
                                and h.get("enabled", True) is True
                                and pre_tool_cmd_re.search(str(h.get("command", "")))
                                for h in grp_hooks
                            )
                            if not has_active_pre_tool:
                                continue
                            matcher_tokens = {
                                t.strip()
                                for t in re.split(r"[|,\s]+", str(grp.get("matcher", "")))
                                if t.strip()
                            }
                            for req_tool in ("edit_file", "write_file", "run_command"):
                                if req_tool in matcher_tokens:
                                    covered_tools.add(req_tool)
                        if not {"edit_file", "write_file", "run_command"}.issubset(covered_tools):
                            errors.append(
                                ".agents/hooks.json: 'backup-and-command-guard' PreToolUse must actively cover "
                                "edit_file, write_file, and run_command via scripts/workflow_hooks.py pre-tool"
                            )
                post_spec = hooks_data.get("workflow-hygiene-postcheck")
                if isinstance(post_spec, dict) and post_spec.get("enabled", True) is True:
                    post_entries = post_spec.get("PostToolUse")
                    if not isinstance(post_entries, list) or not post_entries:
                        errors.append(
                            ".agents/hooks.json: 'workflow-hygiene-postcheck' missing non-empty PostToolUse list"
                        )
                    else:
                        post_tool_cmd_re = re.compile(r"""['"]?[^'"]*scripts[/\\]workflow_hooks\.py['"]?\s+post-tool(?:\s|$)""")
                        post_covered: Set[str] = set()
                        for grp in post_entries:
                            if not isinstance(grp, dict) or grp.get("enabled", True) is not True:
                                continue
                            grp_hooks = grp.get("hooks")
                            if not isinstance(grp_hooks, list):
                                continue
                            has_active_post = any(
                                isinstance(h, dict)
                                and h.get("enabled", True) is True
                                and post_tool_cmd_re.search(str(h.get("command", "")))
                                for h in grp_hooks
                            )
                            if not has_active_post:
                                continue
                            for tok in re.split(r"[|,\s]+", str(grp.get("matcher", ""))):
                                if tok.strip():
                                    post_covered.add(tok.strip())
                        if not {"edit_file", "write_file", "run_command"}.issubset(post_covered):
                            errors.append(
                                ".agents/hooks.json: 'workflow-hygiene-postcheck' PostToolUse must actively cover "
                                "edit_file, write_file, and run_command via scripts/workflow_hooks.py post-tool"
                            )
                for hook_name, spec in hooks_data.items():
                    if not isinstance(spec, dict):
                        continue
                    for ev_items in spec.values():
                        if not isinstance(ev_items, list):
                            continue
                        for group in ev_items:
                            if isinstance(group, dict) and "hooks" in group:
                                handlers = group.get("hooks")
                                if not isinstance(handlers, list):
                                    errors.append(f".agents/hooks.json ({hook_name}): 'hooks' must be a list")
                                    continue
                            else:
                                handlers = [group]
                            for handler in handlers:
                                if not isinstance(handler, dict):
                                    continue
                                cmd = str(handler.get("command", ""))
                                for sm in re.finditer(r'(?:"([^"]+\.py)"|\'([^\']+\.py)\'|([^\s"\']+\.py))(?=\s|$|["\'])', cmd):
                                    raw_script = sm.group(1) or sm.group(2) or sm.group(3)
                                    rel_script = raw_script.strip("\"'").replace("\\", "/")
                                    script_resolved = _resolve_link(hooks_json.parent, rel_script)
                                    try:
                                        script_resolved.relative_to(root_resolved)
                                    except ValueError:
                                        errors.append(
                                            f".agents/hooks.json ({hook_name}): script outside workspace '{rel_script}'"
                                        )
                                        continue
                                    if not script_resolved.is_file():
                                        errors.append(f".agents/hooks.json ({hook_name}): missing script '{rel_script}'")
            else:
                errors.append(".agents/hooks.json: root JSON value must be an object")
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            errors.append(f".agents/hooks.json: invalid JSON ({exc})")

    drive_re = re.compile(r"\b[A-Za-z]:[\\/]")
    posix_abs_re = re.compile(r"(?<![A-Za-z0-9._-])/(?:Users|home|root|etc|var|opt|private)/[^\s`'\")]+")

    # Validate standalone install.py when present
    install_py = root / "install.py"
    if install_py.is_file():
        raw_inst = install_py.read_bytes()
        if raw_inst.startswith(b"\xef\xbb\xbf"):
            errors.append("install.py: contains UTF-8 BOM")
        inst_src = raw_inst.decode("utf-8", errors="replace")
        try:
            compile(inst_src, str(install_py), "exec")
        except SyntaxError as exc:
            errors.append(f"install.py:{exc.lineno}: Python syntax error ({exc.msg})")
        for idx, line in enumerate(inst_src.splitlines(), 1):
            if drive_re.search(line):
                errors.append(f"install.py:{idx}: hardcoded drive letter detected")
        if declared_workflow_version:
            ver_match = re.search(r'^REPO_VERSION\s*=\s*["\']([^"\']+)["\']', inst_src, re.M)
            if ver_match and ver_match.group(1) != declared_workflow_version:
                errors.append(
                    f"install.py: REPO_VERSION '{ver_match.group(1)}' != .agents/version.json '{declared_workflow_version}'"
                )

    # Validate JSON files under .agents/ck/
    if ck_dir.is_dir():
        for ck_json in _safe_glob(ck_dir, "*.json"):
            raw_j = _safe_read_bytes(ck_json)
            if raw_j is None:
                continue
            rel_j = ck_json.relative_to(root).as_posix()
            if raw_j.startswith(b"\xef\xbb\xbf"):
                errors.append(f"{rel_j}: contains UTF-8 BOM")
            try:
                json.loads(raw_j.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                errors.append(f"{rel_j}: invalid JSON ({exc})")

    # Validate Python scripts under .agents/scripts/
    if scripts_dir.is_dir():
        for py_file in _safe_glob(scripts_dir, "*.py"):
            raw_py = _safe_read_bytes(py_file)
            if raw_py is None:
                continue
            rel_py = py_file.relative_to(root).as_posix()
            if raw_py.startswith(b"\xef\xbb\xbf"):
                errors.append(f"{rel_py}: contains UTF-8 BOM")
            src = raw_py.decode("utf-8", errors="replace")
            skip_compile = skip_script_compile or (
                fast and py_file.name.startswith("test_") and edited_norm != rel_py
            )
            try:
                if not skip_compile:
                    compile(src, str(py_file), "exec")
            except (SyntaxError, ValueError) as exc:
                lineno = getattr(exc, "lineno", 0) or 0
                errors.append(f"{rel_py}:{lineno}: Python syntax error ({exc})")
            for idx, line in enumerate(src.splitlines(), 1):
                if drive_re.search(line):
                    errors.append(f"{rel_py}:{idx}: hardcoded drive letter detected")

    # Validate run_workflow scripts (top-level await supported) & workflow.json
    if workflows_dir.is_dir():
        for wf_json in _safe_glob(workflows_dir, "*.json"):
            raw_j = _safe_read_bytes(wf_json)
            if raw_j is None:
                continue
            rel_j = wf_json.relative_to(root).as_posix()
            if raw_j.startswith(b"\xef\xbb\xbf"):
                errors.append(f"{rel_j}: contains UTF-8 BOM")
            try:
                json.loads(raw_j.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                errors.append(f"{rel_j}: invalid JSON ({exc})")
        for wf_py in _safe_glob(workflows_dir, "*.py"):
            raw_py = _safe_read_bytes(wf_py)
            if raw_py is None:
                continue
            rel_py = wf_py.relative_to(root).as_posix()
            if raw_py.startswith(b"\xef\xbb\xbf"):
                errors.append(f"{rel_py}: contains UTF-8 BOM")
            src = raw_py.decode("utf-8", errors="replace")
            try:
                compile(src, str(wf_py), "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
            except (SyntaxError, ValueError) as exc:
                lineno = getattr(exc, "lineno", 0) or 0
                errors.append(f"{rel_py}:{lineno}: workflow Python syntax error ({exc})")
            for idx, line in enumerate(src.splitlines(), 1):
                if drive_re.search(line):
                    errors.append(f"{rel_py}:{idx}: hardcoded drive letter detected")

    # Validate JSON and plugin source files under .agents/templates/
    if templates_dir.is_dir():
        for tmpl_json in _safe_glob(templates_dir, "*.json", recursive=True):
            raw_j = _safe_read_bytes(tmpl_json)
            if raw_j is None:
                continue
            rel_j = tmpl_json.relative_to(root).as_posix()
            if raw_j.startswith(b"\xef\xbb\xbf"):
                errors.append(f"{rel_j}: contains UTF-8 BOM")
            try:
                parsed_tmpl = json.loads(raw_j.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                errors.append(f"{rel_j}: invalid JSON ({exc})")
                parsed_tmpl = None
            if tmpl_json.parent.name == "profiles" and isinstance(parsed_tmpl, dict):
                p_id = parsed_tmpl.get("id")
                if not isinstance(p_id, str) or p_id.strip() != tmpl_json.stem:
                    errors.append(f"{rel_j}: profile 'id' must match filename stem '{tmpl_json.stem}'")
                if not isinstance(parsed_tmpl.get("label"), str) or not parsed_tmpl["label"].strip():
                    errors.append(f"{rel_j}: profile missing non-empty 'label'")
                if not isinstance(parsed_tmpl.get("summary"), str) or not parsed_tmpl["summary"].strip():
                    errors.append(f"{rel_j}: profile missing non-empty 'summary'")
                if not isinstance(parsed_tmpl.get("default_save_diff"), bool):
                    errors.append(f"{rel_j}: profile 'default_save_diff' must be boolean")
                p_files = parsed_tmpl.get("files")
                if not isinstance(p_files, dict) or not p_files:
                    errors.append(f"{rel_j}: profile missing non-empty 'files' object")
                else:
                    profile_allow_re = re.compile(
                        r"^\.agents/(?:agents/[a-z0-9_-]+\.md|skills/[a-z0-9_-]+/SKILL\.md)$"
                    )
                    neg_bp_re = re.compile(
                        r"(?:never|avoid|no|not|ban(?:ned)?|prohibit(?:ed)?)\s+[^\n]{0,30}browser_preview",
                        re.IGNORECASE,
                    )
                    p_drive_ex_re = re.compile(r"`[A-Za-z]:[\\/]`")
                    p_inline_code_re = re.compile(r"`[^`]*`")
                    p_trunc_re = re.compile(r"(//|#)\s*\.\.\.\s*(existing code|rest of)", re.IGNORECASE)
                    p_trunc_ex_re = re.compile(r"`[^`]*(//|#)\s*\.\.\.\s*(existing code|rest of)[^`]*`", re.IGNORECASE)
                    p_file_link_re = re.compile(r"\[[^\]]+\]\(\s*file://", re.IGNORECASE)
                    profile_defined_skills = set(existing_skills)
                    for p_rel in p_files:
                        if isinstance(p_rel, str) and p_rel.startswith(".agents/skills/") and p_rel.endswith("/SKILL.md"):
                            parts = p_rel.split("/")
                            if len(parts) == 4:
                                profile_defined_skills.add(parts[2])
                    for p_rel, p_content in p_files.items():
                        if not isinstance(p_rel, str) or not profile_allow_re.fullmatch(p_rel):
                            errors.append(
                                f"{rel_j} -> {p_rel!r}: disallowed profile target path "
                                "(only .agents/agents/<name>.md and .agents/skills/<name>/SKILL.md allowed)"
                            )
                            continue
                        if not isinstance(p_content, str):
                            errors.append(f"{rel_j} -> {p_rel}: content must be string")
                            continue
                        if p_content.startswith("\ufeff"):
                            errors.append(f"{rel_j} -> {p_rel}: content contains UTF-8 BOM")
                        p_non_fenced = {ln for ln, _ in _iter_non_fenced_lines(p_content)}
                        p_virtual_dir = (root / p_rel).parent
                        for p_ln, p_line in enumerate(p_content.splitlines(), 1):
                            if "browser_preview" in p_line and not neg_bp_re.search(p_line):
                                errors.append(f"{rel_j} -> {p_rel}:{p_ln}: references non-existent tool 'browser_preview'")
                            if drive_re.search(p_drive_ex_re.sub("", p_line)):
                                errors.append(f"{rel_j} -> {p_rel}:{p_ln}: hardcoded drive letter detected")
                            if posix_abs_re.search(p_inline_code_re.sub("", p_line)):
                                errors.append(f"{rel_j} -> {p_rel}:{p_ln}: hardcoded POSIX absolute path detected")
                            if p_file_link_re.search(p_line):
                                errors.append(f"{rel_j} -> {p_rel}:{p_ln}: file:// link prohibited in profile template")
                            if p_trunc_re.search(p_trunc_ex_re.sub("", p_line)):
                                errors.append(f"{rel_j} -> {p_rel}:{p_ln}: code truncation ellipsis detected")
                            if p_ln in p_non_fenced:
                                for pm in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", p_line):
                                    ptgt = unquote(pm.group(1).split("#")[0].strip())
                                    if not ptgt or ptgt.startswith(
                                        ("http://", "https://", "mailto:", "customization://", "conversation://", "sidecar://", "file://")
                                    ):
                                        continue
                                    try:
                                        pres = _resolve_link(p_virtual_dir, ptgt)
                                        p_rel_posix = pres.relative_to(root_resolved).as_posix()
                                        p_link_ok = pres.exists() or p_rel_posix in p_files
                                    except (OSError, ValueError):
                                        p_link_ok = False
                                    if not p_link_ok:
                                        errors.append(f"{rel_j} -> {p_rel}:{p_ln}: broken relative link -> {ptgt}")
                        if p_rel.startswith(".agents/agents/") and p_rel.endswith(".md"):
                            pfm = _parse_frontmatter(p_content)
                            for req_k in (
                                "name",
                                "description",
                                "tools",
                                "subagent",
                                "mainAgent",
                                "model",
                                "commandExecutionPolicy",
                                "skills",
                            ):
                                if req_k not in pfm:
                                    errors.append(f"{rel_j} -> {p_rel}: missing YAML key '{req_k}'")
                            p_agent_name = str(pfm.get("name", ""))
                            expected_stem = Path(p_rel).stem
                            if p_agent_name and p_agent_name != expected_stem:
                                errors.append(
                                    f"{rel_j} -> {p_rel}: YAML name '{p_agent_name}' does not match filename '{expected_stem}'"
                                )
                            if "subagent" in pfm and str(pfm.get("subagent")).lower() != "true":
                                errors.append(f"{rel_j} -> {p_rel}: 'subagent' must be true")
                            if "mainAgent" in pfm and str(pfm.get("mainAgent")).lower() not in {"true", "false"}:
                                errors.append(f"{rel_j} -> {p_rel}: invalid mainAgent '{pfm.get('mainAgent')}'")
                            p_tools = pfm.get("tools")
                            if not isinstance(p_tools, list) or not p_tools:
                                errors.append(f"{rel_j} -> {p_rel}: 'tools' must be a non-empty list")
                            else:
                                bad_pt = [t for t in p_tools if t not in VALID_TOOLS]
                                if bad_pt:
                                    errors.append(f"{rel_j} -> {p_rel}: unknown tools {bad_pt}")
                            p_skills = pfm.get("skills")
                            if not isinstance(p_skills, list) or not p_skills:
                                errors.append(f"{rel_j} -> {p_rel}: 'skills' must be a non-empty list")
                            else:
                                missing_ps = [s for s in p_skills if s not in profile_defined_skills]
                                if missing_ps:
                                    errors.append(f"{rel_j} -> {p_rel}: references missing skills {missing_ps}")
                            p_model = str(pfm.get("model", ""))
                            if p_model not in VALID_MODELS:
                                errors.append(f"{rel_j} -> {p_rel}: invalid model '{p_model}'")
                            p_policy = str(pfm.get("commandExecutionPolicy", ""))
                            if p_policy not in VALID_POLICIES:
                                errors.append(f"{rel_j} -> {p_rel}: invalid commandExecutionPolicy '{p_policy}'")
                            if "# System Prompt" not in p_content or "# Review Guidelines" not in p_content:
                                errors.append(f"{rel_j} -> {p_rel}: missing System Prompt or Review Guidelines heading")
                            body_parts = re.split(r"^---\r?\n.*?\r?\n---", p_content, maxsplit=1, flags=re.S)
                            body_text = body_parts[1] if len(body_parts) > 1 else p_content
                            if p_policy in {"sandbox", "auto", "eager"} and re.search(
                                r"commandExecutionPolicy\s*[:=]\s*off\b", body_text, re.IGNORECASE
                            ):
                                errors.append(
                                    f"{rel_j} -> {p_rel}: prompt body says 'commandExecutionPolicy: off' "
                                    f"contradicting YAML '{p_policy}'"
                                )
                            elif p_policy == "off" and re.search(
                                r"commandExecutionPolicy\s*[:=]\s*(?:sandbox|auto|eager)\b", body_text, re.IGNORECASE
                            ):
                                errors.append(
                                    f"{rel_j} -> {p_rel}: prompt body enables commandExecutionPolicy "
                                    "contradicting YAML 'off'"
                                )
                        elif p_rel.startswith(".agents/skills/") and p_rel.endswith("/SKILL.md"):
                            sfm = _parse_frontmatter(p_content)
                            s_name = str(sfm.get("name", ""))
                            expected_folder = Path(p_rel).parent.name
                            if not s_name or not sfm.get("description"):
                                errors.append(f"{rel_j} -> {p_rel}: missing YAML name or description")
                            elif s_name != expected_folder:
                                errors.append(
                                    f"{rel_j} -> {p_rel}: YAML name '{s_name}' does not match folder '{expected_folder}'"
                                )
                            s_lines = len(p_content.splitlines())
                            if s_lines > SKILL_MAX_LINES:
                                errors.append(f"{rel_j} -> {p_rel}: {s_lines} lines exceeds {SKILL_MAX_LINES}-line ceiling")
                    mode_b_phrase = "Continue fixing until the bug count reaches 0 and the pass rate reaches 100%"
                    recheck_targets = (
                        ".agents/agents/lead.md",
                        ".agents/skills/plan-and-build/SKILL.md",
                        ".agents/skills/verify-and-debug/SKILL.md",
                    )
                    recheck_tokens = (
                        "auto_sibling_recheck",
                        "Perform standard verification",
                        mode_b_phrase,
                        "auto_fix=false",
                        "Checkpoint Pause",
                    )
                    for rt in recheck_targets:
                        rt_body = p_files.get(rt, "")
                        if isinstance(rt_body, str) and rt_body:
                            for tok in recheck_tokens:
                                if tok not in rt_body:
                                    errors.append(f"{rel_j} -> {rt}: missing 2-step recheck guardrail token '{tok}'")
                            if rt in (".agents/agents/lead.md", ".agents/skills/plan-and-build/SKILL.md"):
                                clause_lines = [ln for ln in rt_body.splitlines() if mode_b_phrase in ln]
                                if clause_lines and not any("auto_sibling_recheck" in ln for ln in clause_lines):
                                    errors.append(
                                        f"{rel_j} -> {rt}: Sibling Re-check clause missing local 'auto_sibling_recheck' gating"
                                    )
                    b_body = p_files.get(".agents/agents/builder.md", "")
                    if isinstance(b_body, str) and b_body and mode_b_phrase not in b_body:
                        errors.append(
                            f"{rel_j} -> .agents/agents/builder.md: missing 2-step recheck Mode (b) dispatch support"
                        )
                    v_body = p_files.get(".agents/agents/verifier.md", "")
                    if isinstance(v_body, str) and v_body:
                        v_clause_lines = [ln for ln in v_body.splitlines() if mode_b_phrase in ln]
                        if not v_clause_lines:
                            errors.append(
                                f"{rel_j} -> .agents/agents/verifier.md: missing 2-step recheck Mode (b) clause"
                            )
                        else:
                            for vtok in ("Perform standard verification", "Read-Only", "Enhancement", "Sibling Risks"):
                                if not any(vtok in ln for ln in v_clause_lines):
                                    errors.append(
                                        f"{rel_j} -> .agents/agents/verifier.md: Sibling Re-check clause missing '{vtok}'"
                                    )
                    parity_token_map = {
                        ".agents/agents/lead.md": ("learn recall", "suggest-tools", "check-command", "check-swarm", "auto-swarm", "Blind-Spot", "/bug-hunt"),
                        ".agents/agents/planner.md": ("learn recall", "suggest-tools", "Blind-Spot"),
                        ".agents/agents/verifier.md": ("learn recall", "audit-diff", "/bug-hunt"),
                        ".agents/skills/plan-and-build/SKILL.md": ("learn recall", "suggest-tools", "check-command", "check-swarm", "auto-swarm"),
                        ".agents/skills/verify-and-debug/SKILL.md": ("learn recall", "audit-diff", "/bug-hunt", "bug close"),
                    }
                    for pt_rel, req_tokens in parity_token_map.items():
                        pt_body = p_files.get(pt_rel, "")
                        if not isinstance(pt_body, str) or not pt_body:
                            errors.append(f"{rel_j}: missing required profile template entry '{pt_rel}'")
                            continue
                        for req_tok in req_tokens:
                            if req_tok not in pt_body:
                                errors.append(
                                    f"{rel_j} -> {pt_rel}: profile parity drift — missing required token '{req_tok}'"
                                )
                    if (
                        p_id == "coding"
                        and (root / "install.py").is_file()
                        and "{{CHAT_AND_ARTIFACTS_LANGUAGE}}" in agents_md_text
                    ):
                        for p_rel, p_content in sorted(p_files.items()):
                            disk_file = root / p_rel
                            if not disk_file.is_file():
                                errors.append(f"{rel_j} -> {p_rel}: template entry missing on disk")
                                continue
                            disk_text = disk_file.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
                            tmpl_text = str(p_content).replace("\r\n", "\n")
                            if disk_text != tmpl_text:
                                errors.append(
                                    f"{rel_j} -> {p_rel}: profile parity drift — coding.json differs from disk '{p_rel}'"
                                )
        for plugin_src in _safe_glob(templates_dir, "*", recursive=True):
            if plugin_src.suffix.lower() not in {".js", ".mjs", ".html", ".css", ".svg"}:
                continue
            raw_p = _safe_read_bytes(plugin_src)
            if raw_p is None:
                continue
            rel_p = plugin_src.relative_to(root).as_posix()
            if raw_p.startswith(b"\xef\xbb\xbf"):
                errors.append(f"{rel_p}: contains UTF-8 BOM")
            src_text = raw_p.decode("utf-8", errors="replace")
            for idx, line in enumerate(src_text.splitlines(), 1):
                if drive_re.search(line):
                    errors.append(f"{rel_p}:{idx}: hardcoded drive letter detected")
                if posix_abs_re.search(line):
                    errors.append(f"{rel_p}:{idx}: hardcoded POSIX absolute path detected")

    # Validate artifacts catalog parity
    if artifacts_dir.is_dir():
        root_readme = artifacts_dir / "README.md"
        root_readme_text = _read_md(root_readme) if root_readme.is_file() else ""
        for cat_dir in sorted(artifacts_dir.iterdir()):
            if not cat_dir.is_dir() or cat_dir.name == "scratch":
                continue
            cat_files = [p for p in _safe_glob(cat_dir, "*", recursive=True) if _is_contained_file(p) and p.name != "README.md"]
            if not cat_files:
                continue
            if root_readme.is_file() and cat_dir.name not in root_readme_text:
                errors.append(f"artifacts/README.md: missing populated category '{cat_dir.name}'")
            cat_readme = cat_dir / "README.md"
            if not cat_readme.is_file():
                errors.append(f"artifacts/{cat_dir.name}: missing README.md catalog")
            else:
                cat_text = _read_md(cat_readme)
                for item in cat_files:
                    rel_item = item.relative_to(cat_dir).as_posix()
                    if rel_item not in cat_text and item.name not in cat_text:
                        errors.append(f"artifacts/{cat_dir.name}/README.md: missing entry for '{rel_item}'")

    # Global Markdown hygiene checks
    link_re = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
    trunc_re = re.compile(r"(//|#)\s*\.\.\.\s*(existing code|rest of)", re.IGNORECASE)
    drive_example_re = re.compile(r"`[A-Za-z]:[\\/]`")
    inline_code_re = re.compile(r"`[^`]*`")
    trunc_example_re = re.compile(r"`[^`]*(//|#)\s*\.\.\.\s*(existing code|rest of)[^`]*`", re.IGNORECASE)
    agents_heading_re = re.compile(r"^##\s+[^\d\r\n]*?(\d+)\.")

    def _extract_heading_sections(md_text: str) -> Set[str]:
        found_secs: Set[str] = set()
        for _ln, raw_ln in _iter_non_fenced_lines(md_text):
            hm = agents_heading_re.match(raw_ln)
            if hm:
                found_secs.add(hm.group(1))
        return found_secs

    agents_sec_ref_re = re.compile(r"AGENTS\.md(?:\]\([^)]+\))?`?\s*§\s*(\d+(?:\.\d+)?)")
    skill_sec_ref_re = re.compile(
        r"(?:\[[^\]]+\]\([^)]*?/([a-z0-9-]+)/SKILL\.md\)|([a-z0-9-]+)/SKILL\.md)`?\s*§\s*(\d+(?:\s*[–-]\s*§?\s*\d+)?)"
    )
    valid_agents_sections: Set[str] = _extract_heading_sections(agents_md_text) if agents_md_text else set()
    valid_skill_sections: Dict[str, Set[str]] = {}
    if skills_dir.is_dir():
        for sf in sorted(skills_dir.glob("*/SKILL.md")):
            s_text = _read_md(sf)
            s_secs = _extract_heading_sections(s_text)
            if s_secs:
                valid_skill_sections[sf.parent.name] = s_secs

    for f in md_files:
        text = _read_raw_text(f)
        rel = f.relative_to(root).as_posix()
        if text.startswith("\ufeff"):
            errors.append(f"{rel}: contains UTF-8 BOM")
        check_agents_sec = bool(valid_agents_sections) and (
            rel.startswith((".agents/rules/", ".agents/agents/", ".agents/skills/")) or rel == "artifacts/README.md"
        )
        non_fenced_set = {ln for ln, _ in _iter_non_fenced_lines(text)}
        for idx, line in enumerate(text.splitlines(), 1):
            if idx in non_fenced_set:
                for m in link_re.finditer(line):
                    target = unquote(m.group(1).split("#")[0].strip())
                    if not target or target.startswith(("http://", "https://", "mailto:", "customization://", "conversation://", "sidecar://")):
                        continue
                    if target.lower().startswith("file://"):
                        errors.append(f"{rel}:{idx}: file:// link prohibited in committed Markdown -> {target}")
                        continue
                    try:
                        resolved_target = _resolve_link(f.parent, target)
                        resolved_target.relative_to(root_resolved)
                        link_exists = resolved_target.exists()
                    except (OSError, ValueError):
                        link_exists = False
                    if not link_exists:
                        errors.append(f"{rel}:{idx}: broken relative link (or outside root) -> {target}")
                if check_agents_sec:
                    for sm in agents_sec_ref_re.finditer(line):
                        sec_ref = sm.group(1)
                        if sec_ref not in valid_agents_sections:
                            errors.append(
                                f"{rel}:{idx}: stale or non-existent AGENTS.md section reference '§{sec_ref}' "
                                f"(valid: {', '.join(sorted(valid_agents_sections, key=int))})"
                            )
                if valid_skill_sections and (
                    rel == "AGENTS.md" or rel.startswith((".agents/rules/", ".agents/agents/", ".agents/skills/"))
                ):
                    for ssm in skill_sec_ref_re.finditer(line):
                        sname = ssm.group(1) or ssm.group(2)
                        if sname not in valid_skill_sections:
                            continue
                        raw_nums = re.findall(r"\d+", ssm.group(3))
                        for sec_num in raw_nums:
                            if sec_num not in valid_skill_sections[sname]:
                                errors.append(
                                    f"{rel}:{idx}: stale or non-existent {sname}/SKILL.md section reference '§{sec_num}' "
                                    f"(valid: {', '.join(sorted(valid_skill_sections[sname], key=int))})"
                                )
                        if sname == "verify-and-debug" and "4" in raw_nums and "5" not in raw_nums:
                            if ("Sibling" in line or "Mode (b)" in line or "Continue fixing" in line) and "/bug-hunt" not in line:
                                errors.append(
                                    f"{rel}:{idx}: stale verify-and-debug/SKILL.md '§4' reference for Sibling Re-check (moved to §5)"
                                )
            sanitized_drive = drive_example_re.sub("", line)
            if drive_re.search(sanitized_drive):
                errors.append(f"{rel}:{idx}: hardcoded drive letter detected")
            sanitized_posix = inline_code_re.sub("", line)
            if posix_abs_re.search(sanitized_posix):
                errors.append(f"{rel}:{idx}: hardcoded POSIX absolute path detected")
            sanitized_trunc = trunc_example_re.sub("", line)
            if trunc_re.search(sanitized_trunc):
                errors.append(f"{rel}:{idx}: code truncation ellipsis detected")

    return errors


def _read_version_label(root: Path) -> str:
    vf = root / ".agents" / "version.json"
    if not vf.is_file():
        return ""
    try:
        data = json.loads(vf.read_text(encoding="utf-8", errors="replace"))
        if isinstance(data, dict):
            name = str(data.get("workflow_name") or "").strip()
            ver = str(data.get("workflow_version") or "").strip()
            if name and ver:
                return f" [{name} {ver}]"
    except (OSError, json.JSONDecodeError):
        pass
    return ""


def _extract_latest_bullet_date(
    readme_path: Path,
    require_substr: str = "",
    require_regex: Optional[re.Pattern[str]] = None,
    exclude_regex: Optional[re.Pattern[str]] = None,
) -> str:
    if not readme_path.is_file():
        return ""
    latest = ""
    try:
        lines = readme_path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    for raw_line in lines:
        m = re.match(r"^\s*-\s*(\d{4}-\d{2}-\d{2})\b", raw_line)
        if not m:
            continue
        check_line = exclude_regex.sub("", raw_line) if exclude_regex else raw_line
        if require_substr and require_substr.lower() not in check_line.lower():
            continue
        if require_regex and not require_regex.search(check_line):
            continue
        d = m.group(1)
        if d > latest:
            latest = d
    return latest


IMPLEMENTED_MARKER_RE = re.compile(r"\bimplemented\b", re.IGNORECASE)
NEGATED_IMPLEMENTED_RE = re.compile(r"\b(?:not|non|un|never)[\s_-]+implemented\b|\bunimplemented\b", re.IGNORECASE)


_OPEN_FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
_CLOSE_FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})[ \t]*$")


def _iter_non_fenced_lines(text: str) -> List[Tuple[int, str]]:
    result: List[Tuple[int, str]] = []
    fence_char = ""
    fence_len = 0
    for idx, line in enumerate(text.splitlines(), 1):
        if not fence_char:
            m = _OPEN_FENCE_RE.match(line)
            if m:
                marker, info = m.group(1), m.group(2)
                if marker[0] == "~" or "`" not in info:
                    fence_char = marker[0]
                    fence_len = len(marker)
                    continue
            result.append((idx, line))
        else:
            cm = _CLOSE_FENCE_RE.match(line)
            if cm:
                marker = cm.group(1)
                if marker[0] == fence_char and len(marker) >= fence_len:
                    fence_char = ""
                    fence_len = 0
    return result


def collect_warnings(root: Path) -> List[str]:
    """Returns non-blocking hygiene warnings (scratch leftovers, ADR drift, bloat, stale knowledge)."""
    warnings: List[str] = []
    scratch_dir = root / "artifacts" / "scratch"
    if scratch_dir.is_dir():
        try:
            leftovers = [p for p in sorted(scratch_dir.rglob("*")) if p.is_file()]
        except OSError:
            leftovers = []
        if leftovers:
            warnings.append(
                f"artifacts/scratch: {len(leftovers)} leftover file(s) found "
                "(use Antigravity session scratch/ for temporary files)"
            )

    active_md_files: List[Path] = []
    root_agents_md = root / "AGENTS.md"
    if root_agents_md.is_file():
        active_md_files.append(root_agents_md)
    for rel_dir, glob_pat in (
        (".agents/rules", "*.md"),
        (".agents/agents", "*.md"),
        (".agents/skills", "*/SKILL.md"),
    ):
        target_dir = root / rel_dir
        if target_dir.is_dir():
            try:
                active_md_files.extend(sorted(target_dir.glob(glob_pat)))
            except OSError:
                continue
    for md_path in active_md_files:
        if not md_path.is_file():
            continue
        rel_md = md_path.relative_to(root).as_posix()
        try:
            raw_bytes = md_path.read_bytes()
        except OSError:
            continue
        if rel_md.startswith(".agents/agents/") and len(raw_bytes) > AGENT_MAX_BYTES_WARN:
            warnings.append(
                f"{rel_md}: agent file size {len(raw_bytes)} B exceeds {AGENT_MAX_BYTES_WARN} B (10 KB) target"
            )
        decoded = raw_bytes.decode("utf-8", errors="replace")
        long_lines = [
            (idx, len(line))
            for idx, line in _iter_non_fenced_lines(decoded)
            if len(line) > LINE_MAX_CHARS_WARN
        ]
        if long_lines:
            worst_ln, worst_len = max(long_lines, key=lambda pair: pair[1])
            warnings.append(
                f"{rel_md}: {len(long_lines)} line(s) exceed {LINE_MAX_CHARS_WARN} chars "
                f"(longest line {worst_ln}: {worst_len} chars)"
            )

    adr_readme = root / "artifacts" / "project-memory" / "README.md"
    if adr_readme.is_file():
        latest_adr = _extract_latest_bullet_date(adr_readme)
        latest_impl_bp = _extract_latest_bullet_date(
            root / "artifacts" / "blueprints" / "README.md",
            require_regex=IMPLEMENTED_MARKER_RE,
            exclude_regex=NEGATED_IMPLEMENTED_RE,
        )
        latest_diff = _extract_latest_bullet_date(root / "artifacts" / "diffs" / "README.md")
        latest_change = max(latest_impl_bp, latest_diff)
        if latest_change and (not latest_adr or latest_adr < latest_change):
            warnings.append(
                f"artifacts/project-memory: ADR drift detected "
                f"(latest ADR {latest_adr or 'none'} < latest implemented blueprint/diff {latest_change}) "
                "— record ADR via `workflow_ops.py adr`"
            )

    script_path = Path(__file__).resolve().parent / "workflow_learning.py"
    if script_path.is_file():
        script_dir = str(script_path.parent)
        if script_dir not in sys.path:
            sys.path.insert(0, script_dir)
        import workflow_learning

        warnings.extend(workflow_learning.find_stale_knowledge_warnings(root))
    return warnings


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit Portable Agent Workflow integrity")
    parser.add_argument("--root", default=None, help="Target project root (default: workspace root)")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parents[2]
    errors = audit_workspace(root)
    warnings = collect_warnings(root)
    for warn in warnings:
        print(f"[WARN] {warn}")
    if errors:
        print(f"[FAIL] {len(errors)} workflow issue(s) in {root.name}:")
        for err in errors:
            print(f"  - {err}")
        return 1
    print(f"[PASS] Workflow audit clean in {root.name}{_read_version_label(root)} (0 errors)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
