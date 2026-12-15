#!/usr/bin/env python3

"""
Verify Users Were Removed

Checks the catalog API to verify that users have been removed from the domain.
Uses the endpoint: https://opendata.socrata.com/api/catalog/v1/users?ids={uid1,uid2,...}
"""

import requests
import json
import browser_cookie3
from typing import List, Dict, Optional, Tuple

# Configuration
CATALOG_DOMAIN = "opendata.maryland.gov"  # Changed to maryland.gov where removals occurred
USERS_FILE = "users/users-with-roles.json"


def get_browser_cookies(domain: str) -> Optional[str]:
    """
    Get cookies from browser for the specified domain.

    Args:
        domain: The domain to get cookies for

    Returns:
        Cookie string in format "name=value; name=value" or None
    """
    try:
        # Try Chrome first
        try:
            cj = browser_cookie3.chrome(domain_name=domain)
            cookies = list(cj)
            if cookies:
                cookie_str = '; '.join([f"{cookie.name}={cookie.value}" for cookie in cookies])
                print(f"  ✓ Found {len(cookies)} cookies from Chrome")
                return cookie_str
        except Exception:
            pass

        # Try Firefox
        try:
            cj = browser_cookie3.firefox(domain_name=domain)
            cookies = list(cj)
            if cookies:
                cookie_str = '; '.join([f"{cookie.name}={cookie.value}" for cookie in cookies])
                print(f"  ✓ Found {len(cookies)} cookies from Firefox")
                return cookie_str
        except Exception:
            pass

        # Try Safari
        try:
            cj = browser_cookie3.safari(domain_name=domain)
            cookies = list(cj)
            if cookies:
                cookie_str = '; '.join([f"{cookie.name}={cookie.value}" for cookie in cookies])
                print(f"  ✓ Found {len(cookies)} cookies from Safari")
                return cookie_str
        except Exception:
            pass

        return None

    except Exception as e:
        print(f"  ❌ Error reading browser cookies: {e}")
        return None


def load_user_uids(filepath: str) -> List[str]:
    """
    Load user UIDs from JSON file.

    Args:
        filepath: Path to users-with-roles.json

    Returns:
        List of user UIDs
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        users = json.load(f)

    uids = [user['uid'] for user in users]
    return uids


def check_users_in_catalog(uids: List[str], cookies: Optional[str] = None) -> Dict:
    """
    Check if users exist in the catalog API.

    Args:
        uids: List of user UIDs to check
        cookies: Optional cookie string for authentication

    Returns:
        Dict with results
    """
    # Join UIDs with commas
    uid_string = ','.join(uids)
    url = f"https://{CATALOG_DOMAIN}/api/catalog/v1/users?ids={uid_string}"

    print(f"Checking {len(uids)} users in catalog API...")
    print(f"URL: {url}")
    print()

    headers = {}
    if cookies:
        headers['Cookie'] = cookies

    try:
        response = requests.get(url, headers=headers, timeout=30)

        print(f"Response status: {response.status_code}")
        print()

        if response.status_code == 200:
            data = response.json()

            # The response should have a 'results' key with user data
            results = data.get('results', [])

            return {
                'success': True,
                'total_checked': len(uids),
                'found_users': len(results),
                'users': results,
                'response': data
            }
        else:
            return {
                'success': False,
                'error': f"Status {response.status_code}: {response.text[:500]}"
            }

    except requests.exceptions.RequestException as e:
        return {
            'success': False,
            'error': f"Request error: {str(e)}"
        }


def main():
    print("=" * 70)
    print("VERIFY USERS REMOVED - CATALOG API CHECK")
    print("=" * 70)
    print(f"Catalog domain: {CATALOG_DOMAIN}")
    print(f"Input file: {USERS_FILE}")
    print("=" * 70)
    print()

    # Get browser cookies for authentication
    print("Getting authentication from browser...")
    cookies = get_browser_cookies(CATALOG_DOMAIN)
    if not cookies:
        print("  ⚠️  No cookies found - trying without authentication")
    print()

    # Load user UIDs
    print("Loading user UIDs from JSON file...")
    uids = load_user_uids(USERS_FILE)
    print(f"Loaded {len(uids)} user UIDs")
    print()

    # Check users in catalog
    result = check_users_in_catalog(uids, cookies)

    if not result['success']:
        print(f"❌ Error checking catalog: {result['error']}")
        return

    # Analyze results
    print("=" * 70)
    print("RESULTS")
    print("=" * 70)
    print(f"Total users checked: {result['total_checked']}")
    print(f"Users found in catalog: {result['found_users']}")
    print()

    if result['found_users'] == 0:
        print("✅ SUCCESS: All users have been removed!")
        print("No users found in the catalog API.")
    else:
        print(f"⚠️  WARNING: {result['found_users']} users still found in catalog:")
        print()

        for user in result['users']:
            resource = user.get('resource', {})
            print(f"  - UID: {resource.get('id', 'N/A')}")
            print(f"    Name: {resource.get('name', 'N/A')}")
            print(f"    Email: {resource.get('email', 'N/A')}")
            print()

        print("Note: Users may still appear in the catalog even after role removal.")
        print("Role removal doesn't delete the user account, only their role assignment.")

    print("=" * 70)
    print()
    print("Full API Response:")
    print(json.dumps(result['response'], indent=2))
    print("=" * 70)


if __name__ == "__main__":
    main()
