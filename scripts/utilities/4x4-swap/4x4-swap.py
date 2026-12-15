#!/usr/bin/env python3

"""
4x4 Swap Script

Promotes a view and retires another view using the Socrata API.
Uses cookie-based authentication from browser.
"""

import requests
import argparse
import sys
import json
import browser_cookie3
from typing import Optional, Tuple

# API Configuration
DOMAIN = "data.staff.sf.gov"

# View Configuration
PROMOTE_VIEW_ID = "4dep-43tf"  # View to promote
RETIRE_VIEW_ID = "iasb-4gyt"    # View to retire
UPDATE_DEPENDENT_PARENT = "false"


def get_browser_cookies(domain: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Get cookies from browser for the specified domain.

    Args:
        domain: The domain to get cookies for

    Returns:
        Tuple of (cookie_string, csrf_token_from_cookie) or (None, None)
    """
    csrf_token_from_cookie = None

    try:
        # Try Chrome first
        try:
            cj = browser_cookie3.chrome(domain_name=domain)
            cookies = list(cj)
            if cookies:
                cookie_str = '; '.join([f"{cookie.name}={cookie.value}" for cookie in cookies])

                # Check for CSRF token in cookies
                for cookie in cookies:
                    if cookie.name == 'socrata-csrf-token' or cookie.name == 'csrf-token':
                        csrf_token_from_cookie = cookie.value
                        print(f"  ✓ Found CSRF token in cookies: {csrf_token_from_cookie[:20]}...")

                print(f"  ✓ Found {len(cookies)} cookies from Chrome")
                return cookie_str, csrf_token_from_cookie
        except Exception:
            pass

        # Try Firefox
        try:
            cj = browser_cookie3.firefox(domain_name=domain)
            cookies = list(cj)
            if cookies:
                cookie_str = '; '.join([f"{cookie.name}={cookie.value}" for cookie in cookies])

                # Check for CSRF token in cookies
                for cookie in cookies:
                    if cookie.name == 'socrata-csrf-token' or cookie.name == 'csrf-token':
                        csrf_token_from_cookie = cookie.value
                        print(f"  ✓ Found CSRF token in cookies: {csrf_token_from_cookie[:20]}...")

                print(f"  ✓ Found {len(cookies)} cookies from Firefox")
                return cookie_str, csrf_token_from_cookie
        except Exception:
            pass

        # Try Safari
        try:
            cj = browser_cookie3.safari(domain_name=domain)
            cookies = list(cj)
            if cookies:
                cookie_str = '; '.join([f"{cookie.name}={cookie.value}" for cookie in cookies])

                # Check for CSRF token in cookies
                for cookie in cookies:
                    if cookie.name == 'socrata-csrf-token' or cookie.name == 'csrf-token':
                        csrf_token_from_cookie = cookie.value
                        print(f"  ✓ Found CSRF token in cookies: {csrf_token_from_cookie[:20]}...")

                print(f"  ✓ Found {len(cookies)} cookies from Safari")
                return cookie_str, csrf_token_from_cookie
        except Exception:
            pass

        print("  ❌ No cookies found in any browser")
        return None, None

    except Exception as e:
        print(f"  ❌ Error reading browser cookies: {e}")
        return None, None


def get_csrf_token(domain: str, cookies: str) -> Optional[str]:
    """
    Get CSRF token from the API.

    Args:
        domain: The Socrata domain
        cookies: Cookie string

    Returns:
        CSRF token or None
    """
    url = f"https://{domain}/api/users/current"

    try:
        response = requests.get(
            url,
            headers={'Cookie': cookies},
            timeout=30
        )

        csrf_token = response.headers.get('X-CSRF-Token') or response.headers.get('x-csrf-token')
        return csrf_token

    except Exception as e:
        print(f"  ❌ Error fetching CSRF token: {e}")
        return None


def swap_views(domain, promote_view, retire_view, update_parent, cookies, csrf_token, dry_run=True):
    """
    Promote a view and retire another view.

    Args:
        domain: The Socrata domain
        promote_view: The view ID to promote
        retire_view: The view ID to retire
        update_parent: Whether to update dependent view parent
        cookies: Cookie string for authentication
        csrf_token: CSRF token for the request
        dry_run: If True, don't actually make the POST request

    Returns:
        Tuple of (success: bool, message: str)
    """
    url = f"https://{domain}/api/views/{promote_view}"
    params = {
        "method": "promote",
        "retireUid": retire_view,
        "updateDependentViewParent": update_parent
    }

    full_url = f"{url}?method={params['method']}&retireUid={params['retireUid']}&updateDependentViewParent={params['updateDependentViewParent']}"

    print(f"Target URL: {full_url}")
    print(f"Authentication: Cookie-based (from browser)")
    print(f"Method: POST")
    print()
    print(f"Parameters:")
    print(f"  - Promote View: {promote_view}")
    print(f"  - Retire View: {retire_view}")
    print(f"  - Update Dependent Parent: {update_parent}")
    print()

    if dry_run:
        print(f"✅ DRY RUN: Would POST to {full_url}")
        return (True, "Dry run completed")

    try:
        print(f"→ Sending POST request...")

        headers = {
            'Cookie': cookies,
            'Accept': 'application/json'
        }

        if csrf_token:
            headers['X-CSRF-Token'] = csrf_token

        response = requests.post(
            url,
            params=params,
            headers=headers,
            timeout=60
        )

        print(f"→ Response status: {response.status_code}")

        if response.status_code in [200, 201, 202]:
            try:
                response_data = response.json()
                print(f"→ Response data:")
                print(json.dumps(response_data, indent=2))
            except json.JSONDecodeError:
                print(f"→ Response: {response.text[:500]}")

            return (True, f"✅ Successfully swapped views: promoted {promote_view}, retired {retire_view}")
        else:
            error_text = response.text[:500] if response.text else "(no response body)"
            return (False, f"❌ Failed with status {response.status_code}: {error_text}")

    except requests.exceptions.RequestException as e:
        return (False, f"❌ Request error: {str(e)}")


def main():
    parser = argparse.ArgumentParser(
        description='Swap views by promoting one and retiring another',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --dry-run              # Test run (recommended first step)
  %(prog)s --execute              # Actually execute the swap

Configuration:
  Domain: """ + DOMAIN + """
  Promote View: """ + PROMOTE_VIEW_ID + """
  Retire View: """ + RETIRE_VIEW_ID + """
  Update Dependent Parent: """ + UPDATE_DEPENDENT_PARENT + """

  Edit the script to change these values.

IMPORTANT:
  1. Log in to """ + DOMAIN + """ in your browser first
  2. Always run with --dry-run first to verify what will happen!
  3. This script uses your browser's session cookies for authentication
        """
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        default=True,
        help='Simulate the swap without making actual changes (default)'
    )

    parser.add_argument(
        '--execute',
        action='store_true',
        help='Actually execute the swap'
    )

    args = parser.parse_args()

    # Determine if this is a dry run
    dry_run = not args.execute

    print("=" * 70)
    print("4X4 VIEW SWAP (COOKIE AUTH)")
    print("=" * 70)
    print(f"Domain: {DOMAIN}")
    print(f"Promote View ID: {PROMOTE_VIEW_ID}")
    print(f"Retire View ID: {RETIRE_VIEW_ID}")
    print(f"Update Dependent Parent: {UPDATE_DEPENDENT_PARENT}")
    print(f"Mode: {'DRY RUN (no changes will be made)' if dry_run else 'EXECUTE (changes will be made)'}")
    print("=" * 70)
    print()

    # Get browser cookies
    print("Getting authentication from browser...")
    cookies, csrf_token_from_cookie = get_browser_cookies(DOMAIN)

    if not cookies:
        print("\n❌ ERROR: Could not get browser cookies")
        print("\nPlease:")
        print("  1. Open your browser")
        print(f"  2. Log in to https://{DOMAIN}")
        print("  3. Run this script again")
        print()
        print("If you continue to have issues:")
        print("  • Make sure you're logged in as an admin")
        print("  • Try closing and reopening your browser")
        print("  • You may need to install browser_cookie3: pip3 install browser_cookie3")
        sys.exit(1)

    # Get CSRF token for POST requests
    csrf_token = csrf_token_from_cookie  # Start with token from cookie
    if not dry_run and not csrf_token:
        print("Getting CSRF token from API...")
        csrf_token = get_csrf_token(DOMAIN, cookies)
        if csrf_token:
            print(f"  ✓ Got CSRF token from API")
        else:
            print("  ⚠️  No CSRF token - request may fail")
    elif csrf_token:
        print(f"  ✓ Using CSRF token from cookie")

    print()

    if not dry_run:
        print("⚠️  WARNING: This will promote and retire views!")
        print("⚠️  This action may affect dependent views!")
        print()

    # Execute the swap
    success, message = swap_views(
        DOMAIN, PROMOTE_VIEW_ID, RETIRE_VIEW_ID,
        UPDATE_DEPENDENT_PARENT, cookies, csrf_token, dry_run
    )

    print()
    print(message)
    print()
    print("=" * 70)

    if not success:
        sys.exit(1)


if __name__ == "__main__":
    main()
