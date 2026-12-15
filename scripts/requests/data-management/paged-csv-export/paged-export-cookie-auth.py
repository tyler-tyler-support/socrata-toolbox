#!/usr/bin/env python3

import csv
import json
import os
import sys
import time
from typing import Any, Dict, Iterable, List, Optional

import requests
import importlib.util

# Import the authentication module from parent directory
spec = importlib.util.spec_from_file_location(
    "auth_script",
    os.path.join(os.path.dirname(__file__), "..", "remove-roles", "auth-script.py")
)
auth_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(auth_module)
SocrataAuth = auth_module.SocrataAuth


# CONFIGURATION
# Update these values for your dataset
DOMAIN = "data.cityofnewyork.us"  # Change to your domain
DATASET_ID = "nc67-uf89"  # Change to your dataset ID
ENDPOINT = f"https://{DOMAIN}/api/v3/views/{DATASET_ID}/query.json"
OUTPUT_CSV = f"{DATASET_ID}.csv"
CHECKPOINT_FILE = f"{DATASET_ID}.checkpoint.json"

# Tune this based on performance and timeout behavior.
PAGE_SIZE = 100_000

# Maximum rows to export (set to None for unlimited)
MAX_ROWS = None  # Full export

# Checkpoint frequency (saves progress every N rows)
CHECKPOINT_INTERVAL = 1_000_000

# Your provided guidance says to use "no_preserve".
# The uploaded SODA3 docs mention "discard" as the documented value when order
# does not need to be preserved, so this script can optionally fall back to that.
ORDERING_SPECIFIER = "no_preserve"
FALLBACK_ORDERING_SPECIFIER = "discard"


def soql_string(value: str) -> str:
    """Escape a Python string for a single-quoted SoQL literal."""
    return "'" + value.replace("'", "''") + "'"


def build_query(last_id: Optional[str]) -> str:
    if last_id is None:
        return f"SELECT :*, * ORDER BY :id LIMIT {PAGE_SIZE}"

    return (
        "SELECT :*, * "
        f"WHERE :id > {soql_string(last_id)} "
        f"ORDER BY :id "
        f"LIMIT {PAGE_SIZE}"
    )


def extract_rows(response_json: Any) -> List[Dict[str, Any]]:
    """
    Be tolerant of response shape.
    Most SODA query JSON responses are list-like, but this also handles wrappers.
    """
    if isinstance(response_json, list):
        return response_json

    if isinstance(response_json, dict):
        for key in ("data", "rows", "results"):
            value = response_json.get(key)
            if isinstance(value, list):
                return value

    raise ValueError(f"Unexpected response shape: {type(response_json).__name__}")


def post_query(query: str, ordering_specifier: str, auth: SocrataAuth) -> List[Dict[str, Any]]:
    headers = auth.build_headers(
        include_csrf=True,  # POST requests require CSRF token
        additional_headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
    )

    payload = {
        "query": query,
        "orderingSpecifier": ordering_specifier,
        "includeSystem": True,
        "includeSynthetic": True,
        "timeout": 600,
    }

    response = requests.post(
        ENDPOINT,
        json=payload,
        headers=headers,
        timeout=650,
    )

    # If the internal value "no_preserve" is not accepted on a domain, retry
    # once with the documented "discard" value.
    if (
        response.status_code == 400
        and ordering_specifier == ORDERING_SPECIFIER
        and FALLBACK_ORDERING_SPECIFIER
    ):
        payload["orderingSpecifier"] = FALLBACK_ORDERING_SPECIFIER
        response = requests.post(
            ENDPOINT,
            json=payload,
            headers=headers,
            timeout=650,
        )

    try:
        response.raise_for_status()
    except requests.HTTPError:
        print("Request failed.")
        print("Status:", response.status_code)
        print("Body:", response.text[:4000])
        raise

    return extract_rows(response.json())


def normalize_value(value: Any) -> Any:
    """
    CSV-friendly conversion.
    Dicts/lists are serialized compactly so nested values do not break CSV output.
    """
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, separators=(",", ":"), ensure_ascii=False)
    return value


