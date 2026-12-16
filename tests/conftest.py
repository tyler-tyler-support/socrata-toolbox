import pytest

from portal.app import create_app


@pytest.fixture
def scripts_dir(tmp_path):
    root = tmp_path / "scripts"
    d = root / "requests" / "user-management" / "remove-roles"
    d.mkdir(parents=True)
    (d / "remove-users.py").write_text(
        '"""Remove users from roles.\n\nDestructive."""\n'
        "import argparse, os, sys\n"
        "p = argparse.ArgumentParser()\n"
        "p.add_argument('--dry-run', action='store_true')\n"
        "p.add_argument('--execute', action='store_true')\n"
        "a = p.parse_args()\n"
        "print('dry' if a.dry_run else 'exec' if a.execute else 'none')\n"
        "print('cookie=' + os.environ.get('SOCRATA_COOKIE', ''))\n"
    )
    g = root / "requests" / "configurations"
    g.mkdir(parents=True)
    (g / "get-configs.py").write_text(
        '"""Get configs."""\nimport sys\nprint("args:", sys.argv[1:])\n'
    )
    (g / "README.md").write_text("# Config scripts\nUse get-configs first.")
    (g / "slow.py").write_text("import time\ntime.sleep(5)\n")
    t = root / "requests" / "troubleshooting"
    t.mkdir(parents=True)
    (t / "endpoints.json").write_text(
        '[{"name": "Health Check", "method": "GET", "description": "Ping.", "url": "https://{domain}/api/health", "category": "Other", "internal": true, "risk": "read"},'
        ' {"name": "Delete Asset", "method": "DELETE", "description": "Remove asset.", "url": "https://{domain}/api/views/{4x4}", "category": "Admin", "internal": true, "risk": "destructive"}, {"name": "Create Draft", "method": "POST", "description": "Make draft.", "url": "https://{domain}/api/views/{4x4}/publication", "category": "Publishing", "internal": true, "risk": "write"}]'
    )
    (t / "api-troubleshooter.py").write_text(
        '"""Stub troubleshooter."""\nimport sys\nprint("ts:", sys.argv[1:])\n'
    )
    m = root / "requests" / "data-management" / "publish-datasets"
    m.mkdir(parents=True)
    (m / "publish_it.py").write_text('"""Publish."""\nimport argparse\nprint("published")\n')
    (m / "interactive_remove.py").write_text('"""Asks."""\nanswer = input("CONFIRM? ")\n')
    (m / "confirmable_remove.py").write_text(
        '"""Asks unless told."""\nimport argparse, sys\n'
        'p = argparse.ArgumentParser(); p.add_argument("--no-confirm", action="store_true"); p.add_argument("--dry-run", action="store_true")\n'
        'a = p.parse_args()\nprint("noconfirm" if a.no_confirm else "would-prompt")\n'
    )
    (m / "baked.py").write_text('"""Baked config."""\nDOMAIN = "x"\nprint(DOMAIN)\n')
    (root / "catalog-meta.json").write_text(
        '{"_docs": {"guide.md": ["Admin/"]}, "requests/configurations/slow.py": {"title": "Slow thing", "status": "legacy", "replaced_by": "requests/configurations/get-configs.py"},'
        ' "requests/data-management/publish-datasets/baked.py": {"status": "helper"},'
        ' "requests/troubleshooting/api-troubleshooter.py": {"status": "hidden"}}'
    )
    (root / "utilities" / "shared").mkdir(parents=True)
    (root / "utilities" / "shared" / "_private.py").write_text("")
    return root


@pytest.fixture
def docs_dir(tmp_path):
    d = tmp_path / "docs"
    d.mkdir()
    (d / "guide.md").write_text("# Guide")
    (d / "page.html").write_text("<h1>hi</h1>")
    (d / "secret.txt").write_text("nope")
    return d


@pytest.fixture
def dist_dir(tmp_path):
    d = tmp_path / "dist"
    d.mkdir()
    (d / "index.html").write_text("<title>Socrata Toolbox</title>")
    (d / "app.js").write_text("console.log(1)")
    return d


@pytest.fixture
def client(scripts_dir, docs_dir, dist_dir):
    app = create_app(scripts_dir=scripts_dir, docs_dir=docs_dir, run_timeout=1, dist_dir=dist_dir)
    app.config["TESTING"] = True
    return app.test_client()
