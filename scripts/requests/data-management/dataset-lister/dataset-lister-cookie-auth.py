#!/usr/bin/env python3
"""
Dataset Lister - Cookie Authentication Version

Fetches all datasets from a Socrata domain using the Discovery API.
Uses cookie-based authentication extracted from browser.
"""

import os
import sys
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
DOMAIN = "www.dati.lombardia.it"  # Change to your target domain
CATALOG_ENDPOINT = f"https://{DOMAIN}/api/catalog/v1"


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


def main():
    print(f"Fetching datasets from {DOMAIN}...")

    # Get browser cookies for authentication
    print("Getting authentication from browser...")
    auth = SocrataAuth(DOMAIN, verbose=True)
    cookie_string = auth.get_cookies()

    if not cookie_string:
        print("  ⚠️  No cookies found - trying without authentication")
    print()

    try:
        datasets = fetch_datasets(DOMAIN, cookie_string)

        print(f"\nFound {len(datasets)} datasets:\n")

        for i, dataset in enumerate(datasets, 1):
            resource = dataset.get("resource", {})

            dataset_id = resource.get("id", "N/A")
            name = resource.get("name", "Untitled Dataset")
            description = resource.get("description", "No description")
            updated_at = resource.get("updatedAt", "Unknown")
            permalink = dataset.get("permalink", f"https://{DOMAIN}/d/{dataset_id}")

            print(f"{i}. {name}")
            print(f"   ID: {dataset_id}")
            print(f"   Description: {description[:100]}...")
            print(f"   Updated: {updated_at}")
            print(f"   URL: {permalink}")
            print()

    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        print(f"\nError: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
