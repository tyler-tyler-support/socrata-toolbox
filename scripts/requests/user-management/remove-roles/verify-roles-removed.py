#!/usr/bin/env python3

"""
Verify Users Were Removed from Roles

Checks each role to verify that users are no longer assigned to it.
Uses the endpoint: https://opendata.maryland.gov/api/roles/{role_id}/users
"""

import requests
import json
import browser_cookie3
from typing import List, Dict, Optional, Set

# Configuration
DOMAIN = "opendata.maryland.gov"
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


def load_users(filepath: str) -> List[Dict]:
    """
    Load users from JSON file.

    Args:
        filepath: Path to users-with-roles.json

    Returns:
        List of user dicts
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        users = json.load(f)
    return users


def get_role_users(domain: str, role_id: int, cookies: Optional[str] = None) -> Optional[List[str]]:
    """
    Get list of user UIDs assigned to a role.

    Args:
        domain: The Socrata domain
        role_id: The role ID
        cookies: Optional cookie string for authentication

    Returns:
        List of user UIDs in the role, or None on error
    """
    url = f"https://{domain}/api/roles/{role_id}/users"

    headers = {}
    if cookies:
        headers['Cookie'] = cookies

    try:
        response = requests.get(url, headers=headers, timeout=30)

        if response.status_code == 200:
            users = response.json()
            # Extract user IDs from response
            user_ids = [user.get('id') for user in users if user.get('id')]
            return user_ids
        else:
            print(f"    ❌ Error fetching role {role_id} users: Status {response.status_code}")
            return None

    except requests.exceptions.RequestException as e:
        print(f"    ❌ Request error for role {role_id}: {str(e)}")
        return None


def main():
    print("=" * 70)
    print("VERIFY USERS REMOVED FROM ROLES")
    print("=" * 70)
    print(f"Domain: {DOMAIN}")
    print(f"Input file: {USERS_FILE}")
    print("=" * 70)
    print()

    # Get browser cookies for authentication
    print("Getting authentication from browser...")
    cookies = get_browser_cookies(DOMAIN)
    if not cookies:
        print("  ⚠️  No cookies found - trying without authentication")
    print()

    # Load users
    print("Loading users from JSON file...")
    users = load_users(USERS_FILE)
    print(f"Loaded {len(users)} users")
    print()

    # Group users by role_id
    users_by_role = {}
    for user in users:
        role_id = user['role_id']
        if role_id not in users_by_role:
            users_by_role[role_id] = []
        users_by_role[role_id].append(user)

    print(f"Checking {len(users_by_role)} unique roles...")
    print()

    # Track results
    results = {
        'verified_removed': [],  # Users confirmed removed
        'still_assigned': [],     # Users still in role
        'errors': []              # Roles we couldn't check
    }

    # Check each role
    for role_id, role_users in users_by_role.items():
        role_name = role_users[0]['role']
        print(f"Checking role: {role_name} (ID: {role_id}) - {len(role_users)} users to verify")

        # Get current users in this role
        current_users = get_role_users(DOMAIN, role_id, cookies)

        if current_users is None:
            print(f"  ❌ Could not verify role {role_id}")
            results['errors'].append({
                'role_id': role_id,
                'role': role_name,
                'users': role_users
            })
            print()
            continue

        # Convert to set for faster lookup
        current_user_set = set(current_users)

        # Check each user we removed
        for user in role_users:
            uid = user['uid']
            email = user['email']

            if uid in current_user_set:
                print(f"  ⚠️  STILL ASSIGNED: {email} ({uid})")
                results['still_assigned'].append({
                    'uid': uid,
                    'email': email,
                    'role_id': role_id,
                    'role': role_name
                })
            else:
                print(f"  ✅ Verified removed: {email} ({uid})")
                results['verified_removed'].append({
                    'uid': uid,
                    'email': email,
                    'role_id': role_id,
                    'role': role_name
                })

        print()

    # Print summary
    print("=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Total users checked: {len(users)}")
    print(f"Verified removed: {len(results['verified_removed'])}")
    print(f"Still assigned: {len(results['still_assigned'])}")
    print(f"Errors: {len(results['errors'])}")
    print()

    if results['verified_removed']:
        print("✅ Successfully verified removed:")
        print(f"   {len(results['verified_removed'])} users confirmed removed from roles")
        print()

    if results['still_assigned']:
        print("⚠️  WARNING: Users still assigned to roles:")
        for item in results['still_assigned']:
            print(f"  - {item['email']} ({item['uid']})")
            print(f"    Role: {item['role']} (ID: {item['role_id']})")
        print()

    if results['errors']:
        print("❌ Could not verify these roles:")
        for item in results['errors']:
            print(f"  - Role: {item['role']} (ID: {item['role_id']})")
            print(f"    Affected users: {len(item['users'])}")
        print()

    if len(results['verified_removed']) == len(users) and not results['still_assigned']:
        print("=" * 70)
        print("✅ SUCCESS: All users have been removed from their roles!")
        print("=" * 70)
    else:
        print("=" * 70)
        print("⚠️  VERIFICATION INCOMPLETE")
        print("=" * 70)

    print()


if __name__ == "__main__":
    main()
