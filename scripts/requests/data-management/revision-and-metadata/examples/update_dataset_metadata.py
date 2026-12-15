#!/usr/bin/env python3

"""
Update Dataset Metadata

Creates a new draft with updated custom metadata for an existing published dataset.
Uses the copySchema method to create a working copy, then updates metadata via Views API.

Key steps:
1. Create new draft by copying schema from published dataset
2. Update draft metadata via Views API
3. Verify custom metadata was persisted
4. Return draft fourfour for further work
"""

import os
import sys
import json
import random
import string
import requests
from datetime import datetime

# =============================================================================
# CONFIGURATION
# =============================================================================

DOMAIN = "tyler-odp.demo.socrata.com"
USERNAME = os.environ.get("SOCRATA_USERNAME", "")
PASSWORD = os.environ.get("SOCRATA_PASSWORD", "")

# Dataset to create draft from (change this to update a different dataset)
DATASET_FOURFOUR = "iniu-mttt"


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def generate_random_string(length=6):
    """Generate random alphanumeric string"""
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))


# =============================================================================
# DRAFT CREATION AND METADATA UPDATE
# =============================================================================

def update_dataset_metadata(domain, fourfour, username, password):
    """
    Create a new draft with updated custom metadata for an existing dataset.

    Args:
        domain: The Socrata domain
        fourfour: The dataset 4x4 ID (published view)
        username: Username for authentication
        password: Password for authentication

    Returns:
        Tuple of (success: bool, draft_fourfour: str or None)
    """
    print(f"Creating new draft for dataset: {fourfour}")
    print()

    # -------------------------------------------------------------------------
    # Step 1: Generate random values for custom metadata fields
    # -------------------------------------------------------------------------
    field_a_value = generate_random_string(6)
    field_b_value = generate_random_string(6)
    field_c_value = generate_random_string(6)

    # -------------------------------------------------------------------------
    # Step 2: Create new draft by copying schema from published view
    # copySchema returns existing working copy if one exists, or creates new one
    # -------------------------------------------------------------------------
    print(f"Creating new draft revision...")
    copy_url = f"https://{domain}/api/views/{fourfour}/publication.json?method=copySchema"

    copy_response = requests.post(
        copy_url,
        auth=(username, password),
        timeout=30
    )

    if copy_response.status_code not in [200, 201]:
        print(f"  Could not create draft (status {copy_response.status_code})")
        print(f"     Response: {copy_response.text[:500]}")
        return False, None, None

    draft_data = copy_response.json()
    draft_fourfour = draft_data.get('id')

    if not draft_fourfour:
        print(f"  Draft created but no ID returned")
        return False, None, None

    print(f"  New draft created: {draft_fourfour}")
    print()

    # -------------------------------------------------------------------------
    # Step 3: Update draft metadata via Views API
    # Custom metadata is stored in metadata.custom_fields
    # -------------------------------------------------------------------------
    print(f"Updating draft custom metadata...")
    print(f"  - Test Field A: {field_a_value}")
    print(f"  - Test Field B: {field_b_value}")
    print(f"  - Test Field C: {field_c_value}")
    print()

    views_url = f"https://{domain}/api/views/{draft_fourfour}.json"

    views_update = {
        "metadata": {
            "custom_fields": {
                "Custom Test": {
                    "Test Field A": field_a_value,
                    "Test Field B": field_b_value,
                    "Test Field C": field_c_value
                }
            }
        }
    }

    update_response = requests.put(
        views_url,
        auth=(username, password),
        json=views_update,
        headers={'Content-Type': 'application/json'},
        timeout=30
    )

    if update_response.status_code not in [200, 201]:
        print(f"  Failed to update draft metadata (status {update_response.status_code})")
        print(f"     Response: {update_response.text[:500]}")
        return False, draft_fourfour, None

    print(f"  Draft metadata updated (status {update_response.status_code})")
    print()

    # -------------------------------------------------------------------------
    # Step 4: Verify custom metadata was persisted correctly
    # -------------------------------------------------------------------------
    print(f"Verifying custom metadata...")
    verify_response = requests.get(
        views_url,
        auth=(username, password),
        timeout=30
    )

    if verify_response.status_code == 200:
        verify_data = verify_response.json()
        custom_fields = verify_data.get('metadata', {}).get('custom_fields', {}).get('Custom Test', {})

        if custom_fields:
            print(f"  Custom metadata successfully updated:")
            print(f"    - Test Field A: {custom_fields.get('Test Field A', 'NOT FOUND')}")
            print(f"    - Test Field B: {custom_fields.get('Test Field B', 'NOT FOUND')}")
            print(f"    - Test Field C: {custom_fields.get('Test Field C', 'NOT FOUND')}")
        else:
            print(f"  Custom metadata not found in draft")
            return False, draft_fourfour, None
    else:
        print(f"  Could not verify (status {verify_response.status_code})")
        return False, draft_fourfour, None

    print()

    # -------------------------------------------------------------------------
    # Step 5: Save output information to JSON file
    # -------------------------------------------------------------------------
    # Draft revisions created via copySchema always have revision_seq 0
    revision_seq = 0
    revision_link = f'https://{domain}/d/{draft_fourfour}/revisions/{revision_seq}'

    output_dict = {
        'published_dataset': fourfour,
        'published_dataset_link': f'https://{domain}/d/{fourfour}',
        'draft_fourfour': draft_fourfour,
        'draft_link': f'https://{domain}/d/{draft_fourfour}',
        'revision_seq': revision_seq,
        'revision_link': revision_link,
        'created_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        'custom_fields': {
            'test_field_a': field_a_value,
            'test_field_b': field_b_value,
            'test_field_c': field_c_value
        }
    }

    with open('update_output.json', 'w') as output_file:
        json.dump(output_dict, output_file, indent=2)

    print(f"  Output saved to update_output.json")
    print()

    return True, draft_fourfour, revision_link


# =============================================================================
# MAIN EXECUTION
# =============================================================================

def main():
    print("=" * 70)
    print("UPDATE DATASET METADATA")
    print("=" * 70)
    print(f"Domain: {DOMAIN}")
    print(f"Username: {USERNAME}")
    print(f"Dataset: {DATASET_FOURFOUR}")
    print("=" * 70)
    print()

    # Create draft and update metadata
    try:
        success, draft_fourfour, revision_link = update_dataset_metadata(DOMAIN, DATASET_FOURFOUR, USERNAME, PASSWORD)

        if success and draft_fourfour:
            print("=" * 70)
            print("DRAFT CREATED SUCCESSFULLY WITH UPDATED METADATA")
            print("=" * 70)
            print()
            print(f"Published dataset: https://{DOMAIN}/d/{DATASET_FOURFOUR}")
            print(f"New draft: https://{DOMAIN}/d/{draft_fourfour}")
            if revision_link:
                print(f"Revision: {revision_link}")
            print()
        else:
            print("=" * 70)
            print("FAILED TO CREATE DRAFT WITH UPDATED METADATA")
            print("=" * 70)
            if draft_fourfour:
                print(f"Draft was created but metadata update failed: {draft_fourfour}")
            sys.exit(1)

    except Exception as e:
        import traceback
        print(f"\nError updating dataset: {e}")
        print("\nFull traceback:")
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
