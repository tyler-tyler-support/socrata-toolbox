#!/usr/bin/env python3

"""
Remove User from Role - Single User (Cookie Authentication)

Makes a DELETE request to /api/roles/{ROLE_ID}/users/{USER_ID} using your
logged-in browser session cookies (no API key needed).

IMPORTANT:
- You must be logged in to the domain in your browser as an admin
- Always run with --dry-run first (default)
"""

import argparse
import os
import sys
from urllib.parse import unquote
from typing import Optional, Tuple

import browser_cookie3
import requests

# Target
DOMAIN = "data.wa.gov"
ROLE_ID = "3"
USER_ID = "s4di-pdzp"


def get_browser_cookies(domain: str) -> Tuple[Optional[str], Optional[str]]:
    """Return (cookie_string, csrf_token_from_cookie) from the first browser that has cookies."""
    for name in ("chrome", "firefox", "safari"):
        try:
            cookies = list(getattr(browser_cookie3, name)(domain_name=domain))
        except Exception:
            continue
        if cookies:
            cookie_str = "; ".join(f"{c.name}={c.value}" for c in cookies)
            csrf = next(
                (c.value for c in cookies if c.name in ("socrata-csrf-token", "csrf-token")),
                None,
            )
            print(f"  ✓ Found {len(cookies)} cookies from {name.title()}")
            return cookie_str, csrf
    return None, None


def get_csrf_token(domain: str, cookies: str) -> Optional[str]:
    """Fetch a CSRF token from the API using the session cookies."""
    try:
        r = requests.get(
            f"https://{domain}/api/users/current",
            headers={"Cookie": cookies},
            timeout=30,
        )
        return r.headers.get("X-CSRF-Token") or r.headers.get("x-csrf-token")
    except requests.exceptions.RequestException as e:
        print(f"  ❌ Error fetching CSRF token: {e}")
        return None


def remove_user_from_role(domain, role_id, user_id, cookies, csrf_token, dry_run=True):
    url = f"https://{domain}/api/roles/{role_id}/users/{user_id}"

    if dry_run:
        return (True, f"DRY RUN: Would DELETE {url}")

    headers = {"Cookie": cookies, "Accept": "application/json"}
    if csrf_token:
        headers["X-CSRF-Token"] = csrf_token

    try:
        response = requests.delete(url, headers=headers, timeout=30)
        print(f"→ Response status: {response.status_code}")
        if response.status_code in (200, 204):
            return (True, f"Successfully removed user {user_id} from role {role_id}")
        error_text = response.text[:500] if response.text else "(no response body)"
        return (False, f"Failed with status {response.status_code}: {error_text}")
    except requests.exceptions.RequestException as e:
        return (False, f"Request error: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Remove a user from a role using browser cookies",
        epilog=f"Target: DELETE https://{DOMAIN}/api/roles/{ROLE_ID}/users/{USER_ID}",
    )
    parser.add_argument("--dry-run", action="store_true", default=True,
                        help="Simulate only (default)")
    parser.add_argument("--execute", action="store_true",
                        help="Actually execute (prompts for confirmation)")
    parser.add_argument("--no-confirm", action="store_true",
                        help="Skip confirmation prompt (use with caution!)")
    args = parser.parse_args()
    dry_run = not args.execute

    print("=" * 70)
    print("REMOVE USER FROM ROLE (COOKIE AUTH)")
    print("=" * 70)
    print(f"Domain:  {DOMAIN}")
    print(f"Role ID: {ROLE_ID}")
    print(f"User ID: {USER_ID}")
    print(f"Mode:    {'DRY RUN (no changes will be made)' if dry_run else 'EXECUTE (changes will be made)'}")
    print("=" * 70)

    full_cookie = os.environ.get("SOCRATA_COOKIE")
    session = os.environ.get("SOCRATA_SESSION")
    if full_cookie:
        # Full Cookie header copied from browser DevTools
        print("Using full cookie header from SOCRATA_COOKIE env var")
        cookies = full_cookie
        csrf_token = next(
            (unquote(p.split("=", 1)[1]) for p in (x.strip() for x in full_cookie.split(";"))
             if p.startswith("socrata-csrf-token=")),
            None,
        )
    elif session:
        # Manual mode: session value (and optional CSRF) supplied via env vars
        print("Using session from SOCRATA_SESSION env var")
        csrf_token = unquote(os.environ.get("SOCRATA_CSRF", session))
        cookies = f"_core_session_id={session}; socrata-csrf-token={csrf_token}"
    else:
        print("Getting authentication from browser...")
        cookies, csrf_token = get_browser_cookies(DOMAIN)
    if not cookies:
        print(f"\n❌ Could not get browser cookies. Log in to https://{DOMAIN} and retry.")
        sys.exit(1)

    if not dry_run:
        if not csrf_token:
            csrf_token = get_csrf_token(DOMAIN, cookies)
            print("  ✓ Got CSRF token from API" if csrf_token
                  else "  ⚠️  No CSRF token - request may fail")
        if not args.no_confirm:
            print("\n⚠️  This will remove the user from the role and cannot be undone!")
            if input("Type 'CONFIRM' to proceed: ").strip() != "CONFIRM":
                print("❌ Cancelled")
                sys.exit(0)

    success, message = remove_user_from_role(
        DOMAIN, ROLE_ID, USER_ID, cookies, csrf_token, dry_run
    )
    print(("✅ " if success else "❌ ") + message)
    if dry_run:
        print("⚠️  DRY RUN - run with --execute to make the change")
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
