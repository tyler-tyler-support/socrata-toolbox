#!/usr/bin/env python3
"""
Dataset Exporter - Cookie Authentication Version

Fetches all datasets from a Socrata domain and exports them to CSV files.
Uses cookie-based authentication extracted from browser.
"""

import os
import sys
from datetime import datetime
from typing import Any, Dict, List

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


# Configuration
DOMAIN = "dati.lombardia.it"  # Change to your target domain
CATALOG_ENDPOINT = f"https://{DOMAIN}/api/catalog/v1"

# Export settings
MAX_DATASETS = 5  # Limit for testing


def fetch_datasets(domain: str, cookie_string: str = None, limit: int = 10000) -> List[Dict[str, Any]]:
    """
    Fetch all datasets from a Socrata domain using the Discovery API.

    Args:
        domain: The domain to query (e.g., 'data.seattle.gov')
        cookie_string: Cookie string for authentication (optional)
        limit: Maximum number of datasets to return (default: 10000)

    Returns:
        List of dataset metadata dictionaries
    """
    headers = {
        "Accept": "application/json",
    }

    if cookie_string:
        headers["Cookie"] = cookie_string

    params = {
        "domains": domain,
        "limit": limit,
        "only": "datasets"
    }

    try:
        response = requests.get(
            CATALOG_ENDPOINT,
            params=params,
            headers=headers,
            timeout=60
        )

        response.raise_for_status()
        data = response.json()

        return data.get("results", [])

    except requests.HTTPError as e:
        print(f"HTTP Error: {e.response.status_code}")
        print(f"Response: {e.response.text[:500]}")
        raise
    except requests.RequestException as e:
        print(f"Request failed: {e}")
        raise


def export_dataset(domain: str, dataset_id: str, output_path: str, cookie_string: str = None) -> bool:
    """
    Export a single dataset to CSV.

    Args:
        domain: The domain hosting the dataset
        dataset_id: The 4x4 dataset ID
        output_path: Path to save the CSV file
        cookie_string: Cookie string for authentication (optional)

    Returns:
        True if successful, False otherwise
    """
    url = f"https://{domain}/resource/{dataset_id}.csv"

    headers = {}
    if cookie_string:
        headers["Cookie"] = cookie_string

    try:
        print(f"  Downloading {dataset_id}...", end=" ", flush=True)

        response = requests.get(url, headers=headers, stream=True, timeout=120)
        response.raise_for_status()

        with open(output_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)

        file_size = os.path.getsize(output_path)
        print(f"✓ ({file_size:,} bytes)")
        return True

    except requests.HTTPError as e:
        print(f"✗ HTTP {e.response.status_code}")
        return False
    except Exception as e:
        print(f"✗ {e}")
        return False


def main():
    print(f"Dataset Exporter for {DOMAIN}")
    print("=" * 70)
    print()

    # Get browser cookies for authentication
    print("Getting authentication from browser...")
    auth = SocrataAuth(DOMAIN, verbose=True)
    cookie_string = auth.get_cookies()

    if not cookie_string:
        print("  ⚠️  No cookies found - trying without authentication")
    print()

    # Create export directory
    date_str = datetime.now().strftime("%Y-%m-%d")
    export_dir = f"{DOMAIN}_{date_str}"

    os.makedirs(export_dir, exist_ok=True)
    print(f"Export directory: {export_dir}/")
    print()

    try:
        # Fetch dataset list
        print(f"Fetching datasets from {DOMAIN}...")
        datasets = fetch_datasets(DOMAIN, cookie_string)
        print(f"Found {len(datasets)} datasets")
        print()

        # Limit to MAX_DATASETS for testing
        datasets_to_export = datasets[:MAX_DATASETS]
        print(f"Exporting {len(datasets_to_export)} datasets:")
        print()

        # Export each dataset
        success_count = 0
        fail_count = 0

        for i, dataset in enumerate(datasets_to_export, 1):
            resource = dataset.get("resource", {})
            dataset_id = resource.get("id", "N/A")
            name = resource.get("name", "Untitled Dataset")

            print(f"{i}. {name}")
            print(f"   ID: {dataset_id}")

            if dataset_id == "N/A":
                print(f"   ✗ No dataset ID found")
                fail_count += 1
                print()
                continue

            output_path = os.path.join(export_dir, f"{dataset_id}.csv")

            if export_dataset(DOMAIN, dataset_id, output_path, cookie_string):
                success_count += 1
            else:
                fail_count += 1

            print()

        # Summary
        print("=" * 70)
        print(f"Export complete!")
        print(f"  Successful: {success_count}")
        print(f"  Failed: {fail_count}")
        print(f"  Total: {success_count + fail_count}")
        print()
        print(f"Files saved to: {export_dir}/")

    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        print(f"\nError: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
