"""Guards on the shipped scripts/ tree: every workflow step and meta entry resolves."""
import json
from pathlib import Path

from portal.catalog import build_catalog, build_workflows
from portal.taxonomy import CATEGORY_ORDER

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


def test_every_item_has_a_nacho_category_and_subcategory():
    for item in build_catalog(SCRIPTS):
        assert item["category"] in CATEGORY_ORDER, item["id"]
        assert item["subcategory"], item["id"]


def test_workflow_steps_all_resolve():
    manifest = json.loads((SCRIPTS / "workflows" / "workflows.json").read_text())
    resolved = {w["id"]: [s["id"] for s in w["steps"]] for w in build_workflows(SCRIPTS)}
    for wf in manifest:
        assert resolved[wf["id"]] == [s["script"] for s in wf["steps"]], wf["id"]


def test_troubleshoot_workflows_exist_and_use_endpoints():
    wfs = {w["id"]: w for w in build_workflows(SCRIPTS)}
    t = [w for w in wfs.values() if w["kind"] == "troubleshoot"]
    assert len(t) >= 4
    assert all(s["id"].startswith("endpoint:") for s in t[0]["steps"])


def test_catalog_meta_ids_exist():
    meta = json.loads((SCRIPTS / "catalog-meta.json").read_text())
    ids = {i["id"] for i in build_catalog(SCRIPTS, include_hidden=True)}
    entries = {k: v for k, v in meta.items() if not k.startswith("_")}
    assert set(entries) <= ids
    for m in entries.values():
        assert not m.get("replaced_by") or m["replaced_by"] in ids


def test_linked_docs_exist_in_reference_dir():
    meta = json.loads((SCRIPTS / "catalog-meta.json").read_text())
    ref = SCRIPTS.parent / "docs" / "reference"
    for name in meta["_docs"]:
        assert (ref / name).is_file(), name
