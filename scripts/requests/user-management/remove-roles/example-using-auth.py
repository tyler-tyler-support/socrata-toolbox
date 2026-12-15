#!/usr/bin/env python3

"""
Example: Using the Modular Authentication Script

This demonstrates how to use auth-script.py in your own scripts
for making authenticated requests to Socrata APIs.
"""

import sys
import requests
from pathlib import Path

# Import the authentication module
# Note: Rename auth-script.py to auth_script.py for proper Python importing
# Or use this workaround:
import importlib.util
spec = importlib.util.spec_from_file_location("auth_script", "auth-script.py")
auth_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(auth_module)
SocrataAuth = auth_module.SocrataAuth


def example_get_request(domain: str):
    """
    Example: Making a GET request (read-only operation).

    GET requests typically only need cookies, not CSRF tokens.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 1: GET Request (Read-Only)")
    print("=" * 70)

    # Initialize authentication
    auth = SocrataAuth(domain, verbose=True)

    # Build headers without CSRF token (not needed for GET)
    headers = auth.build_headers(include_csrf=False)

    # Make the request
    url = f"https://{domain}/api/roles"
    print(f"\nFetching: {url}")

    try:
        response = requests.get(url, headers=headers, timeout=30)
        print(f"Status: {response.status_code}")

        if response.status_code == 200:
            roles = response.json()
            print(f"✓ Found {len(roles)} roles")
            for role in roles[:3]:  # Show first 3
                print(f"  • {role.get('name')} (ID: {role.get('id')})")
        else:
            print(f"✗ Error: {response.text[:200]}")

    except requests.exceptions.RequestException as e:
        print(f"✗ Request failed: {e}")


def example_delete_request(domain: str, role_id: int, user_id: str, dry_run: bool = True):
    """
    Example: Making a DELETE request (state-changing operation).

    DELETE/POST/PUT/PATCH requests require both cookies AND CSRF token.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 2: DELETE Request (State-Changing)")
    print("=" * 70)

    # Initialize authentication
    auth = SocrataAuth(domain, verbose=True)

    # Build headers WITH CSRF token (required for state-changing operations)
    headers = auth.build_headers(include_csrf=True)

    # Make the request
    url = f"https://{domain}/api/roles/{role_id}/users/{user_id}"
    print(f"\n{'[DRY RUN] ' if dry_run else ''}Deleting: {url}")

    if dry_run:
        print("✓ DRY RUN: Would send DELETE request with headers:")
        for key, value in headers.items():
            if key == 'Cookie':
                print(f"  • {key}: {value[:50]}... (truncated)")
            elif key == 'X-CSRF-Token':
                print(f"  • {key}: {value[:30]}... (truncated)")
            else:
                print(f"  • {key}: {value}")
        return

    try:
        response = requests.delete(url, headers=headers, timeout=30)
        print(f"Status: {response.status_code}")

        if response.status_code in [200, 204]:
            print("✓ User successfully removed from role")
        else:
            print(f"✗ Error: {response.text[:200]}")

    except requests.exceptions.RequestException as e:
        print(f"✗ Request failed: {e}")


def example_batch_operations(domain: str, user_list: list):
    """
    Example: Reusing authentication for multiple requests.

    The SocrataAuth object caches cookies and CSRF tokens,
    so you don't need to re-extract them for each request.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 3: Batch Operations (Cached Authentication)")
    print("=" * 70)

    # Initialize authentication ONCE
    auth = SocrataAuth(domain, verbose=True)

    # Get authentication data (cached for reuse)
    cookies, csrf_token = auth.get_full_auth()

    if not cookies:
        print("✗ Failed to get authentication")
        return

    print(f"\n✓ Authentication ready. Processing {len(user_list)} operations...")

    # Build headers once, reuse for all requests
    headers = auth.build_headers(include_csrf=True)

    # Make multiple requests using the same headers
    for i, user in enumerate(user_list, 1):
        role_id = user['role_id']
        user_id = user['uid']
        email = user['email']

        print(f"\n[{i}/{len(user_list)}] {email}")
        url = f"https://{domain}/api/roles/{role_id}/users/{user_id}"

        # In a real script, you would make the actual request here
        print(f"  → Would DELETE: {url}")
        print(f"  → Using cached authentication (no re-extraction needed)")


def example_error_handling(domain: str):
    """
    Example: Handling authentication errors gracefully.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 4: Error Handling")
    print("=" * 70)

    auth = SocrataAuth(domain, verbose=False)  # Disable verbose for cleaner output

    # Check if cookies are available
    cookies = auth.get_cookies()
    if not cookies:
        print("✗ ERROR: No cookies found")
        print("\nTroubleshooting:")
        print("  1. Make sure you're logged into the domain in your browser")
        print("  2. Try closing and reopening your browser")
        print("  3. Verify the domain is correct")
        print("  4. Install browser_cookie3: pip install browser_cookie3")
        return

    print(f"✓ Cookies found: {len(cookies)} characters")

    # Check if CSRF token is available
    csrf_token = auth.get_csrf_token()
    if not csrf_token:
        print("⚠️  WARNING: No CSRF token available")
        print("  → This is OK for GET requests")
        print("  → Required for POST/DELETE/PUT/PATCH")
        print("  → May indicate you're not properly authenticated")
    else:
        print(f"✓ CSRF token found: {csrf_token[:20]}...")

    # Verify headers are properly formatted
    headers = auth.build_headers(include_csrf=True)
    print(f"\n✓ Headers ready:")
    print(f"  → Cookie: {'✓ Present' if 'Cookie' in headers else '✗ Missing'}")
    print(f"  → X-CSRF-Token: {'✓ Present' if 'X-CSRF-Token' in headers else '✗ Missing'}")
    print(f"  → Accept: {headers.get('Accept', 'N/A')}")


def main():
    """
    Run all examples.
    """
    domain = "opendata.maryland.gov"

    print("=" * 70)
    print("MODULAR AUTHENTICATION - USAGE EXAMPLES")
    print("=" * 70)
    print(f"Domain: {domain}")
    print("=" * 70)

    # Example 1: Simple GET request
    example_get_request(domain)

    # Example 2: DELETE request (dry run)
    example_delete_request(
        domain=domain,
        role_id=7,
        user_id="a54j-dv4u",
        dry_run=True
    )

    # Example 3: Batch operations with cached auth
    example_batch_operations(
        domain=domain,
        user_list=[
            {"uid": "a54j-dv4u", "email": "aogaby5@gmail.com", "role_id": 7},
            {"uid": "3t4t-ke5g", "email": "awad71735@gmail.com", "role_id": 7},
        ]
    )

    # Example 4: Error handling
    example_error_handling(domain)

    print("\n" + "=" * 70)
    print("All examples completed!")
    print("=" * 70)


if __name__ == "__main__":
    main()
