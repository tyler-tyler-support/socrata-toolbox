#!/usr/bin/env python3
"""
Dataset Lister - HTTP Basic Auth Version

Fetches all datasets from a Socrata domain using the Discovery API.
Uses HTTP Basic Auth with API key and secret.
"""

import sys
from typing import Any, Dict, List

import requests


# Configuration
DOMAIN = "data.cityofchicago.org"  # Change to your target domain
CATALOG_ENDPOINT = f"https://{DOMAIN}/api/catalog/v1"

# Authentication (hardcoded - replace with your credentials)
API_KEY = "your_api_key_here"
API_SECRET = "your_api_secret_here"


def fetch_datasets(domain: str, limit: int = 10000) -> List[Dict[str, Any]]:
    """
    Fetch all datasets from a Socrata domain using the Discovery API.

    Args:
        domain: The domain to query (e.g., 'data.seattle.gov')
        limit: Maximum number of datasets to return (default: 10000)

    Returns:
        List of dataset metadata dictionaries
    """
    headers = {
        "Accept": "application/json",
    }

    params = {
        "domains": domain,
        "limit": limit,
        "only": "datasets"
    }

    auth = (API_KEY, API_SECRET)

    try:
        response = requests.get(
            CATALOG_ENDPOINT,
            params=params,
            headers=headers,
            auth=auth,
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

    try:
        datasets = fetch_datasets(DOMAIN)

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
