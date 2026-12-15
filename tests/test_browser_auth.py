import sys
from types import SimpleNamespace

import pytest

from portal.browser_auth import BrowserAuthError, read_browser_cookies


def test_read_uses_only_the_chosen_browser(monkeypatch):
    calls = []

    def chrome(domain_name):
        calls.append("chrome")
        return [SimpleNamespace(name="a", value="b")]

    def edge(domain_name):
        calls.append("edge")  # would trigger a keychain prompt
        return []

    monkeypatch.setitem(sys.modules, "browser_cookie3", SimpleNamespace(chrome=chrome, edge=edge))
    assert [c.name for c in read_browser_cookies("data.example.gov")] == ["a"]  # defaults to chrome
    assert calls == ["chrome"]
    with pytest.raises(BrowserAuthError, match="edge"):
        read_browser_cookies("data.example.gov", "edge")
    assert calls == ["chrome", "edge"]


def test_read_rejects_unknown_browser():
    with pytest.raises(BrowserAuthError, match="Unsupported browser"):
        read_browser_cookies("data.example.gov", "netscape")


def test_read_raises_when_library_missing(monkeypatch):
    monkeypatch.setitem(sys.modules, "browser_cookie3", None)
    with pytest.raises(BrowserAuthError, match="browser_cookie3"):
        read_browser_cookies("data.example.gov")


def test_read_raises_when_no_browser_has_cookies(monkeypatch):
    monkeypatch.setitem(sys.modules, "browser_cookie3", SimpleNamespace(chrome=lambda domain_name: []))
    with pytest.raises(BrowserAuthError, match="No cookies"):
        read_browser_cookies("data.example.gov")
