#!/usr/bin/env python3

"""
Catalog Users - Cookie Authentication (read-only GET)

Hits https://api.us.socrata.com/api/catalog/v1/users and prints the response.

Auth (first match wins):
  1. SOCRATA_COOKIE env var - full Cookie header copied from browser DevTools
  2. Browser cookies for --cookie-domain (default: DOMAIN) via browser_cookie3

Usage:
  SOCRATA_COOKIE='...' python3 catalog-users-cookie-auth.py
  python3 catalog-users-cookie-auth.py --out users.json
"""

import argparse
import json
import os
import sys

import requests

DOMAIN = "datahub.austintexas.gov"
CATALOG_URL = "https://api.us.socrata.com/api/catalog/v1/users"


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
    p = argparse.ArgumentParser(description="Fetch catalog users using cookie auth")
    p.add_argument("--domain", default=DOMAIN)
    p.add_argument("--cookie-domain", default=None,
                   help="Domain to read browser cookies from (default: --domain)")
    p.add_argument("--offset", type=int, default=0)
    p.add_argument("--limit", type=int, default=10000)
    p.add_argument("--out", help="Also write the raw response body to this file")
    args = p.parse_args()

    cookies = os.environ.get("SOCRATA_COOKIE") or get_browser_cookies(
        args.cookie_domain or args.domain)
    if not cookies:
        print(f"❌ No cookies. Set SOCRATA_COOKIE or log in to https://{args.domain}",
              file=sys.stderr)
        sys.exit(1)

    params = {
        "search_context": args.domain,
        "domain": args.domain,
        "offset": args.offset,
        "limit": args.limit,
    }
    r = requests.get(CATALOG_URL, params=params,
                     headers={"Cookie": cookies, "Accept": "application/json"},
                     timeout=60)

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

    if isinstance(data, dict) and isinstance(data.get("results"), list):
        print(f"→ results: {len(data['results'])}, resultSetSize: {data.get('resultSetSize')}",
              file=sys.stderr)
    print(json.dumps(data, indent=2)[:5000])
    sys.exit(0 if r.ok else 1)


if __name__ == "__main__":
    main()
