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
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set
from urllib.parse import unquote

AGENTS_MD_BYTE_BUDGET = 10000
SKILL_MAX_LINES = 300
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


def audit_workspace(root: Path) -> List[str]:
    """Audits AGENTS.md, .agents/ (rules, agents, skills, hooks, scripts, workflows, templates, ck), root docs, and artifacts/."""
    errors: List[str] = []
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
        raw = agents_md.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            errors.append("AGENTS.md contains UTF-8 BOM")
        if len(raw) > AGENTS_MD_BYTE_BUDGET:
            errors.append(f"AGENTS.md exceeds {AGENTS_MD_BYTE_BUDGET} bytes ({len(raw)} bytes)")
        agents_md_text = raw.decode("utf-8", errors="replace")

    rules_index_file = rules_dir / "rules.md"
    rules_index_text = (
        rules_index_file.read_text(encoding="utf-8", errors="replace") if rules_index_file.is_file() else ""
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
    for doc_path in sorted(root.glob("*.md")):
        if doc_path.is_file():
            md_files.append(doc_path)
    if rules_dir.is_dir():
        md_files.extend(sorted(rules_dir.glob("*.md")))
    if agents_dir.is_dir():
        md_files.extend(sorted(agents_dir.glob("*.md")))
    if skills_dir.is_dir():
        md_files.extend(sorted(skills_dir.glob("*/SKILL.md")))
    if ck_dir.is_dir():
        md_files.extend(sorted(ck_dir.glob("*.md")))
    if artifacts_dir.is_dir():
        md_files.extend(sorted(artifacts_dir.rglob("*.md")))

    # Validate skills
    for skill_file in sorted(skills_dir.glob("*/SKILL.md")) if skills_dir.is_dir() else []:
        text = skill_file.read_text(encoding="utf-8", errors="replace")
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
    agent_files = sorted(agents_dir.glob("*.md")) if agents_dir.is_dir() else []
    referenced_skills: Set[str] = set()
    for agent_file in agent_files:
        text = agent_file.read_text(encoding="utf-8", errors="replace")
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
                                    script_resolved = (hooks_json.parent / rel_script).resolve()
                                    try:
                                        script_resolved.relative_to(root.resolve())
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
        for ck_json in sorted(ck_dir.glob("*.json")):
            raw_j = ck_json.read_bytes()
            rel_j = ck_json.relative_to(root).as_posix()
            if raw_j.startswith(b"\xef\xbb\xbf"):
                errors.append(f"{rel_j}: contains UTF-8 BOM")
            try:
                json.loads(raw_j.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                errors.append(f"{rel_j}: invalid JSON ({exc})")

    # Validate Python scripts under .agents/scripts/
    if scripts_dir.is_dir():
        for py_file in sorted(scripts_dir.glob("*.py")):
            raw_py = py_file.read_bytes()
            rel_py = py_file.relative_to(root).as_posix()
            if raw_py.startswith(b"\xef\xbb\xbf"):
                errors.append(f"{rel_py}: contains UTF-8 BOM")
            src = raw_py.decode("utf-8", errors="replace")
            try:
                compile(src, str(py_file), "exec")
            except (SyntaxError, ValueError) as exc:
                lineno = getattr(exc, "lineno", 0) or 0
                errors.append(f"{rel_py}:{lineno}: Python syntax error ({exc})")
            for idx, line in enumerate(src.splitlines(), 1):
                if drive_re.search(line):
                    errors.append(f"{rel_py}:{idx}: hardcoded drive letter detected")

    # Validate run_workflow scripts (top-level await supported) & workflow.json
    if workflows_dir.is_dir():
        for wf_json in sorted(workflows_dir.glob("*.json")):
            raw_j = wf_json.read_bytes()
            rel_j = wf_json.relative_to(root).as_posix()
            if raw_j.startswith(b"\xef\xbb\xbf"):
                errors.append(f"{rel_j}: contains UTF-8 BOM")
            try:
                json.loads(raw_j.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                errors.append(f"{rel_j}: invalid JSON ({exc})")
        for wf_py in sorted(workflows_dir.glob("*.py")):
            raw_py = wf_py.read_bytes()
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
        for tmpl_json in sorted(templates_dir.rglob("*.json")):
            raw_j = tmpl_json.read_bytes()
            rel_j = tmpl_json.relative_to(root).as_posix()
            if raw_j.startswith(b"\xef\xbb\xbf"):
                errors.append(f"{rel_j}: contains UTF-8 BOM")
            try:
                json.loads(raw_j.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                errors.append(f"{rel_j}: invalid JSON ({exc})")
        for plugin_src in sorted(templates_dir.rglob("*")):
            if not plugin_src.is_file() or plugin_src.suffix.lower() not in {".js", ".mjs", ".html", ".css", ".svg"}:
                continue
            raw_p = plugin_src.read_bytes()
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
        root_readme_text = root_readme.read_text(encoding="utf-8", errors="replace") if root_readme.is_file() else ""
        for cat_dir in sorted(artifacts_dir.iterdir()):
            if not cat_dir.is_dir() or cat_dir.name == "scratch":
                continue
            cat_files = [p for p in sorted(cat_dir.rglob("*")) if p.is_file() and p.name != "README.md"]
            if not cat_files:
                continue
            if root_readme.is_file() and cat_dir.name not in root_readme_text:
                errors.append(f"artifacts/README.md: missing populated category '{cat_dir.name}'")
            cat_readme = cat_dir / "README.md"
            if not cat_readme.is_file():
                errors.append(f"artifacts/{cat_dir.name}: missing README.md catalog")
            else:
                cat_text = cat_readme.read_text(encoding="utf-8", errors="replace")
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
    agents_heading_re = re.compile(r"^##\s+[^\d\r\n]*?(\d+)\.", re.M)
    agents_sec_ref_re = re.compile(r"AGENTS\.md(?:\]\([^)]+\))?`?\s*§\s*(\d+(?:\.\d+)?)")
    valid_agents_sections: Set[str] = set(agents_heading_re.findall(agents_md_text)) if agents_md_text else set()

    root_resolved = root.resolve()
    for f in md_files:
        raw = f.read_bytes()
        rel = f.relative_to(root).as_posix()
        if raw.startswith(b"\xef\xbb\xbf"):
            errors.append(f"{rel}: contains UTF-8 BOM")
        text = raw.decode("utf-8", errors="replace")
        check_agents_sec = bool(valid_agents_sections) and (
            rel.startswith((".agents/rules/", ".agents/agents/", ".agents/skills/")) or rel == "artifacts/README.md"
        )
        in_fence = False
        for idx, line in enumerate(text.splitlines(), 1):
            stripped_line = line.strip()
            if stripped_line.startswith(("```", "~~~")):
                in_fence = not in_fence
                continue
            if not in_fence:
                for m in link_re.finditer(line):
                    target = unquote(m.group(1).split("#")[0].strip())
                    if not target or target.startswith(("http://", "https://", "mailto:", "customization://", "conversation://", "sidecar://")):
                        continue
                    if target.lower().startswith("file://"):
                        errors.append(f"{rel}:{idx}: file:// link prohibited in committed Markdown -> {target}")
                        continue
                    try:
                        resolved_target = (f.parent / target).resolve()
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


def collect_warnings(root: Path) -> List[str]:
    """Returns non-blocking hygiene warnings (leftover artifacts/scratch files and ADR drift)."""
    warnings: List[str] = []
    scratch_dir = root / "artifacts" / "scratch"
    if scratch_dir.is_dir():
        leftovers = [p for p in sorted(scratch_dir.rglob("*")) if p.is_file()]
        if leftovers:
            warnings.append(
                f"artifacts/scratch: {len(leftovers)} leftover file(s) found "
                "(use Antigravity session scratch/ for temporary files)"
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