def load_checkpoint() -> Optional[Dict[str, Any]]:
    """Load checkpoint from file if it exists."""
    if os.path.exists(CHECKPOINT_FILE):
        try:
            with open(CHECKPOINT_FILE, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return None
    return None


def save_checkpoint(last_id: str, total_rows: int, fieldnames: List[str]) -> None:
    """Save current progress to checkpoint file."""
    checkpoint = {
        "last_id": last_id,
        "total_rows": total_rows,
        "fieldnames": fieldnames,
    }
    with open(CHECKPOINT_FILE, "w") as f:
        json.dump(checkpoint, f)


def write_paged_csv(auth: SocrataAuth) -> None:
    # Try to resume from checkpoint
    checkpoint = load_checkpoint()
    if checkpoint:
        last_id = checkpoint["last_id"]
        total_rows = checkpoint["total_rows"]
        fieldnames = checkpoint["fieldnames"]
        print(f"📂 Resuming from checkpoint: {total_rows:,} rows already fetched, last :id = {last_id}")
        mode = "a"  # Append mode
    else:
        last_id = None
        total_rows = 0
        fieldnames = None
        mode = "w"  # Write mode

    writer: Optional[csv.DictWriter] = None
    output_file = None

    try:
        while True:
            query = build_query(last_id)
            rows = post_query(query, ORDERING_SPECIFIER, auth)

            if not rows:
                break

            if ":id" not in rows[-1]:
                raise KeyError(
                    "The response did not include ':id'. "
                    "Confirm the query includes system columns with SELECT :*, *."
                )

            if writer is None:
                if fieldnames is None:
                    # Use first page keys as the CSV header.
                    # SELECT :*, * should return a stable set of fields for the dataset.
                    fieldnames = list(rows[0].keys())

                output_file = open(OUTPUT_CSV, mode, newline="", encoding="utf-8")
                writer = csv.DictWriter(
                    output_file,
                    fieldnames=fieldnames,
                    extrasaction="ignore",
                )
                if mode == "w":
                    writer.writeheader()

            for row in rows:
                writer.writerow({key: normalize_value(value) for key, value in row.items()})

            total_rows += len(rows)
            last_id = str(rows[-1][":id"])

            # Save checkpoint periodically
            if total_rows % CHECKPOINT_INTERVAL < PAGE_SIZE:
                save_checkpoint(last_id, total_rows, fieldnames)
                print(f"💾 Checkpoint saved at {total_rows:,} rows")

            print(f"Wrote {total_rows:,} rows; last :id = {last_id}", flush=True)

            # Check if we've hit the max row limit
            if MAX_ROWS and total_rows >= MAX_ROWS:
                print(f"Reached maximum row limit of {MAX_ROWS:,}")
                break

            if len(rows) < PAGE_SIZE:
                break

            # Small pause to be polite to the API (removed for speed).
            # time.sleep(0.1)

    finally:
        if output_file:
            output_file.close()

    # Clean up checkpoint on successful completion
    if os.path.exists(CHECKPOINT_FILE):
        os.remove(CHECKPOINT_FILE)

    print(f"Done. Wrote {total_rows:,} rows to {OUTPUT_CSV}")


if __name__ == "__main__":
    print("=" * 70)
    print("PAGED CSV EXPORT WITH BROWSER COOKIE AUTHENTICATION")
    print("=" * 70)
    print(f"Domain: {DOMAIN}")
    print(f"Dataset: {DATASET_ID}")
    print(f"Output: {OUTPUT_CSV}")
    print("=" * 70)
    print()

    # Initialize authentication
    auth = SocrataAuth(DOMAIN, verbose=True)

    # Test authentication before starting export
    print("\nTesting authentication...")
    if not auth.test_authentication():
        print("\n❌ Authentication failed. Please ensure you're logged into")
        print(f"   {DOMAIN} in your browser and try again.")
        sys.exit(1)

    print("\n✅ Authentication successful! Starting export...\n")

    try:
        write_paged_csv(auth)
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        sys.exit(130)
