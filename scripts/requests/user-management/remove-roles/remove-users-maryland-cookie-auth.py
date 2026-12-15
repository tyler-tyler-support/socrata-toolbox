#!/usr/bin/env python3

"""
Remove Users from Roles - Maryland Domain (Cookie Authentication)

Reads from users-with-roles.json and removes users from their roles
on opendata.maryland.gov using cookie-based authentication.

IMPORTANT:
- You must be logged in to opendata.maryland.gov in your browser
- This script will read your browser cookies for authentication
- Always run with --dry-run first!
"""

import requests
import json
import argparse
import sys
import browser_cookie3
from typing import List, Dict, Tuple, Optional

# Configuration
DOMAIN = "opendata.maryland.gov"
USERS_FILE = "users/users-with-roles.json"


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


def load_users(filepath: str, limit: int = None, start_index: int = 0) -> List[Dict]:
    """
    Load users from JSON file.

    Args:
        filepath: Path to users-with-roles.json
        limit: Maximum number of users to load (None = all users)
        start_index: Index to start from (0-based)

    Returns:
        List of user dicts
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        users = json.load(f)

    # Apply start index
    if start_index > 0:
        users = users[start_index:]

    # Apply limit
    if limit:
        users = users[:limit]

    return users


def remove_user_from_role(
    domain: str,
    role_id: int,
    user_id: str,
    cookies: str,
    csrf_token: Optional[str],
    dry_run: bool = True
) -> Tuple[bool, str]:
    """
    Remove a user from a role using cookie authentication.

    Args:
        domain: The Socrata domain
        role_id: The role ID
        user_id: The user ID
        cookies: Cookie string
        csrf_token: CSRF token for the request
        dry_run: If True, don't actually make the DELETE request

    Returns:
        Tuple of (success: bool, message: str)
    """
    url = f"https://{domain}/api/roles/{role_id}/users/{user_id}"

    if dry_run:
        return (True, f"DRY RUN: Would DELETE {url}")

    try:
        headers = {
            'Cookie': cookies,
            'Accept': 'application/json'
        }

        if csrf_token:
            headers['X-CSRF-Token'] = csrf_token

        response = requests.delete(
            url,
            headers=headers,
            timeout=30
        )

        if response.status_code in [200, 204]:
            return (True, f"Successfully removed user from role")
        else:
            error_text = response.text[:300] if response.text else "(no response body)"
            return (False, f"Failed with status {response.status_code}: {error_text}")

    except requests.exceptions.RequestException as e:
        return (False, f"Request error: {str(e)}")


def confirm_action(user_count: int, domain: str) -> bool:
    """
    Ask user to confirm the destructive action.

    Args:
        user_count: Number of users to be removed
        domain: The target domain

    Returns:
        True if user confirms, False otherwise
    """
    print("\n" + "=" * 70)
    print("⚠️  WARNING: DESTRUCTIVE ACTION")
    print("=" * 70)
    print(f"You are about to remove {user_count} user(s) from roles on {domain}")
    print("This action cannot be undone!")
    print("=" * 70)

    response = input("\nType 'CONFIRM' to proceed, or anything else to cancel: ")
    return response.strip() == "CONFIRM"


def main():
    parser = argparse.ArgumentParser(
        description='Remove users from roles on opendata.maryland.gov using browser cookies',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --dry-run --test-one       # Test with first user only (recommended)
  %(prog)s --dry-run                  # Test with all users (no changes)
  %(prog)s --execute --test-one       # Remove first user only
  %(prog)s --execute                  # Remove all users (requires confirmation)

IMPORTANT:
  1. Log in to opendata.maryland.gov in your browser first
  2. Always run with --dry-run first to verify what will happen!
  3. This script uses your browser's session cookies for authentication
        """
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        default=True,
        help='Simulate the removal without making actual changes (default)'
    )

    parser.add_argument(
        '--execute',
        action='store_true',
        help='Actually execute the removal (will prompt for confirmation)'
    )

    parser.add_argument(
        '--test-one',
        action='store_true',
        help='Only process one user (for testing)'
    )

    parser.add_argument(
        '--start-index',
        type=int,
        default=0,
        help='Index to start from (0-based, default: 0)'
    )

    parser.add_argument(
        '--no-confirm',
        action='store_true',
        help='Skip confirmation prompt (use with caution!)'
    )

    args = parser.parse_args()

    # Determine if this is a dry run
    dry_run = not args.execute

    print("=" * 70)
    print("REMOVE USERS FROM ROLES - MARYLAND (COOKIE AUTH)")
    print("=" * 70)
    print(f"Domain: {DOMAIN}")
    print(f"Input file: {USERS_FILE}")
    print(f"Mode: {'DRY RUN (no changes will be made)' if dry_run else 'EXECUTE (changes will be made)'}")
    if args.test_one:
        print(f"Test mode: Only processing FIRST USER")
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

    # Get CSRF token for non-GET requests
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

    # Load users
    print("Loading users from JSON file...")
    limit = 1 if args.test_one else None
    users = load_users(USERS_FILE, limit=limit, start_index=args.start_index)

    if not users:
        print("❌ No users found in file")
        sys.exit(1)

    print(f"Loaded {len(users)} user(s)")
    print()

    # Show users that will be processed
    print("Users to be removed:")
    for user in users:
        print(f"  - {user['email']} (UID: {user['uid']}, Role: {user['role']}, Role ID: {user['role_id']})")
    print()

    # Confirm if executing and confirmation not skipped
    if not dry_run and not args.no_confirm:
        if not confirm_action(len(users), DOMAIN):
            print("\n❌ Operation cancelled by user")
            sys.exit(0)
        print()

    # Process each user
    results = {
        'success': [],
        'failed': [],
        'skipped': []
    }

    for i, user in enumerate(users, 1):
        uid = user['uid']
        email = user['email']
        role_id = user['role_id']
        role_name = user['role']

        print(f"[{i}/{len(users)}] Processing: {email} ({uid})")
        print(f"  → Role: {role_name} (ID: {role_id})")

        # Skip if no role_id
        if role_id is None:
            print(f"  ⚠️  Skipping - no role ID available")
            results['skipped'].append({
                'uid': uid,
                'email': email,
                'reason': 'No role ID'
            })
            print()
            continue

        # Remove user from role
        print(f"  → Removing user from role...")
        success, message = remove_user_from_role(
            DOMAIN, role_id, uid, cookies, csrf_token, dry_run
        )

        if success:
            print(f"  ✅ {message}")
            results['success'].append({
                'uid': uid,
                'email': email,
                'role_id': role_id,
                'role': role_name
            })
        else:
            print(f"  ❌ {message}")
            results['failed'].append({
                'uid': uid,
                'email': email,
                'role_id': role_id,
                'error': message
            })

        print()

    # Print summary
    print("=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Total processed: {len(users)}")
    print(f"Successful: {len(results['success'])}")
    print(f"Failed: {len(results['failed'])}")
    print(f"Skipped: {len(results['skipped'])}")
    print()

    if results['failed']:
        print("Failed removals:")
        for item in results['failed']:
            print(f"  - {item['email']}: {item['error']}")
        print()

    if results['skipped']:
        print("Skipped users:")
        for item in results['skipped']:
            print(f"  - {item['email']}: {item['reason']}")
        print()

    if dry_run:
        print("⚠️  This was a DRY RUN - no actual changes were made")
        print("Run with --execute to actually remove users")
    else:
        print("✅ Operation completed")

    print("=" * 70)


if __name__ == "__main__":
    main()
