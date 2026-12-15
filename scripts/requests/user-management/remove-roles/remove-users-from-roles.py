#!/usr/bin/env python3

"""
Remove Users from Roles Script

This script removes specified users from their roles on a Socrata domain.
It uses the Socrata API to:
1. Look up each user's role ID via the catalog API
2. Remove the user from that role via the roles API

IMPORTANT: This script makes destructive changes. Always run with --dry-run first!
"""

import os
import requests
import json
import argparse
import sys
from typing import List, Dict, Optional, Tuple

# API Configuration
DOMAIN = "tyler-edp.demo.socrata.com"
API_KEY = os.environ.get("API_KEY", "")
API_SECRET = os.environ.get("API_SECRET", "")

# Users to remove (edit this list as needed)
#
# HOW TO FIND ROLE IDs:
# 1. Log into your Socrata domain as admin
# 2. Open browser dev tools (F12) and go to Network tab
# 3. Go to Settings → Users and view a user
# 4. Look for API calls to /api/roles or check the page source
# 5. Role IDs typically look like: "role-pub", "role-viewer", etc.
#
# If you know the role ID, provide it directly with "roleid"
# Otherwise, leave "roleid" blank and the script will try to fetch it from API
USERS_TO_REMOVE = [
    {
        "userid": "49tx-4z4g",
        "roleid": "",  # Optional: provide role ID if known (e.g. "role-pub")
        "email": "tyler.cooper@example.com",
        "note": "Test user for tyler-edp demo domain"
    },
    {
        "userid": "cgtm-gfmz",
        "roleid": "1",  # Role ID for test user
        "email": "tyler.test@example.com",
        "note": "Another test user"
    }
    # Add more users here
]


def get_user_role_id(domain: str, userid: str, api_key: str, api_secret: str) -> Optional[str]:
    """
    Get the role ID for a user from the users API.

    Args:
        domain: The Socrata domain
        userid: The user ID
        api_key: API key for authentication
        api_secret: API secret for authentication

    Returns:
        The role ID if found, None otherwise
    """
    url = f"https://{domain}/api/users/{userid}/role"

    try:
        response = requests.get(
            url,
            auth=(api_key, api_secret),
            timeout=30
        )

        if response.status_code == 200:
            data = response.json()
            # Role ID is in the 'id' field
            return data.get('id')

        return None

    except requests.exceptions.RequestException as e:
        print(f"  ❌ Error fetching user role: {str(e)}")
        return None


def remove_user_from_role(
    domain: str,
    roleid: str,
    userid: str,
    api_key: str,
    api_secret: str,
    dry_run: bool = True
) -> Tuple[bool, str]:
    """
    Remove a user from a role.

    Args:
        domain: The Socrata domain
        roleid: The role ID
        userid: The user ID
        api_key: API key for authentication
        api_secret: API secret for authentication
        dry_run: If True, don't actually make the DELETE request

    Returns:
        Tuple of (success: bool, message: str)
    """
    url = f"https://{domain}/api/roles/{roleid}/users/{userid}"

    if dry_run:
        return (True, f"DRY RUN: Would DELETE {url}")

    try:
        response = requests.delete(
            url,
            auth=(api_key, api_secret),
            timeout=30
        )

        if response.status_code in [200, 204]:
            return (True, f"Successfully removed user from role")
        else:
            return (False, f"Failed with status {response.status_code}: {response.text[:200]}")

    except requests.exceptions.RequestException as e:
        return (False, f"Request error: {str(e)}")


def confirm_action(user_count: int) -> bool:
    """
    Ask user to confirm the destructive action.

    Args:
        user_count: Number of users to be removed

    Returns:
        True if user confirms, False otherwise
    """
    print("\n" + "=" * 70)
    print("⚠️  WARNING: DESTRUCTIVE ACTION")
    print("=" * 70)
    print(f"You are about to remove {user_count} user(s) from roles on {DOMAIN}")
    print("This action cannot be undone!")
    print("=" * 70)

    response = input("\nType 'CONFIRM' to proceed, or anything else to cancel: ")
    return response.strip() == "CONFIRM"


