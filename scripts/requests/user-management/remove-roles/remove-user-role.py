#!/usr/bin/env python3

"""
Remove User from Role - Simple Script

Makes a DELETE request to remove a specific user from a role.
Uses HTTP Basic Authentication with API credentials.
"""

import os
import requests
import argparse
import sys

# API Configuration
DOMAIN = "data.wa.gov"
API_KEY = os.environ.get("API_KEY", "")
API_SECRET = os.environ.get("API_SECRET", "")

# Target user and role
ROLE_ID = "5"
USER_ID = "wg3t-i5ne"


def remove_user_from_role(domain, role_id, user_id, api_key, api_secret, dry_run=True):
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

    print(f"Target URL: {url}")
    print(f"Authentication: HTTP Basic Auth")
    print(f"Method: DELETE")
    print()

    if dry_run:
        print(f"✅ DRY RUN: Would DELETE {url}")
        return (True, "Dry run completed")

    try:
        print(f"→ Sending DELETE request...")
        response = requests.delete(
            url,
            auth=(api_key, api_secret),
            timeout=30
        )

        print(f"→ Response status: {response.status_code}")

        if response.status_code in [200, 204]:
            return (True, f"✅ Successfully removed user {user_id} from role {role_id}")
        else:
            error_text = response.text[:500] if response.text else "(no response body)"
            return (False, f"❌ Failed with status {response.status_code}: {error_text}")

    except requests.exceptions.RequestException as e:
        return (False, f"❌ Request error: {str(e)}")


def main():
    parser = argparse.ArgumentParser(
        description='Remove a user from a role on a Socrata domain',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --dry-run              # Test run (recommended first step)
  %(prog)s --execute              # Actually remove the user

Configuration:
  Domain: """ + DOMAIN + """
  Role ID: """ + ROLE_ID + """
  User ID: """ + USER_ID + """

  Edit the script to change these values.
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
        help='Actually execute the removal'
    )

    args = parser.parse_args()

    # Determine if this is a dry run
    dry_run = not args.execute

    print("=" * 70)
    print("REMOVE USER FROM ROLE")
    print("=" * 70)
    print(f"Domain: {DOMAIN}")
    print(f"Role ID: {ROLE_ID}")
    print(f"User ID: {USER_ID}")
    print(f"Mode: {'DRY RUN (no changes will be made)' if dry_run else 'EXECUTE (changes will be made)'}")
    print("=" * 70)
    print()

    if not dry_run:
        print("⚠️  WARNING: This will remove the user from the role!")
        print("⚠️  This action cannot be undone!")
        print()

    # Execute the removal
    success, message = remove_user_from_role(
        DOMAIN, ROLE_ID, USER_ID, API_KEY, API_SECRET, dry_run
    )

    print()
    print(message)
    print()
    print("=" * 70)

    if not success:
        sys.exit(1)


if __name__ == "__main__":
    main()
