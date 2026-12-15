#!/usr/bin/env python3
"""
Publish CSV to Open Data Portal

Updated to use:
- Cookie authentication from browser
- CSV file instead of Snowflake
- Dataset UID: a43z-7evg
- Domain: tyler-edp.demo.socrata.com
"""

import os
import sys
import csv
from datetime import datetime
import importlib.util
import requests

csv.field_size_limit(sys.maxsize)

# Import the authentication module
spec = importlib.util.spec_from_file_location(
    "auth_script",
    os.path.join(os.path.dirname(__file__), "..", "remove-roles", "auth-script.py")
)
auth_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(auth_module)
SocrataAuth = auth_module.SocrataAuth


# CONFIGURATION
DOMAIN = "tyler-edp.demo.socrata.com"
DATASET_ID = "a43z-7evg"
CSV_FILE = "geometry_multipolygon_1_row_550k_wkt.csv"


def publish_csv_to_socrata(csv_file_path, dataset_id, domain):
    """
    Publish CSV file to Socrata dataset using cookie authentication.

    Args:
        csv_file_path: Path to CSV file
        dataset_id: 4x4 dataset identifier
        domain: Socrata domain
    """

    upload_start_time = datetime.now().isoformat()

    # Get browser cookies for authentication
    print("Getting authentication from browser...")
    auth = SocrataAuth(domain, verbose=True)
    cookie_string = auth.get_cookies()
    csrf_token = auth.get_csrf_token()

    if not cookie_string:
        raise Exception("No cookies found - please log in to the domain in your browser")

    print()

    # Load CSV file
    print(f"Loading CSV file: {csv_file_path}")

    if not os.path.exists(csv_file_path):
        raise FileNotFoundError(f"CSV file not found: {csv_file_path}")

    # Read CSV and convert to list of dicts
    with open(csv_file_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        data = [{k: v for k, v in row.items() if v != ''} for row in reader]
        row_count = len(data)

    print(f"Loaded {row_count} rows from CSV")
    print()

    # Publish to Socrata using SODA API
    print(f"Publishing {row_count} rows to dataset {dataset_id}...")

    url = f"https://{domain}/resource/{dataset_id}.json"

    headers = {
        "Cookie": cookie_string,
        "Content-Type": "application/json"
    }

    if csrf_token:
        headers["X-CSRF-Token"] = csrf_token

    # Use upsert method (can also use PUT for replace)
    response = requests.post(url, json=data, headers=headers, timeout=900)

    print(f"Response status: {response.status_code}")

    if response.status_code not in [200, 201]:
        print(f"Error response: {response.text[:500]}")
        response.raise_for_status()

    result = response.json()

    errors = int(result.get("Errors", 0))
    created = int(result.get("Rows Created", 0))
    updated = int(result.get("Rows Updated", 0))

    if errors > 0:
        raise RuntimeError(f"Socrata reported row errors: {result}")

    if created + updated != row_count:
        raise RuntimeError(
            f"Expected {row_count} processed rows, but Socrata reported: {result}"
        )

    print(f'✓ Dataset {dataset_id} updated successfully')
    print(f'  Rows processed: {row_count}')
    print(f'  Upload time: {upload_start_time}')
    print(f'  Response: {result}')


def main():
    csv_file = os.path.join(os.path.dirname(__file__), CSV_FILE)

    print(f"Publishing to Open Data Portal")
    print("=" * 70)
    print(f"Domain: {DOMAIN}")
    print(f"Dataset: {DATASET_ID}")
    print(f"Source: {CSV_FILE}")
    print("=" * 70)
    print()

    try:
        publish_csv_to_socrata(csv_file, DATASET_ID, DOMAIN)
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        print(f"\nError: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
