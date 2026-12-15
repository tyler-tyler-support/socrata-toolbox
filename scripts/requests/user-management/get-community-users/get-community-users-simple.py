#!/usr/bin/env python3
"""
Get Community Users - Simple Version

Fetches a list of community users from a Socrata domain using the Catalog API.
Uses cookie-based authentication extracted from browser.
This version tries without the 'only' parameter in case of permission issues.
"""

import os
import sys
from typing import Any, Dict, List

import requests
import importlib.util
import json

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
CATALOG_ENDPOINT = f"https://{DOMAIN}/api/catalog/v1/users"


def fetch_community_users(domain: str, cookie_string: str = None, use_only_param: bool = True) -> List[Dict[str, Any]]:
    """
    Fetch community users from a Socrata domain using the Catalog API.

    Args:
        domain: The domain to query (e.g., 'dati.lombardia.it')
        cookie_string: Cookie string for authentication (optional)
        use_only_param: Whether to include 'only=owners' parameter

    Returns:
        List of community user dictionaries
    """
    headers = {
        "Accept": "application/json",
    }

    if cookie_string:
        headers["Cookie"] = cookie_string

    params = {
        "domain": domain,
        "community_member": "true"
    }

    if use_only_param:
        params["only"] = "owners"

    try:
        print(f"Requesting: {CATALOG_ENDPOINT}?{dict(params)}")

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

        # If we got 401 with 'only' parameter, try without it
        if e.response.status_code == 401 and use_only_param:
            print("\nRetrying without 'only=owners' parameter...")
            return fetch_community_users(domain, cookie_string, use_only_param=False)

        raise
    except requests.RequestException as e:
        print(f"Request failed: {e}")
        raise


def main():
    print(f"Community Users Lookup for {DOMAIN}")
    print("=" * 70)
    print()

    # Get browser cookies for authentication
    print("Getting authentication from browser...")
    auth = SocrataAuth(DOMAIN, verbose=True)
    cookie_string = auth.get_cookies()

    if not cookie_string:
        print("  ⚠️  No cookies found - trying without authentication")
    print()

    try:
        # Fetch community users
        print(f"Fetching community users from {DOMAIN}...")
        users = fetch_community_users(DOMAIN, cookie_string)

        print(f"Found {len(users)} community users")
        print()

        if len(users) == 0:
            print("No community users found.")
            return

        # Display users
        print("Community Users:")
        print("-" * 70)

        for i, user in enumerate(users, 1):
            user_id = user.get("id", "N/A")
            screen_name = user.get("screen_name", "N/A")
            display_name = user.get("display_name", "Unknown")
            email = user.get("email", "N/A")
            role_name = user.get("role_name", "N/A")

            print(f"\n{i}. {display_name}")
            print(f"   Screen Name: {screen_name}")
            print(f"   User ID: {user_id}")
            print(f"   Email: {email}")
            print(f"   Role: {role_name}")

        print()
        print("=" * 70)
        print(f"Total community users: {len(users)}")

    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        print(f"\nError: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
