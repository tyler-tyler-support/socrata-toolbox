from portal.catalog import build_catalog, is_destructive


def test_discovers_scripts_with_area_and_summary(scripts_dir):
    items = {i["id"]: i for i in build_catalog(scripts_dir)}
    s = items["requests/configurations/get-configs.py"]
    assert s["name"] == "get-configs.py"
    assert s["area"] == "requests/configurations"
    assert s["summary"] == "Get configs."
    assert s["language"] == "python"


def test_skips_private_and_pycache(scripts_dir):
    (scripts_dir / "__pycache__").mkdir()
    (scripts_dir / "__pycache__" / "x.py").write_text("")
    ids = [i["id"] for i in build_catalog(scripts_dir)]
    assert not any("_private" in i or "__pycache__" in i for i in ids)


def test_flags_destructive_scripts(scripts_dir):
    items = {i["id"]: i for i in build_catalog(scripts_dir)}
    assert items["requests/user-management/remove-roles/remove-users.py"]["destructive"]
    assert not items["requests/configurations/get-configs.py"]["destructive"]


def test_is_destructive_by_name():
    assert is_destructive("remove-user-role.py")
    assert is_destructive("delete_things.py")
    assert not is_destructive("dataset-lister.py")


def test_read_only_helpers_not_destructive():
    for n in ("verify-roles-removed.py", "verify-users-removed.py", "4x4-swap.py", "example-using-auth.py"):
        assert not is_destructive(n), n


def test_items_carry_category_and_subcategory(scripts_dir):
    items = {i["id"]: i for i in build_catalog(scripts_dir)}
    s = items["requests/user-management/remove-roles/remove-users.py"]
    assert (s["category"], s["subcategory"]) == ("Users & Roles", "Roles & access")
    c = items["requests/configurations/get-configs.py"]
    assert c["category"] == "Admin"


def test_unknown_area_falls_back_to_other(scripts_dir):
    from portal.taxonomy import categorize

    assert categorize("brand/new/thing.py") == ("Other", "")
    assert categorize("socrata-api-runner.py") == ("Other", "Utilities")


def test_workflows_resolve_steps_and_tag_scripts(scripts_dir):
    import json

    from portal.catalog import build_workflows

    (scripts_dir / "workflows").mkdir()
    (scripts_dir / "workflows" / "workflows.json").write_text(
        json.dumps(
            [
                {
                    "id": "role-cleanup",
                    "name": "Role cleanup",
                    "description": "Remove then check.",
                    "steps": [
                        {"script": "requests/configurations/get-configs.py", "label": "Look up"},
                        {"script": "requests/user-management/remove-roles/remove-users.py", "label": "Remove"},
                        {"script": "missing/gone.py", "label": "Stale"},
                    ],
                }
            ]
        )
    )
    wfs = build_workflows(scripts_dir)
    assert [s["id"] for s in wfs[0]["steps"]] == [
        "requests/configurations/get-configs.py",
        "requests/user-management/remove-roles/remove-users.py",
    ]
    assert wfs[0]["steps"][0]["label"] == "Look up"
    assert wfs[0]["categories"] == ["Admin", "Users & Roles"]
    items = {i["id"]: i for i in build_catalog(scripts_dir)}
    assert items["requests/configurations/get-configs.py"]["workflows"] == ["role-cleanup"]
    assert items["requests/configurations/slow.py"]["workflows"] == []


def test_no_manifest_means_no_workflows(scripts_dir):
    from portal.catalog import build_workflows

    assert build_workflows(scripts_dir) == []


def test_endpoints_listed_under_nacho_categories(scripts_dir):
    items = {i["id"]: i for i in build_catalog(scripts_dir)}
    h = items["endpoint:health-check"]
    assert (h["category"], h["subcategory"], h["language"]) == ("Other", "API endpoints", "endpoint")
    assert h["summary"] == "Ping." and not h["destructive"]
    d = items["endpoint:delete-asset"]
    assert d["category"] == "Admin" and d["destructive"]


def test_endpoint_detail_documents_request(scripts_dir):
    from portal.catalog import script_detail

    doc = script_detail(scripts_dir, "endpoint:delete-asset")["doc"]
    assert "DELETE https://{domain}/api/views/{4x4}" in doc
    assert "--param 4x4=" in doc


def _items(scripts_dir):
    return {i["id"]: i for i in build_catalog(scripts_dir)}


