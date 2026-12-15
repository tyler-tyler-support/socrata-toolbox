#!/usr/bin/env python3

"""
Remove Users from Roles - Using Modular Authentication

This is a refactored version of remove-users-maryland-cookie-auth.py
that uses the modular auth-script.py for cleaner, reusable code.

BEFORE (old approach):
- 100+ lines of cookie extraction code in every script
- Duplicated CSRF token logic
- Hard to maintain and debug

AFTER (modular approach):
- Import SocrataAuth class
- 3 lines to get authentication
- Cleaner, more maintainable code
"""

import requests
import json
import argparse
import sys
from typing import List, Dict, Tuple

# Import the modular authentication
import importlib.util
spec = importlib.util.spec_from_file_location("auth_script", "auth-script.py")
auth_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(auth_module)
SocrataAuth = auth_module.SocrataAuth

# Configuration
DOMAIN = "opendata.maryland.gov"
USERS_FILE = "users/users-with-roles.json"


def load_users(filepath: str, limit: int = None, start_index: int = 0) -> List[Dict]:
    """Load users from JSON file."""
    with open(filepath, 'r', encoding='utf-8') as f:
        users = json.load(f)

    if start_index > 0:
        users = users[start_index:]

    if limit:
        users = users[:limit]

    return users


def remove_user_from_role(
    domain: str,
    role_id: int,
    user_id: str,
    auth: SocrataAuth,
    dry_run: bool = True
) -> Tuple[bool, str]:
    """
    Remove a user from a role using modular authentication.

    BEFORE: Passed cookies and csrf_token as separate parameters
    AFTER: Pass SocrataAuth object that handles everything

    Args:
        domain: The Socrata domain
        role_id: The role ID
        user_id: The user ID
        auth: SocrataAuth instance (handles cookies + CSRF)
        dry_run: If True, don't actually make the DELETE request

    Returns:
        Tuple of (success: bool, message: str)
    """
    url = f"https://{domain}/api/roles/{role_id}/users/{user_id}"

    if dry_run:
        return (True, f"DRY RUN: Would DELETE {url}")

    # Use the modular auth to build headers
    # This is MUCH cleaner than manually formatting cookies!
    headers = auth.build_headers(include_csrf=True)

    try:
        response = requests.delete(url, headers=headers, timeout=30)

        if response.status_code in [200, 204]:
            return (True, "Successfully removed user from role")
        else:
            error_text = response.text[:300] if response.text else "(no response body)"
            return (False, f"Failed with status {response.status_code}: {error_text}")

    except requests.exceptions.RequestException as e:
        return (False, f"Request error: {str(e)}")


def confirm_action(user_count: int, domain: str) -> bool:
    """Ask user to confirm the destructive action."""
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
        description='Remove users from roles using modular authentication',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --dry-run --test-one       # Test with first user only
  %(prog)s --dry-run                  # Test with all users (no changes)
  %(prog)s --execute --test-one       # Remove first user only
  %(prog)s --execute                  # Remove all users (requires confirmation)

This version uses auth-script.py for cleaner, modular authentication.
        """
    )

    parser.add_argument('--dry-run', action='store_true', default=True,
                        help='Simulate the removal without making actual changes (default)')
    parser.add_argument('--execute', action='store_true',
                        help='Actually execute the removal (will prompt for confirmation)')
    parser.add_argument('--test-one', action='store_true',
                        help='Only process one user (for testing)')
    parser.add_argument('--start-index', type=int, default=0,
                        help='Index to start from (0-based, default: 0)')
    parser.add_argument('--no-confirm', action='store_true',
                        help='Skip confirmation prompt (use with caution!)')

    args = parser.parse_args()
    dry_run = not args.execute

    print("=" * 70)
    print("REMOVE USERS FROM ROLES - MODULAR AUTH VERSION")
    print("=" * 70)
    print(f"Domain: {DOMAIN}")
    print(f"Input file: {USERS_FILE}")
    print(f"Mode: {'DRY RUN (no changes)' if dry_run else 'EXECUTE (changes will be made)'}")
    if args.test_one:
        print("Test mode: Only processing FIRST USER")
    print("=" * 70)
    print()

    # ========================================================================
    # AUTHENTICATION - The modular way!
    # ========================================================================
    # BEFORE: 100+ lines of cookie extraction code
    # AFTER: 3 simple lines
    # ========================================================================

    print("Setting up authentication...")
    auth = SocrataAuth(DOMAIN, verbose=True)

    # Verify authentication is working
    cookies = auth.get_cookies()
    if not cookies:
        print("\n❌ ERROR: Could not get browser cookies")
        print("\nPlease:")
        print("  1. Open your browser")
        print(f"  2. Log in to https://{DOMAIN}")
        print("  3. Run this script again")
        sys.exit(1)

    # Get CSRF token for state-changing operations
    if not dry_run:
        csrf_token = auth.get_csrf_token()
        if not csrf_token:
            print("  ⚠️  No CSRF token - requests may fail")

    print()

    # ========================================================================
    # PROCESS USERS
    # ========================================================================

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

    # Confirm if executing
    if not dry_run and not args.no_confirm:
        if not confirm_action(len(users), DOMAIN):
            print("\n❌ Operation cancelled by user")
            sys.exit(0)
        print()

    # Process each user
    results = {'success': [], 'failed': [], 'skipped': []}

    for i, user in enumerate(users, 1):
        uid = user['uid']
        email = user['email']
        role_id = user['role_id']
        role_name = user['role']

        print(f"[{i}/{len(users)}] Processing: {email} ({uid})")
        print(f"  → Role: {role_name} (ID: {role_id})")

        if role_id is None:
            print("  ⚠️  Skipping - no role ID available")
            results['skipped'].append({'uid': uid, 'email': email, 'reason': 'No role ID'})
            print()
            continue

        # Remove user from role
        # Notice how clean this is - just pass the auth object!
        print("  → Removing user from role...")
        success, message = remove_user_from_role(DOMAIN, role_id, uid, auth, dry_run)

        if success:
            print(f"  ✅ {message}")
            results['success'].append({'uid': uid, 'email': email, 'role_id': role_id, 'role': role_name})
        else:
            print(f"  ❌ {message}")
            results['failed'].append({'uid': uid, 'email': email, 'role_id': role_id, 'error': message})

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
    print()
    print("📝 NOTE: This version uses modular authentication from auth-script.py")
    print("   Much cleaner and easier to maintain than duplicating auth code!")
    print("=" * 70)


if __name__ == "__main__":
    main()
