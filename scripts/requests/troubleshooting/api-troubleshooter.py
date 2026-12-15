"""Call a Socrata troubleshooting endpoint from endpoints.json (ported from nacho's API Troubleshooting tab).

GET endpoints run immediately. POST/PUT/PATCH/DELETE endpoints are a dry run (print the request only)
unless --execute is given. Auth comes from env: SOCRATA_COOKIE (+ SOCRATA_CSRF) or API_KEY/API_SECRET.

Examples:
  api-troubleshooter.py --list
  api-troubleshooter.py --endpoint "Revision History" --domain data.example.gov --param 4x4=abcd-1234
  api-troubleshooter.py --endpoint "Delete Asset" --domain data.example.gov --param 4x4=abcd-1234 --execute
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import quote

import requests

ENDPOINTS_FILE = Path(__file__).with_name("endpoints.json")
PLACEHOLDER = re.compile(r"\{(\w+)\}")
TIMEOUT = 60


def load_endpoints() -> list[dict]:
    return json.loads(ENDPOINTS_FILE.read_text())


def find_endpoint(endpoints: list[dict], name: str) -> dict:
    for e in endpoints:
        if e["name"].lower() == name.lower():
            return e
    raise ValueError(f"Unknown endpoint {name!r}. Use --list.")


def build_url(template: str, domain: str, params: dict) -> str:
    values = {**params, "domain": domain}
    missing = [p for p in PLACEHOLDER.findall(template) if not values.get(p)]
    if missing:
        raise ValueError("Missing parameters: " + ", ".join(missing) + " (use --param name=value)")
    return PLACEHOLDER.sub(lambda m: values[m.group(1)] if m.group(1) == "domain" else quote(values[m.group(1)], safe=""), template)


def auth_headers() -> dict:
    headers = {"Accept": "application/json"}
    if os.environ.get("SOCRATA_COOKIE"):
        headers["Cookie"] = os.environ["SOCRATA_COOKIE"]
        if os.environ.get("SOCRATA_CSRF"):
            headers["X-CSRF-Token"] = os.environ["SOCRATA_CSRF"]
    return headers


def request_auth():
    key, secret = os.environ.get("API_KEY"), os.environ.get("API_SECRET")
    return (key, secret) if key and secret else None


def parse_params(pairs: list[str]) -> dict:
    out = {}
    for p in pairs:
        if "=" not in p:
            raise ValueError(f"--param expects name=value, got {p!r}")
        k, v = p.split("=", 1)
        out[k.strip()] = v
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--list", action="store_true", help="List endpoints and exit")
    ap.add_argument("--endpoint", help="Endpoint name (see --list)")
    ap.add_argument("--domain", help="Socrata domain, e.g. data.example.gov")
    ap.add_argument("--param", action="append", default=[], help="Placeholder value, name=value (repeatable)")
    ap.add_argument("--body", help="JSON request body for POST/PUT/PATCH")
    ap.add_argument("--execute", action="store_true", help="Actually send non-GET requests (default: dry run)")
    ap.add_argument("--dry-run", action="store_true", help="Print the request without sending (any method)")
    args = ap.parse_args(argv)

    endpoints = load_endpoints()
    if args.list:
        for e in endpoints:
            print(f"[{e['category']}] {e['method']:6} {e['name']}: {e['description']}")
        return 0
    if not args.endpoint or not args.domain:
        ap.error("--endpoint and --domain are required (or use --list)")

    try:
        ep = find_endpoint(endpoints, args.endpoint)
        url = build_url(ep["url"], args.domain, parse_params(args.param))
        body = json.loads(args.body) if args.body else None
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2

    method = ep["method"]
    if args.dry_run or (method != "GET" and not args.execute):
        print(f"DRY RUN: {method} {url}")
        if body is not None:
            print(json.dumps(body, indent=2))
        return 0

    resp = requests.request(method, url, headers=auth_headers(), auth=request_auth(), json=body, timeout=TIMEOUT)
    print(f"{method} {url} -> {resp.status_code}")
    try:
        print(json.dumps(json.loads(resp.text), indent=2))
    except ValueError:
        print(resp.text)
    return 0 if resp.status_code < 400 else 1


if __name__ == "__main__":
    sys.exit(main())
