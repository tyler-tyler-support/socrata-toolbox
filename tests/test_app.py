def test_index_served(client):
    r = client.get("/")
    assert r.status_code == 200
    assert b"Socrata Toolbox" in r.data


def test_list_scripts(client):
    data = client.get("/api/scripts").get_json()
    assert any(s["id"] == "requests/configurations/get-configs.py" for s in data)


def test_script_detail_includes_doc_and_unknown_404(client):
    r = client.get("/api/scripts/requests/user-management/remove-roles/remove-users.py")
    assert "Destructive." in r.get_json()["doc"]
    assert client.get("/api/scripts/nope.py").status_code == 404


def test_run_passes_args_without_shell(client):
    r = client.post(
        "/api/run",
        json={"id": "requests/configurations/get-configs.py", "args": ["--domain", "a; rm -rf /"]},
    )
    j = r.get_json()
    assert j["exit_code"] == 0
    assert "'a; rm -rf /'" in j["stdout"]


def test_run_unknown_script_rejected(client):
    assert client.post("/api/run", json={"id": "../../etc/passwd", "args": []}).status_code == 404


def test_destructive_requires_confirm_unless_dry_run(client):
    sid = "requests/user-management/remove-roles/remove-users.py"
    r = client.post("/api/run", json={"id": sid, "args": ["--execute"]})
    assert r.status_code == 400
    r = client.post("/api/run", json={"id": sid, "args": ["--execute"], "confirm": True})
    assert r.get_json()["stdout"].startswith("exec")
    r = client.post("/api/run", json={"id": sid, "args": ["--dry-run"]})
    assert r.get_json()["stdout"].startswith("dry")


def test_destructive_with_no_dry_run_flag_requires_confirm(client):
    sid = "requests/user-management/remove-roles/remove-users.py"
    assert client.post("/api/run", json={"id": sid, "args": []}).status_code == 400


def test_run_timeout(client):
    r = client.post("/api/run", json={"id": "requests/configurations/slow.py", "args": []})
    j = r.get_json()
    assert j["timed_out"] is True


def test_credentials_passed_to_env_and_never_returned(client):
    client.post("/api/session", json={"SOCRATA_COOKIE": "abc123"})
    sid = "requests/user-management/remove-roles/remove-users.py"
    r = client.post("/api/run", json={"id": sid, "args": ["--dry-run"]})
    assert "cookie=abc123" in r.get_json()["stdout"]
    state = client.get("/api/session").get_json()
    assert state == {"SOCRATA_COOKIE": True, "SOCRATA_CSRF": False, "API_KEY": False, "API_SECRET": False}
    assert "abc123" not in client.get("/api/session").get_data(as_text=True)


def test_session_rejects_unknown_keys(client):
    assert client.post("/api/session", json={"PATH": "x"}).status_code == 400


def test_session_clear(client):
    client.post("/api/session", json={"API_KEY": "k"})
    client.delete("/api/session")
    assert client.get("/api/session").get_json()["API_KEY"] is False


def test_docs_list_and_fetch(client):
    names = [d["name"] for d in client.get("/api/docs").get_json()]
    assert sorted(names) == ["guide.md", "page.html"]
    assert client.get("/docs/guide.md").status_code == 200
    assert client.get("/docs/secret.txt").status_code == 404
    assert client.get("/docs/../conftest.py").status_code == 404


def test_serves_built_assets_and_blocks_others(client):
    assert client.get("/app.js").status_code == 200
    assert client.get("/missing.js").status_code == 404
    assert client.get("/api/nope").status_code == 404


def test_index_503_when_ui_not_built(scripts_dir, docs_dir, tmp_path):
    from portal.app import create_app

    app = create_app(scripts_dir=scripts_dir, docs_dir=docs_dir, dist_dir=tmp_path / "empty")
    assert app.test_client().get("/").status_code == 503


def test_workflows_endpoint(client):
    assert client.get("/api/workflows").get_json() == []


def test_shipped_workflow_manifest_references_real_scripts():
    import json
    from pathlib import Path

    from portal.catalog import build_catalog

    root = Path(__file__).resolve().parent.parent / "scripts"
    ids = {i["id"] for i in build_catalog(root)}
    for wf in json.loads((root / "workflows" / "workflows.json").read_text()):
        assert len(wf["steps"]) >= 2, wf["id"]
        for step in wf["steps"]:
            assert step["script"] in ids, step["script"]


def _cookies(*pairs):
    from types import SimpleNamespace

    return [SimpleNamespace(name=n, value=v) for n, v in pairs]


def test_browser_import_stores_cookie_and_csrf_without_returning_values(client, monkeypatch):
    monkeypatch.setattr(
        "portal.app.read_browser_cookies",
        lambda domain, browser="chrome": _cookies(("_frontend_session", "SESS"), ("socrata-csrf-token", "TOK"), ("other", "x")),
    )
    r = client.post("/api/session/browser", json={"domain": "data.example.gov"})
    j = r.get_json()
    assert r.status_code == 200
    assert j["SOCRATA_COOKIE"] and j["SOCRATA_CSRF"]
    assert "SESS" not in r.get_data(as_text=True) and "TOK" not in r.get_data(as_text=True)
    out = client.post("/api/run", json={"id": "requests/user-management/remove-roles/remove-users.py", "args": ["--dry-run"]}).get_json()
    assert "cookie=_frontend_session=SESS; socrata-csrf-token=TOK; other=x" in out["stdout"]


