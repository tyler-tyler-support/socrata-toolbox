"""Discover runnable scripts under scripts/ and describe them for the portal."""
import ast
import json
import re
from pathlib import Path

from .taxonomy import CATEGORY_ORDER, categorize

DESTRUCTIVE_WORDS = ("remove", "delete", "destroy", "purge", "drop")
SAFE_PREFIXES = ("verify", "example", "get", "list", "test")
WRITE_WORDS = ("post", "update", "create", "publish", "upload", "import", "add", "set", "swap")
RISK_OVERRIDES = {"socrata-api-runner.py": "write"}
SKIP_DIRS = {"__pycache__", ".venv", "node_modules"}


def is_destructive(name: str) -> bool:
    lowered = name.lower()
    if lowered.startswith(SAFE_PREFIXES):
        return False
    return any(w in lowered for w in DESTRUCTIVE_WORDS)


def risk_of(name: str) -> str:
    if is_destructive(name):
        return "destructive"
    lowered = name.lower()
    tokens = set(re.split(r"[^a-z0-9]+", lowered.removesuffix(".py")))
    if not lowered.startswith(SAFE_PREFIXES) and tokens & set(WRITE_WORDS):
        return "write"
    return "read"


def _flags(source: str) -> list[str]:
    seen: list[str] = []
    for flag in re.findall(r"add_argument\(\s*['\"](--[\w-]+)", source):
        if flag not in seen:
            seen.append(flag)
    return seen


def _params(url: str) -> list[str]:
    seen: list[str] = []
    for p in re.findall(r"\{(\w+)\}", url):
        if p != "domain" and p not in seen:
            seen.append(p)
    return seen


AUTH_VARS = ("SOCRATA_COOKIE", "SOCRATA_CSRF", "API_KEY", "API_SECRET")


def _capabilities(source: str) -> dict:
    no_confirm = "--no-confirm" in source
    return {
        "supports_dry_run": "--dry-run" in source,
        "no_confirm_flag": no_confirm,
        "interactive": "input(" in source and not no_confirm,
        "has_cli": any(t in source for t in ("argparse", "sys.argv")),
    }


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
        out.append({"id": wf["id"], "kind": wf.get("kind", "workflow"), "name": wf["name"], "description": wf.get("description", ""), "steps": steps, "categories": cats})
    return out


def _rank(category: str) -> int:
    return CATEGORY_ORDER.index(category) if category in CATEGORY_ORDER else len(CATEGORY_ORDER)


def _meta(scripts_dir: Path) -> dict:
    path = Path(scripts_dir) / "catalog-meta.json"
    return json.loads(path.read_text()) if path.is_file() else {}


def _humanize(name: str) -> str:
    text = re.sub(r"[-_]+", " ", name.removesuffix(".py")).strip()
    return text[:1].upper() + text[1:]


def build_catalog(scripts_dir: Path, include_hidden: bool = False) -> list[dict]:
    scripts_dir = Path(scripts_dir)
    membership: dict[str, list[str]] = {}
    for wf in _manifest(scripts_dir):
        for st in wf.get("steps", []):
            membership.setdefault(st["script"], []).append(wf["id"])
    meta = _meta(scripts_dir)
    doc_rules = meta.pop("_docs", {})
    items = _scan(scripts_dir)
    for item in items:
        key = f"{item['category']}/{item['subcategory']}"
        item["docs"] = [d for d, prefixes in doc_rules.items() if any(key.startswith(p) for p in prefixes)]
        m = meta.get(item["id"], {})
        item["title"] = m.get("title") or item.get("title") or _humanize(item["name"])
        item["status"] = m.get("status", "active")
        item["replaced_by"] = m.get("replaced_by", "")
    if not include_hidden:
        items = [i for i in items if i["status"] != "hidden"]
    items.sort(key=lambda i: (_rank(i["category"]), i["subcategory"], i["id"]))
    for item in items:
        item["workflows"] = membership.get(item["id"], [])
    return items


ENDPOINTS_REL = "requests/troubleshooting/endpoints.json"
RUNNER_REL = "requests/troubleshooting/api-troubleshooter.py"
ENDPOINT_PREFIX = "endpoint:"


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _endpoints(scripts_dir: Path) -> list[dict]:
    path = Path(scripts_dir) / ENDPOINTS_REL
    return json.loads(path.read_text()) if path.is_file() else []


def endpoint_by_id(scripts_dir: Path, script_id: str) -> dict | None:
    for e in _endpoints(scripts_dir):
        if ENDPOINT_PREFIX + _slug(e["name"]) == script_id:
            return e
    return None


def _endpoint_items(scripts_dir: Path) -> list[dict]:
    return [
        {
            "id": ENDPOINT_PREFIX + _slug(e["name"]),
            "category": e["category"],
            "subcategory": e.get("subcategory", "API endpoints"),
            "name": e["name"],
            "title": e["name"],
            "method": e["method"],
            "url": e["url"],
            "area": "requests/troubleshooting",
            "summary": e.get("description", ""),
            "language": "endpoint",
            "risk": e.get("risk", "read" if e["method"] == "GET" else "write"),
            "destructive": e.get("risk", "write" if e["method"] != "GET" else "read") == "destructive",
            "params": _params(e["url"]),
            "flags": [],
            "auth": ["SOCRATA_COOKIE"],
            "supports_dry_run": True,
            "no_confirm_flag": False,
            "interactive": False,
            "has_cli": True,
        }
        for e in _endpoints(scripts_dir)
    ]


def _endpoint_doc(e: dict) -> str:
    params = _params(e["url"])
    hints = " ".join(f"--param {p}=<value>" for p in params)
    return (
        f"{e['method']} {e['url']}\n\n{e.get('description', '')}\n\n"
        f"Args: --domain <domain> {hints}".rstrip()
        + ("\nNon-GET: dry run unless confirmed." if e["method"] != "GET" else "")
    )


def _scan(scripts_dir: Path) -> list[dict]:
    items = _endpoint_items(scripts_dir)
    for path in sorted(scripts_dir.rglob("*.py")):
        rel = path.relative_to(scripts_dir)
        if SKIP_DIRS & set(rel.parts) or path.name.startswith("_"):
            continue
        source = path.read_text(errors="replace")
        doc = _docstring(path)
        risk = RISK_OVERRIDES.get(rel.as_posix()) or risk_of(path.name)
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
                "risk": risk,
                "destructive": risk == "destructive",
                "params": [],
                "flags": _flags(source),
                "auth": [v for v in AUTH_VARS if v in source],
                **_capabilities(source),
            }
        )
    return items


def script_detail(scripts_dir: Path, script_id: str) -> dict | None:
    for item in build_catalog(scripts_dir, include_hidden=True):
        if item["id"] == script_id:
            ep = endpoint_by_id(scripts_dir, script_id)
            doc = _endpoint_doc(ep) if ep else _docstring(Path(scripts_dir) / script_id)
            readme = Path(scripts_dir) / item["area"] / "README.md" if item["language"] == "python" else None
            return {**item, "doc": doc, "readme": readme.read_text(errors="replace")[:4000] if readme and readme.is_file() else ""}
    return None
