# Dynamic Antigravity Workflow (run_workflow)
# Execute via: run_workflow(ScriptPath="<abs-path>/.agents/workflows/project_fanout.py", Args={...}, Description="...")
# Replace {{WORKFLOW_TARGET_GLOB}} and {{PROJECT_OBJECTIVE}} with your project defaults.

import os
from pathlib import Path

ALLOWED_MODEL_TIERS = ("inherit", "flash_lite", "flash", "pro")
MIN_ITEMS = 1
MAX_ITEMS = 50

target_glob = args.get("target_glob", "{{WORKFLOW_TARGET_GLOB}}")
objective = args.get(
    "objective",
    "Audit each file against {{PROJECT_OBJECTIVE}}, Never Cut List, and error-handling invariants.",
)
raw_max_items = args.get("max_items", 12)
if isinstance(raw_max_items, bool) or not isinstance(raw_max_items, (int, str)):
    raise ValueError(f"max_items must be an integer between {MIN_ITEMS} and {MAX_ITEMS}.")
try:
    max_items = int(raw_max_items)
except ValueError as exc:
    raise ValueError(f"max_items must be an integer between {MIN_ITEMS} and {MAX_ITEMS}.") from exc
if not (MIN_ITEMS <= max_items <= MAX_ITEMS):
    raise ValueError(f"max_items={max_items} out of bounds [{MIN_ITEMS}, {MAX_ITEMS}].")

model_tier = str(args.get("model_tier", "flash"))
if model_tier not in ALLOWED_MODEL_TIERS:
    raise ValueError(f"Invalid model_tier '{model_tier}'. Expected one of: {', '.join(ALLOWED_MODEL_TIERS)}.")

phase("Discover Targets")
root = (Path(WORKSPACES[0]) if WORKSPACES else Path(".")).resolve()
if not isinstance(target_glob, str) or not target_glob.strip() or "{{" in target_glob:
    raise ValueError(
        "Unfilled or invalid target_glob. Pass Args={'target_glob': 'src/**/*.py'} "
        "or replace {{WORKFLOW_TARGET_GLOB}} in .agents/workflows/project_fanout.py."
    )
glob_path = Path(target_glob)
if glob_path.is_absolute() or target_glob.startswith(("/", "\\")) or ".." in glob_path.parts:
    raise ValueError(f"Refusing target_glob outside workspace root: {target_glob}")

def _is_link_or_junction(path: Path) -> bool:
    if path.is_symlink():
        return True
    isj = getattr(os.path, "isjunction", None)
    if isj is not None:
        try:
            if isj(path):
                return True
        except OSError:
            pass
    if os.name == "nt":
        try:
            st = os.lstat(path)
            if bool(getattr(st, "st_file_attributes", 0) & 0x0400):
                return True
        except OSError:
            pass
    return False


def _has_symlink_ancestor(path: Path, base: Path) -> bool:
    cur = path
    while True:
        if _is_link_or_junction(cur):
            return True
        if cur == base or cur.parent == cur:
            break
        cur = cur.parent
    return False


matched = sorted(
    p.resolve().relative_to(root).as_posix()
    for p in root.glob(target_glob)
    if p.is_file() and not _has_symlink_ancestor(p, root) and p.resolve().is_relative_to(root)
)[:max_items]

log(f"Matched {len(matched)} file(s) for glob '{target_glob}' (cap={max_items})")

if not matched:
    print("No files matched target_glob.")
else:
    phase("Parallel Inspection")
    item_schema = {
        "type": "object",
        "properties": {
            "file": {"type": "string"},
            "status": {"type": "string", "enum": ["OK", "FINDINGS"]},
            "findings": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["file", "status", "findings"],
    }

    results = await parallel(
        matched,
        lambda rel_path: agent(
            (
                f"Inspect `{rel_path}` in read-only mode.\n"
                f"Objective: {objective}\n"
                "Return JSON matching the required schema. Cite exact line numbers for any finding."
            ),
            schema=item_schema,
            role=f"Inspect {rel_path}",
            type_name="verifier",
            workspace="inherit",
            model=model_tier,
        ),
    )

    phase("Aggregate Summary")
    valid_results = []
    failed_items = []
    for idx, r in enumerate(results):
        rel_path = matched[idx] if idx < len(matched) else f"item#{idx}"
        if isinstance(r, dict):
            valid_results.append(r)
        else:
            failed_items.append((rel_path, r))

    flagged = [r for r in valid_results if r.get("status") == "FINDINGS"]
    log(
        f"Completed {len(valid_results)}/{len(results)} file review(s); "
        f"{len(flagged)} file(s) with findings; {len(failed_items)} failed."
    )
    for item in flagged:
        print(f"[FINDINGS] {item.get('file', '<unknown>')}")
        for note in item.get("findings", []):
            print(f"  - {note}")
    for rel_path, err_val in failed_items:
        print(f"[ERROR] {rel_path}: non-dict subagent result ({type(err_val).__name__})")
    if not flagged and not failed_items:
        print("[OK] All inspected files passed with 0 findings.")
