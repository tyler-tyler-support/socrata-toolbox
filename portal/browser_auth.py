"""Pull a Socrata login (session cookie + CSRF token) out of the local browser's cookie store.

The nacho extension reads the same two cookies off live tab requests
(`_frontend_session`, `socrata-csrf-token`). A local server can't watch tabs, so it reads the
browser's cookie jar via browser_cookie3 instead. Values are never logged or returned.
"""
import re
from types import SimpleNamespace

SESSION_COOKIE = "_frontend_session"
CSRF_COOKIE = "socrata-csrf-token"
BROWSERS = ("chrome", "firefox", "safari", "edge", "brave")
DOMAIN_RE = re.compile(r"^(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}$", re.I)


class BrowserAuthError(Exception):
    pass


def valid_domain(domain) -> bool:
    return isinstance(domain, str) and bool(DOMAIN_RE.match(domain))


def read_browser_cookies(domain: str, browser: str = "chrome") -> list:
    """Read one browser only: each browser's cookie jar triggers its own macOS keychain prompt."""
    if browser not in BROWSERS:
        raise BrowserAuthError(f"Unsupported browser: {browser}")
    try:
        import browser_cookie3
    except ImportError as e:
        raise BrowserAuthError("browser_cookie3 is not installed: pip install browser_cookie3") from e
    try:
        cookies = list(getattr(browser_cookie3, browser)(domain_name=domain))
    except Exception as e:
        raise BrowserAuthError(f"Could not read {browser} cookies ({type(e).__name__}). Keychain access denied?") from e
    if not cookies:
        raise BrowserAuthError(f"No cookies for {domain} in {browser}. Log in there first.")
    return cookies


def extract_auth(cookies) -> dict:
    """Cookie header for scripts (SOCRATA_COOKIE) plus the CSRF token (SOCRATA_CSRF) if present."""
    pairs = {c.name: c.value for c in cookies}
    if SESSION_COOKIE not in pairs:
        raise BrowserAuthError(f"No {SESSION_COOKIE} cookie: log in to the domain in your browser first.")
    out = {"SOCRATA_COOKIE": "; ".join(f"{k}={v}" for k, v in pairs.items())}
    if pairs.get(CSRF_COOKIE):
        out["SOCRATA_CSRF"] = pairs[CSRF_COOKIE]
    return out


def parse_cookie_header(header: str) -> list:
    """`a=1; b=2` -> cookie-like objects (name/value), same shape browser_cookie3 returns."""
    out = []
    for part in header.split(";"):
        name, sep, value = part.strip().partition("=")
        if name and sep:
            out.append(SimpleNamespace(name=name, value=value))
    return out