def test_risk_tiers_for_scripts(scripts_dir):
    it = _items(scripts_dir)
    assert it["requests/configurations/get-configs.py"]["risk"] == "read"
    assert it["requests/data-management/publish-datasets/publish_it.py"]["risk"] == "write"
    assert it["requests/user-management/remove-roles/remove-users.py"]["risk"] == "destructive"
    assert it["requests/user-management/remove-roles/remove-users.py"]["destructive"] is True
    assert it["requests/data-management/publish-datasets/publish_it.py"]["destructive"] is False


def test_endpoint_risk_comes_from_data_file(scripts_dir):
    it = _items(scripts_dir)
    assert it["endpoint:health-check"]["risk"] == "read"
    assert it["endpoint:create-draft"]["risk"] == "write"
    assert it["endpoint:delete-asset"]["risk"] == "destructive"


def test_script_capability_flags(scripts_dir):
    it = _items(scripts_dir)
    ok = it["requests/data-management/publish-datasets/confirmable_remove.py"]
    assert ok["supports_dry_run"] and ok["no_confirm_flag"] and not ok["interactive"]
    bad = it["requests/data-management/publish-datasets/interactive_remove.py"]
    assert bad["interactive"] and not bad["no_confirm_flag"]
    assert it["requests/data-management/publish-datasets/baked.py"]["has_cli"] is False
    assert it["requests/data-management/publish-datasets/publish_it.py"]["has_cli"] is True
    assert it["endpoint:health-check"]["supports_dry_run"] and it["endpoint:health-check"]["has_cli"]


def test_titles_humanized_and_overridable(scripts_dir):
    it = _items(scripts_dir)
    assert it["requests/configurations/get-configs.py"]["title"] == "Get configs"
    assert it["requests/configurations/slow.py"]["title"] == "Slow thing"
    assert it["endpoint:health-check"]["title"] == "Health Check"


def test_status_and_replacement(scripts_dir):
    it = _items(scripts_dir)
    assert it["requests/configurations/get-configs.py"]["status"] == "active"
    assert it["requests/configurations/slow.py"]["status"] == "legacy"
    assert it["requests/configurations/slow.py"]["replaced_by"] == "requests/configurations/get-configs.py"
    assert it["requests/data-management/publish-datasets/baked.py"]["status"] == "helper"


def test_hidden_omitted_from_list_but_resolvable(scripts_dir):
    from portal.catalog import script_detail

    assert "requests/troubleshooting/api-troubleshooter.py" not in _items(scripts_dir)
    assert script_detail(scripts_dir, "requests/troubleshooting/api-troubleshooter.py") is not None


def test_endpoint_params_exclude_domain_and_keep_order(scripts_dir):
    it = _items(scripts_dir)
    assert it["endpoint:delete-asset"]["params"] == ["4x4"]
    assert it["endpoint:health-check"]["params"] == []


def test_script_flags_from_add_argument(scripts_dir):
    it = _items(scripts_dir)
    assert it["requests/user-management/remove-roles/remove-users.py"]["flags"] == ["--dry-run", "--execute"]
    assert it["requests/configurations/get-configs.py"]["flags"] == []


def test_auth_env_vars_detected(scripts_dir):
    (scripts_dir / "requests" / "configurations" / "needs_key.py").write_text(
        'import os\nk = os.environ["API_KEY"]; s = os.environ.get("API_SECRET")\n'
    )
    it = _items(scripts_dir)
    assert it["requests/configurations/needs_key.py"]["auth"] == ["API_KEY", "API_SECRET"]
    assert it["requests/configurations/get-configs.py"]["auth"] == []
    assert it["endpoint:health-check"]["auth"] == ["SOCRATA_COOKIE"]


def test_endpoint_exposes_method_and_url_for_search(scripts_dir):
    e = _items(scripts_dir)["endpoint:delete-asset"]
    assert e["method"] == "DELETE" and e["url"] == "https://{domain}/api/views/{4x4}"


def test_docs_linked_by_category_prefix(scripts_dir):
    it = _items(scripts_dir)
    assert it["endpoint:delete-asset"]["docs"] == ["guide.md"]
    assert it["endpoint:health-check"]["docs"] == []


def test_detail_includes_folder_readme(scripts_dir):
    from portal.catalog import script_detail

    d = script_detail(scripts_dir, "requests/configurations/get-configs.py")
    assert d["readme"].startswith("# Config scripts")
    assert script_detail(scripts_dir, "endpoint:health-check")["readme"] == ""
