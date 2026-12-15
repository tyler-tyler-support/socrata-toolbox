#!/usr/bin/env python3

"""
Get Configurations - Cookie Authentication (read-only GET)

GETs https://{domain}/api/configurations/ and prints the response.
Optional --path lets you probe related endpoints (e.g. "configurations/for").

Auth (first match wins):
  1. SOCRATA_COOKIE env var - full Cookie header copied from browser DevTools
  2. COOKIE constant below
  3. Browser cookies for the domain via browser_cookie3 (Chrome/Firefox/Safari)

Usage:
  SOCRATA_COOKIE='...' python3 get-configurations-cookie-auth.py
  python3 get-configurations-cookie-auth.py --out configs.json
"""

import argparse
import json
import os
import sys

import requests

DOMAIN = "tyler-edp.demo.socrata.com"

# Session cookie: set SOCRATA_COOKIE env var (never hardcode or commit it).
COOKIE = ""


def get_browser_cookies(domain):
    import browser_cookie3
    for name in ("chrome", "firefox", "safari"):
        try:
            cookies = list(getattr(browser_cookie3, name)(domain_name=domain))
        except Exception:
            continue
        if cookies:
            print(f"✓ Found {len(cookies)} cookies from {name.title()}", file=sys.stderr)
            return "; ".join(f"{c.name}={c.value}" for c in cookies)
    return None


def main():
    p = argparse.ArgumentParser(description="GET configurations using cookie auth")
    p.add_argument("--domain", default=DOMAIN)
    p.add_argument("--path", default="configurations/", help="Path under /api/ (default: configurations/)")
    p.add_argument("--out", help="Also write the raw response body to this file")
    args = p.parse_args()

    cookies = os.environ.get("SOCRATA_COOKIE") or COOKIE or get_browser_cookies(args.domain)
    if not cookies:
        print(f"❌ No cookies. Set SOCRATA_COOKIE or log in to https://{args.domain}", file=sys.stderr)
        sys.exit(1)

    url = f"https://{args.domain}/api/{args.path.lstrip('/')}"
    r = requests.get(url, headers={"Cookie": cookies, "Accept": "application/json"}, timeout=60)

    print(f"→ GET {r.url}", file=sys.stderr)
    print(f"→ Status: {r.status_code}", file=sys.stderr)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(r.text)
        print(f"→ Wrote {len(r.text)} bytes to {args.out}", file=sys.stderr)

    try:
        data = r.json()
    except ValueError:
        print(r.text[:2000])
        sys.exit(0 if r.ok else 1)

    if isinstance(data, list):
        print(f"→ {len(data)} configuration(s)", file=sys.stderr)
    print(json.dumps(data, indent=2)[:5000])
    sys.exit(0 if r.ok else 1)


if __name__ == "__main__":
    main()
