import importlib.util
import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "requests" / "troubleshooting" / "api-troubleshooter.py"
ENDPOINTS = ROOT / "scripts" / "requests" / "troubleshooting" / "endpoints.json"


@pytest.fixture
def ts():
    spec = importlib.util.spec_from_file_location("api_troubleshooter", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_endpoints_file_has_nacho_categories():
    data = json.loads(ENDPOINTS.read_text())
    assert len(data) >= 39
    assert {e["category"] for e in data} <= {"Datasets", "Publishing", "Users & Roles", "Admin", "Other"}
    assert all({"name", "method", "description", "url", "category"} <= set(e) for e in data)


def test_build_url_fills_placeholders(ts):
    url = ts.build_url("https://{domain}/api/views/{4x4}", "d.example.com", {"4x4": "abcd-1234"})
    assert url == "https://d.example.com/api/views/abcd-1234"


def test_build_url_reports_missing_params(ts):
    with pytest.raises(ValueError, match="4x4"):
        ts.build_url("https://{domain}/api/views/{4x4}", "d.example.com", {})


def test_build_url_quotes_values(ts):
    url = ts.build_url("https://{domain}/x?q={query}", "d", {"query": "a b&c"})
    assert url.endswith("?q=a%20b%26c")


def test_find_endpoint_case_insensitive_and_unknown(ts):
    eps = [{"name": "Health Check"}]
    assert ts.find_endpoint(eps, "health check") == eps[0]
    with pytest.raises(ValueError):
        ts.find_endpoint(eps, "nope")


def test_get_runs_request(ts, monkeypatch, capsys):
    resp = MagicMock(status_code=200, text='{"ok": true}')
    req = MagicMock(return_value=resp)
    monkeypatch.setattr(ts.requests, "request", req)
    monkeypatch.setenv("SOCRATA_COOKIE", "c=1")
    rc = ts.main(["--endpoint", "Health Check", "--domain", "d.example.com"])
    assert rc == 0
    method, url = req.call_args[0]
    assert (method, url) == ("GET", "https://d.example.com/api/health")
    assert req.call_args[1]["headers"]["Cookie"] == "c=1"
    assert '"ok": true' in capsys.readouterr().out


def test_non_get_dry_run_by_default_sends_nothing(ts, monkeypatch, capsys):
    req = MagicMock()
    monkeypatch.setattr(ts.requests, "request", req)
    rc = ts.main(["--endpoint", "Delete Asset", "--domain", "d", "--param", "4x4=abcd-1234"])
    assert rc == 0
    req.assert_not_called()
    assert "DRY RUN" in capsys.readouterr().out


def test_non_get_execute_sends(ts, monkeypatch):
    resp = MagicMock(status_code=200, text="{}")
    req = MagicMock(return_value=resp)
    monkeypatch.setattr(ts.requests, "request", req)
    ts.main(["--endpoint", "Delete Asset", "--domain", "d", "--param", "4x4=abcd-1234", "--execute"])
    assert req.call_args[0][0] == "DELETE"


def test_no_secrets_printed(ts, monkeypatch, capsys):
    resp = MagicMock(status_code=200, text="{}")
    monkeypatch.setattr(ts.requests, "request", MagicMock(return_value=resp))
    monkeypatch.setenv("SOCRATA_COOKIE", "secret-cookie")
    ts.main(["--endpoint", "Health Check", "--domain", "d"])
    assert "secret-cookie" not in capsys.readouterr().out


def test_list(ts, capsys):
    assert ts.main(["--list"]) == 0
    assert "Health Check" in capsys.readouterr().out


def test_failure_exit_code(ts, monkeypatch):
    monkeypatch.setattr(ts.requests, "request", MagicMock(return_value=MagicMock(status_code=500, text="boom")))
    assert ts.main(["--endpoint", "Health Check", "--domain", "d"]) == 1
