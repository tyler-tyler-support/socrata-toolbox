#!/usr/bin/env python3

"""
Update User Access Audit (with catalog pagination)

Same as update_user_access.py, except fetch_catalog_results pages through the
Socrata catalog API using limit/offset instead of taking only the first page.
The catalog API defaults to (and caps at) 100 results per request, so users
with more than 100 owned or shared assets were silently truncated before.

For every user in users_rdw.csv, queries the Socrata catalog API to find every
asset the user has access to -- either as owner, or as someone shared_to
directly or via a team -- and writes a combined CSV showing which users have
access to which assets. Output feeds:
https://rdw-internal.data.eu.socrata.com/d/8vqr-bvsu (replaced manually).

Uses browser cookie authentication (see ../remove-roles/auth-script.py),
following the same pattern as ../paged-csv-export/paged-export-cookie-auth.py.
"""

import csv
import importlib.util
import os
import sys
import time
from typing import Any, Dict, List

import requests

# Import the cookie-based auth module from ../remove-roles/auth-script.py
spec = importlib.util.spec_from_file_location(
    "auth_script",
    os.path.join(os.path.dirname(__file__), "..", "remove-roles", "auth-script.py")
)
auth_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(auth_module)
SocrataAuth = auth_module.SocrataAuth


DOMAIN = "rdw-internal.data.eu.socrata.com"
INPUT_CSV = os.path.join(os.path.dirname(__file__), "users_rdw.csv")
OUTPUT_CSV = os.path.expanduser("~/Downloads/rdw2.csv")
EXCLUDED_EMAILS = {"shpv@rdw.nl"}
CATALOG_URL = f"https://{DOMAIN}/api/catalog/v1"

# The catalog API's max page size is 100; anything with more results needs
# multiple requests via offset.
CATALOG_PAGE_SIZE = 100


def fetch_catalog_results(params_suffix: str, headers: Dict[str, str]) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    offset = 0

    while True:
        url = (
            f"{CATALOG_URL}?domains={DOMAIN}&search_context={DOMAIN}"
            f"&show_unsupported_data_federated_assets=false&show_visibility=true"
            f"&limit={CATALOG_PAGE_SIZE}&offset={offset}{params_suffix}"
        )
        response = requests.get(url, headers=headers, timeout=60)
        response.raise_for_status()
        page = response.json().get("results", [])
        results.extend(page)

        if len(page) < CATALOG_PAGE_SIZE:
            break

        offset += CATALOG_PAGE_SIZE
        time.sleep(0.2)

    return results


def assets_to_rows(results: List[Dict[str, Any]], user_uid: str, owner: bool) -> List[Dict[str, Any]]:
    rows = []
    for item in results:
        resource = item.get("resource", {})
        rows.append({
            "name": resource.get("name"),
            "asset_uid": resource.get("id"),
            "asset_link": f"https://{DOMAIN}/d/{resource.get('id')}",
            "type": resource.get("type"),
            "owner": owner,
            "user": user_uid,
        })
    return rows


def main() -> None:
    print("=" * 70)
    print("RDW USER ACCESS AUDIT (paged)")
    print("=" * 70)
    print(f"Domain: {DOMAIN}")
    print(f"Input: {INPUT_CSV}")
    print(f"Output: {OUTPUT_CSV}")
    print("=" * 70)
    print()

    auth = SocrataAuth(DOMAIN, verbose=True)

    print("\nTesting authentication...")
    if not auth.test_authentication():
        print(f"\n❌ Authentication failed. Please ensure you're logged into {DOMAIN} in your browser and try again.")
        sys.exit(1)

    print("\n✅ Authentication successful! Starting audit...\n")

    headers = auth.build_headers()

    with open(INPUT_CSV, newline="", encoding="utf-8") as f:
        users = list(csv.DictReader(f))

    access_rows: List[Dict[str, Any]] = []

    for i, user in enumerate(users, start=1):
        user_uid = user["UID"]
        team_ids = [t for t in user.get("Team ID(s)", "").split(";") if t]
        shared_to_suffix = "".join(f"&shared_to={team_id}" for team_id in team_ids)

        try:
            owns = fetch_catalog_results(f"&for_user={user_uid}", headers)
            shared = fetch_catalog_results(f"&shared_to={user_uid}{shared_to_suffix}", headers)
        except requests.exceptions.RequestException as e:
            print(f"  [{i}/{len(users)}] ❌ {user_uid}: {e}")
            continue

        combined = assets_to_rows(owns, user_uid, owner=True) + assets_to_rows(shared, user_uid, owner=False)
        if not combined:
            # Keep a placeholder row so users with no assets still survive the merge below,
            # matching the R script's `results[1]` (all-NA row) fallback.
            combined = [{
                "name": None, "asset_uid": None, "asset_link": None,
                "type": None, "owner": None, "user": user_uid,
            }]
        access_rows.extend(combined)

        print(f"[{i}/{len(users)}] {user_uid}: {len(owns)} owned, {len(shared)} shared")
        time.sleep(0.5)

    users_by_uid = {u["UID"]: u for u in users}
    fieldnames = list(users[0].keys()) + ["name", "asset_uid", "asset_link", "type", "owner"]

    final_rows = []
    for row in access_rows:
        user = users_by_uid.get(row["user"])
        if user is None or user.get("Email Address") in EXCLUDED_EMAILS:
            continue
        merged = {**user, **row}
        del merged["user"]
        final_rows.append(merged)

    dupe_counts: Dict[Any, int] = {}
    for row in final_rows:
        key = (row.get("Email Address"), row.get("asset_uid"))
        dupe_counts[key] = dupe_counts.get(key, 0) + 1
    dupes = {k: v for k, v in dupe_counts.items() if v > 1}
    if dupes:
        print(f"\n⚠️  {len(dupes)} (email, asset_uid) combinations appear more than once:")
        for (email, asset_uid), count in list(dupes.items())[:20]:
            print(f"   {email} / {asset_uid}: {count}")

    os.makedirs(os.path.dirname(OUTPUT_CSV), exist_ok=True)
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(final_rows)

    print(f"\nDone. Wrote {len(final_rows):,} rows to {OUTPUT_CSV}")
    print("⚠️  This file contains email addresses -- do not commit it to version control.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        sys.exit(130)