def main():
    parser = argparse.ArgumentParser(
        description='Remove users from roles on a Socrata domain',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --dry-run              # Test run (recommended first step)
  %(prog)s --execute              # Actually remove users (requires confirmation)
  %(prog)s --execute --no-confirm # Remove without confirmation (dangerous!)

IMPORTANT: Always run with --dry-run first to verify what will happen!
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
        '--no-confirm',
        action='store_true',
        help='Skip confirmation prompt (use with caution!)'
    )

    parser.add_argument(
        '--domain',
        default=DOMAIN,
        help=f'Socrata domain (default: {DOMAIN})'
    )

    args = parser.parse_args()

    # Determine if this is a dry run
    dry_run = not args.execute

    print("=" * 70)
    print("REMOVE USERS FROM ROLES")
    print("=" * 70)
    print(f"Domain: {args.domain}")
    print(f"Users to process: {len(USERS_TO_REMOVE)}")
    print(f"Mode: {'DRY RUN (no changes will be made)' if dry_run else 'EXECUTE (changes will be made)'}")
    print("=" * 70)
    print()

    # Show users that will be processed
    print("Users to be removed:")
    for user in USERS_TO_REMOVE:
        print(f"  - {user.get('email', 'N/A')} (ID: {user['userid']})")
        if user.get('note'):
            print(f"    Note: {user['note']}")
    print()

    # Confirm if executing and confirmation not skipped
    if not dry_run and not args.no_confirm:
        if not confirm_action(len(USERS_TO_REMOVE)):
            print("\n❌ Operation cancelled by user")
            sys.exit(0)
        print()

    # Process each user
    results = {
        'success': [],
        'failed': [],
        'not_found': []
    }

    for i, user in enumerate(USERS_TO_REMOVE, 1):
        userid = user['userid']
        email = user.get('email', 'N/A')
        roleid = user.get('roleid', '').strip()

        print(f"[{i}/{len(USERS_TO_REMOVE)}] Processing user: {email} ({userid})")

        # Step 1: Get role ID (use provided roleid or fetch from API)
        if roleid:
            print(f"  → Using provided role ID: {roleid}")
        else:
            print(f"  → Fetching role ID from API...")
            roleid = get_user_role_id(args.domain, userid, API_KEY, API_SECRET)

            if not roleid:
                print(f"  ⚠️  Could not find role ID for user")
                print(f"  💡 TIP: You can provide the role ID directly in USERS_TO_REMOVE")
                results['not_found'].append({
                    'userid': userid,
                    'email': email,
                    'reason': 'Role ID not found in API'
                })
                print()
                continue

            print(f"  → Found role ID: {roleid}")

        # Step 2: Remove user from role
        print(f"  → Removing user from role...")
        success, message = remove_user_from_role(
            args.domain, roleid, userid, API_KEY, API_SECRET, dry_run
        )

        if success:
            print(f"  ✅ {message}")
            results['success'].append({
                'userid': userid,
                'email': email,
                'roleid': roleid
            })
        else:
            print(f"  ❌ {message}")
            results['failed'].append({
                'userid': userid,
                'email': email,
                'roleid': roleid,
                'error': message
            })

        print()

    # Print summary
    print("=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Total processed: {len(USERS_TO_REMOVE)}")
    print(f"Successful: {len(results['success'])}")
    print(f"Failed: {len(results['failed'])}")
    print(f"Not found: {len(results['not_found'])}")
    print()

    if results['failed']:
        print("Failed removals:")
        for item in results['failed']:
            print(f"  - {item['email']}: {item['error']}")
        print()

    if results['not_found']:
        print("Users not found:")
        for item in results['not_found']:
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
