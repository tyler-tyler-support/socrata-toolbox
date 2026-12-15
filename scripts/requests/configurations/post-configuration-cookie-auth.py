#!/usr/bin/env python3

"""
POST Configuration - Cookie Authentication

POSTs to https://{domain}/api/configurations/ and prints the response.

Session cookie hardcoded for convenience (local file only - do NOT commit/share).
Overridden by the SOCRATA_COOKIE env var if set. Expires - replace when stale.

Usage:
  python3 post-configuration-cookie-auth.py --data '{"name":"Okta","type":"okta","default":true}'
  python3 post-configuration-cookie-auth.py --data @body.json
  python3 post-configuration-cookie-auth.py --out response.json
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
    p = argparse.ArgumentParser(
        description="POST to configurations using cookie auth",
        epilog="Example:\n  %(prog)s --data '{\"name\":\"Okta\",\"type\":\"okta\",\"default\":true}'"
    )
    p.add_argument("--domain", default=DOMAIN)
    p.add_argument(
        "--data",
        required=True,
        help="JSON body to POST. Use @filename to read from file, or inline JSON string."
    )
    p.add_argument("--out", help="Also write the raw response body to this file")
    args = p.parse_args()

    cookies = os.environ.get("SOCRATA_COOKIE") or COOKIE or get_browser_cookies(args.domain)
    if not cookies:
        print(f"❌ No cookies. Set SOCRATA_COOKIE or log in to https://{args.domain}", file=sys.stderr)
        sys.exit(1)

    # Parse the data argument
    if args.data.startswith("@"):
        # Read from file
        try:
            with open(args.data[1:], "r", encoding="utf-8") as f:
                body = json.load(f)
        except Exception as e:
            print(f"❌ Error reading file {args.data[1:]}: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        # Parse inline JSON
        try:
            body = json.loads(args.data)
        except json.JSONDecodeError as e:
            print(f"❌ Invalid JSON: {e}", file=sys.stderr)
            sys.exit(1)

    url = f"https://{args.domain}/api/configurations/"

    # Extract CSRF token from cookies for the header
    csrf_token = None
    for cookie in cookies.split(";"):
        if "socrata-csrf-token=" in cookie:
            csrf_token = cookie.split("=", 1)[1].strip()
            break

    headers = {
        "Cookie": cookies,
        "Accept": "application/json",
        "Content-Type": "application/json"
    }
    if csrf_token:
        headers["X-CSRF-Token"] = csrf_token
        print(f"→ X-CSRF-Token: {csrf_token[:40]}...", file=sys.stderr)

    print(f"→ POST {url}", file=sys.stderr)
    print(f"→ Body: {json.dumps(body)}", file=sys.stderr)

    r = requests.post(url, json=body, headers=headers, timeout=60)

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

    print(json.dumps(data, indent=2)[:5000])
    sys.exit(0 if r.ok else 1)


if __name__ == "__main__":
    main()
