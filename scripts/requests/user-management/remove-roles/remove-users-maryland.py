#!/usr/bin/env python3

"""
Remove Users from Roles - Maryland Domain

Reads from users-with-roles.json and removes users from their roles
on opendata.maryland.gov using the DELETE /api/roles/{role_id}/users/{uid} endpoint.

IMPORTANT: This script makes destructive changes. Always run with --dry-run first!
"""

import os
import requests
import json
import argparse
import sys
from typing import List, Dict, Tuple

# API Configuration
DOMAIN = "opendata.maryland.gov"
API_KEY = os.environ.get("API_KEY", "")
API_SECRET = os.environ.get("API_SECRET", "")

# Input file
USERS_FILE = "users/users-with-roles.json"


def load_users(filepath: str, limit: int = None) -> List[Dict]:
    """
    Load users from JSON file.

    Args:
        filepath: Path to users-with-roles.json
        limit: Maximum number of users to load (None = all users)

    Returns:
        List of user dicts
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        users = json.load(f)

    if limit:
        users = users[:limit]

    return users


def remove_user_from_role(
    domain: str,
    role_id: int,
    user_id: str,
    api_key: str,
    api_secret: str,
    dry_run: bool = True
) -> Tuple[bool, str]:
    """
    Remove a user from a role.

    Args:
        domain: The Socrata domain
        role_id: The role ID
        user_id: The user ID
        api_key: API key for authentication
        api_secret: API secret for authentication
        dry_run: If True, don't actually make the DELETE request

    Returns:
        Tuple of (success: bool, message: str)
    """
    url = f"https://{domain}/api/roles/{role_id}/users/{user_id}"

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
            error_text = response.text[:200] if response.text else "(no response body)"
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
        description='Remove users from roles on opendata.maryland.gov',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --dry-run --test-one       # Test with first user only (recommended)
  %(prog)s --dry-run                  # Test with all users (no changes)
  %(prog)s --execute --test-one       # Remove first user only
  %(prog)s --execute                  # Remove all users (requires confirmation)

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
        '--test-one',
        action='store_true',
        help='Only process the first user (for testing)'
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
    print("REMOVE USERS FROM ROLES - MARYLAND")
    print("=" * 70)
    print(f"Domain: {DOMAIN}")
    print(f"Input file: {USERS_FILE}")
    print(f"Mode: {'DRY RUN (no changes will be made)' if dry_run else 'EXECUTE (changes will be made)'}")
    if args.test_one:
        print(f"Test mode: Only processing FIRST USER")
    print("=" * 70)
    print()

    # Load users
    print("Loading users from JSON file...")
    limit = 1 if args.test_one else None
    users = load_users(USERS_FILE, limit=limit)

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
            DOMAIN, role_id, uid, API_KEY, API_SECRET, dry_run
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