def test_browser_import_without_login_cookie_is_422(client, monkeypatch):
    monkeypatch.setattr("portal.app.read_browser_cookies", lambda domain, browser="chrome": _cookies(("other", "x")))
    r = client.post("/api/session/browser", json={"domain": "data.example.gov"})
    assert r.status_code == 422
    assert "_frontend_session" in r.get_json()["error"]


def test_browser_import_rejects_bad_domain(client):
    for d in ("", "a b", "x/y", "http://x.com", "x.com:99", None):
        assert client.post("/api/session/browser", json={"domain": d}).status_code == 400


def test_extract_auth_pure():
    from portal.browser_auth import extract_auth

    got = extract_auth(_cookies(("_frontend_session", "S"), ("a", "b")))
    assert got == {"SOCRATA_COOKIE": "_frontend_session=S; a=b"}


def test_browser_import_passes_chosen_browser_and_rejects_unknown(client, monkeypatch):
    seen = []
    monkeypatch.setattr(
        "portal.app.read_browser_cookies",
        lambda domain, browser="chrome": seen.append(browser) or _cookies(("_frontend_session", "S")),
    )
    assert client.post("/api/session/browser", json={"domain": "data.example.gov", "browser": "firefox"}).status_code == 200
    assert client.post("/api/session/browser", json={"domain": "data.example.gov"}).status_code == 200
    assert seen == ["firefox", "chrome"]
    assert client.post("/api/session/browser", json={"domain": "data.example.gov", "browser": "x"}).status_code == 400


EXT = {"X-Toolbox-Extension": "1", "Origin": "chrome-extension://abcdef"}


def test_extension_push_stores_login_promptlessly(client):
    r = client.post(
        "/api/session/extension",
        json={"domain": "data.example.gov", "cookie": "_frontend_session=S; socrata-csrf-token=T; z=1"},
        headers=EXT,
    )
    assert r.status_code == 200
    assert r.get_json()["SOCRATA_CSRF"] is True
    assert "S;" not in r.get_data(as_text=True)
    out = client.post("/api/run", json={"id": "requests/user-management/remove-roles/remove-users.py", "args": ["--dry-run"]}).get_json()
    assert "cookie=_frontend_session=S; socrata-csrf-token=T; z=1" in out["stdout"]


def test_extension_push_requires_extension_origin_and_header(client):
    body = {"domain": "data.example.gov", "cookie": "_frontend_session=S"}
    assert client.post("/api/session/extension", json=body).status_code == 403
    assert client.post("/api/session/extension", json=body, headers={"X-Toolbox-Extension": "1", "Origin": "https://evil.example"}).status_code == 403
    assert client.post("/api/session/extension", json=body, headers={"Origin": "chrome-extension://abc"}).status_code == 403


def test_extension_push_validates_input(client):
    ok = {"domain": "data.example.gov", "cookie": "_frontend_session=S"}
    assert client.post("/api/session/extension", json={**ok, "domain": "x/y"}, headers=EXT).status_code == 400
    assert client.post("/api/session/extension", json={**ok, "cookie": "other=1"}, headers=EXT).status_code == 422
    assert client.post("/api/session/extension", json={**ok, "cookie": "a=" + "x" * 20000}, headers=EXT).status_code == 400


def test_parse_cookie_header():
    from portal.browser_auth import parse_cookie_header

    got = parse_cookie_header("a=1; b=x=y; ; c=")
    assert [(c.name, c.value) for c in got] == [("a", "1"), ("b", "x=y"), ("c", "")]


def test_run_endpoint_invokes_troubleshooter(client):
    j = client.post("/api/run", json={"id": "endpoint:health-check", "args": ["--domain", "d"]}).get_json()
    assert "ts: ['--endpoint', 'Health Check', '--domain', 'd']" in j["stdout"]


def test_destructive_endpoint_needs_dry_run_or_confirm_and_adds_execute(client):
    body = {"id": "endpoint:delete-asset", "args": ["--domain", "d"]}
    assert client.post("/api/run", json=body).status_code == 400
    j = client.post("/api/run", json={**body, "args": ["--domain", "d", "--dry-run"]}).get_json()
    assert "--execute" not in j["stdout"]
    j = client.post("/api/run", json={**body, "confirm": True}).get_json()
    assert "--execute" in j["stdout"]


def test_unknown_endpoint_404(client):
    assert client.post("/api/run", json={"id": "endpoint:nope", "args": []}).status_code == 404


def test_write_script_requires_confirm(client):
    sid = "requests/data-management/publish-datasets/publish_it.py"
    assert client.post("/api/run", json={"id": sid, "args": []}).status_code == 400
    assert client.post("/api/run", json={"id": sid, "args": [], "confirm": True}).get_json()["stdout"].startswith("published")


def test_write_endpoint_requires_confirm(client):
    body = {"id": "endpoint:create-draft", "args": ["--domain", "d", "--param", "4x4=abcd-1234"]}
    assert client.post("/api/run", json=body).status_code == 400
    assert "--execute" in client.post("/api/run", json={**body, "confirm": True}).get_json()["stdout"]


def test_confirmed_run_passes_no_confirm_when_supported(client):
    sid = "requests/data-management/publish-datasets/confirmable_remove.py"
    assert client.post("/api/run", json={"id": sid, "args": [], "confirm": True}).get_json()["stdout"].startswith("noconfirm")
    j = client.post("/api/run", json={"id": sid, "args": ["--dry-run"]}).get_json()
    assert j["stdout"].startswith("would-prompt")


def test_interactive_script_blocked_unless_dry_run(client):
    sid = "requests/data-management/publish-datasets/interactive_remove.py"
    r = client.post("/api/run", json={"id": sid, "args": [], "confirm": True})
    assert r.status_code == 400 and "terminal" in r.get_json()["error"]
