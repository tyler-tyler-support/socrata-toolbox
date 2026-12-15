"""Discover runnable scripts under scripts/ and describe them for the portal."""
import ast
import json
from pathlib import Path

from .taxonomy import CATEGORY_ORDER, categorize

DESTRUCTIVE_WORDS = ("remove", "delete", "destroy", "purge", "drop")
SAFE_PREFIXES = ("verify", "example", "get", "list", "test")
SKIP_DIRS = {"__pycache__", ".venv", "node_modules"}


def is_destructive(name: str) -> bool:
    lowered = name.lower()
    if lowered.startswith(SAFE_PREFIXES):
        return False
    return any(w in lowered for w in DESTRUCTIVE_WORDS)


def _docstring(path: Path) -> str:
    try:
        return ast.get_docstring(ast.parse(path.read_text(errors="replace"))) or ""
    except SyntaxError:
        return ""


def _manifest(scripts_dir: Path) -> list[dict]:
    path = Path(scripts_dir) / "workflows" / "workflows.json"
    return json.loads(path.read_text()) if path.is_file() else []


def build_workflows(scripts_dir: Path) -> list[dict]:
    """Workflows from scripts/workflows/workflows.json; steps pointing at missing scripts are dropped."""
    known = {i["id"]: i for i in _scan(Path(scripts_dir))}
    out = []
    for wf in _manifest(scripts_dir):
        steps = [
            {"id": st["script"], "label": st.get("label", "")}
            for st in wf.get("steps", [])
            if st["script"] in known
        ]
        cats = []
        for st in steps:
            cat = known[st["id"]]["category"]
            if cat not in cats:
                cats.append(cat)
        out.append({"id": wf["id"], "name": wf["name"], "description": wf.get("description", ""), "steps": steps, "categories": cats})
    return out


def _rank(category: str) -> int:
    return CATEGORY_ORDER.index(category) if category in CATEGORY_ORDER else len(CATEGORY_ORDER)


def build_catalog(scripts_dir: Path) -> list[dict]:
    scripts_dir = Path(scripts_dir)
    membership: dict[str, list[str]] = {}
    for wf in _manifest(scripts_dir):
        for st in wf.get("steps", []):
            membership.setdefault(st["script"], []).append(wf["id"])
    items = _scan(scripts_dir)
    items.sort(key=lambda i: (_rank(i["category"]), i["subcategory"], i["id"]))
    for item in items:
        item["workflows"] = membership.get(item["id"], [])
    return items


def _scan(scripts_dir: Path) -> list[dict]:
    items = []
    for path in sorted(scripts_dir.rglob("*.py")):
        rel = path.relative_to(scripts_dir)
        if SKIP_DIRS & set(rel.parts) or path.name.startswith("_"):
            continue
        doc = _docstring(path)
        category, subcategory = categorize(rel.as_posix())
        items.append(
            {
                "id": rel.as_posix(),
                "category": category,
                "subcategory": subcategory,
                "name": path.name,
                "area": rel.parent.as_posix() if rel.parent.parts else "",
                "summary": doc.strip().splitlines()[0] if doc.strip() else "",
                "language": "python",
                "destructive": is_destructive(path.name),
            }
        )
    return items


def script_detail(scripts_dir: Path, script_id: str) -> dict | None:
    for item in build_catalog(scripts_dir):
        if item["id"] == script_id:
            path = Path(scripts_dir) / script_id
            return {**item, "doc": _docstring(path)}
    return None
