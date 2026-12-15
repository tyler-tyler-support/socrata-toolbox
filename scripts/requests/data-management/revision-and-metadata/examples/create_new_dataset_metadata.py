#!/usr/bin/env python3

"""
Create New Dataset with Metadata

Creates a new dataset on a Socrata domain using socrata-py library.
Adds custom metadata fields to the dataset before applying the initial revision.

Key steps:
1. Create dataset using socrata-py with minimal CSV data
2. Update draft revision metadata via Publishing API
3. Apply revision to finalize dataset
4. Verify custom metadata was persisted
"""

import sys
import json
import tempfile
import os
import random
import string
import requests
from datetime import datetime
from socrata.authorization import Authorization
from socrata import Socrata

# =============================================================================
# CONFIGURATION
# =============================================================================

DOMAIN = "tyler-odp.demo.socrata.com"
USERNAME = os.environ.get("SOCRATA_USERNAME", "")
PASSWORD = os.environ.get("SOCRATA_PASSWORD", "")

DATASET_DESCRIPTION = "This is a test dataset created via API."


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def get_dataset_name():
    """Generate dataset name with current timestamp"""
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return f"Metadata Test: {current_time}"


def generate_random_string(length=6):
    """Generate random alphanumeric string"""
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))


# =============================================================================
# DATASET CREATION
# =============================================================================

def create_new_dataset(domain, socrata, dataset_name, dataset_description):
    """
    Create a new dataset using socrata-py with custom metadata.

    Args:
        domain: The Socrata domain
        socrata: Socrata client
        dataset_name: Name of the dataset
        dataset_description: Description of the dataset

    Returns:
        Tuple of (revision, output, fourfour)
    """
    print(f"Creating dataset: {dataset_name}")
    print()

    # -------------------------------------------------------------------------
    # Step 1: Create temporary CSV file
    # socrata-py requires data to create a dataset, so we use minimal CSV
    # -------------------------------------------------------------------------
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as temp_file:
        temp_file.write("column1\n")
        temp_file.write("placeholder\n")
        temp_filename = temp_file.name

    try:
        # -------------------------------------------------------------------------
        # Step 2: Create dataset using socrata-py
        # This creates a draft revision (not published)
        # -------------------------------------------------------------------------
        create_operation = socrata.create(
            name=dataset_name,
            description=dataset_description
        )

        with open(temp_filename, 'r') as csv_file:
            (revision, output) = create_operation.csv(csv_file)

        fourfour = revision.attributes['fourfour']

        print(f"Dataset created successfully")
        print(f"  - Dataset ID (4x4): {fourfour}")
        print(f"  - Revision ID: {revision.attributes.get('id', 'N/A')}")
        print(f"  - Draft link: https://{domain}/d/{fourfour}")
        print()

        # -------------------------------------------------------------------------
        # Step 3: Generate random values for custom metadata fields
        # -------------------------------------------------------------------------
        field_a_value = generate_random_string(6)
        field_b_value = generate_random_string(6)
        field_c_value = generate_random_string(6)

        # -------------------------------------------------------------------------
        # Step 4: Fetch current draft revision from Publishing API
        # Revision sequence 0 is the current draft
        # -------------------------------------------------------------------------
        print(f"Adding custom metadata to revision...")

        revision_url = f"https://{domain}/api/publishing/v1/revision/{fourfour}/0"

        rev_response = requests.get(
            revision_url,
            auth=(USERNAME, PASSWORD),
            timeout=30
        )

        if rev_response.status_code != 200:
            print(f"  Could not fetch draft revision (status {rev_response.status_code})")
            print(f"  Applying revision without custom metadata...")
            output.run()
            return revision, output, fourfour

        rev_data = rev_response.json()
        metadata = rev_data.get('resource', {}).get('metadata', {})

        # Initialize metadata structures if they don't exist
        if 'metadata' not in metadata:
            metadata['metadata'] = {}
        if 'custom_fields' not in metadata['metadata']:
            metadata['metadata']['custom_fields'] = {}
        if 'inputs' not in metadata:
            metadata['inputs'] = []

        # -------------------------------------------------------------------------
        # Step 5: Add custom metadata in two places (both required)
        #
        # custom_fields: Used for display in the UI
        # inputs array: Used for persistence in the backend
        # -------------------------------------------------------------------------

        # Add to custom_fields (for display)
        metadata['metadata']['custom_fields']['Custom Test'] = {
            "Test Field A": field_a_value,
            "Test Field B": field_b_value,
            "Test Field C": field_c_value
        }

        # Remove any existing custom_test inputs
        metadata['inputs'] = [
            inp for inp in metadata['inputs']
            if inp.get('qualifier') != '_custom_test'
        ]

        # Add to inputs array (for persistence)
        # qualifier="_custom_test" identifies these as custom test fields
        # field_name uses snake_case convention
        metadata['inputs'].extend([
            {
                "qualifier": "_custom_test",
                "field_name": "test_field_a",
                "value": field_a_value
            },
            {
                "qualifier": "_custom_test",
                "field_name": "test_field_b",
                "value": field_b_value
            },
            {
                "qualifier": "_custom_test",
                "field_name": "test_field_c",
                "value": field_c_value
            }
        ])

        # -------------------------------------------------------------------------
        # Step 6: Build PUT payload
        # IMPORTANT: Use root-level "metadata" and "attachments", NOT "resource"
        # This format matches what the UI sends
        # -------------------------------------------------------------------------
        put_payload = {
            "metadata": metadata,
            "attachments": []
        }

        # -------------------------------------------------------------------------
        # Step 7: Update draft revision with custom metadata
        # This must be done BEFORE applying the revision
        # -------------------------------------------------------------------------
        print(f"  Updating draft revision with custom metadata...")
        print(f"    - Test Field A: {field_a_value}")
        print(f"    - Test Field B: {field_b_value}")
        print(f"    - Test Field C: {field_c_value}")

        update_response = requests.put(
            revision_url,
            auth=(USERNAME, PASSWORD),
            json=put_payload,
            headers={'Content-Type': 'application/json'},
            timeout=30
        )

        if update_response.status_code in [200, 201, 202]:
            print(f"  Draft revision updated (status {update_response.status_code})")
        else:
            print(f"  Failed to update draft revision (status {update_response.status_code})")
            print(f"     Response: {update_response.text[:500]}")
            print(f"  Applying revision without custom metadata...")
            output.run()
            return revision, output, fourfour

        print()

        # -------------------------------------------------------------------------
        # Step 8: Apply the revision using socrata-py
        # This finalizes the dataset with the custom metadata
        # -------------------------------------------------------------------------
        print(f"Applying revision...")
        output.run()
        print(f"  Revision applied")
        print()

        # -------------------------------------------------------------------------
        # Step 9: Verify custom metadata was persisted correctly
        # -------------------------------------------------------------------------
        print(f"Verifying custom metadata...")
        verify_response = requests.get(
            revision_url,
            auth=(USERNAME, PASSWORD),
            timeout=30
        )

        if verify_response.status_code == 200:
            verify_data = verify_response.json()
            custom_fields = verify_data.get('resource', {}).get('metadata', {}).get('metadata', {}).get('custom_fields', {}).get('Custom Test', {})

            if custom_fields:
                print(f"  Custom metadata successfully added:")
                print(f"    - Test Field A: {custom_fields.get('Test Field A', 'NOT FOUND')}")
                print(f"    - Test Field B: {custom_fields.get('Test Field B', 'NOT FOUND')}")
                print(f"    - Test Field C: {custom_fields.get('Test Field C', 'NOT FOUND')}")
            else:
                print(f"  Custom metadata not found in revision")
        else:
            print(f"  Could not verify (status {verify_response.status_code})")

        print()

        return revision, output, fourfour

    finally:
        # Clean up temporary CSV file
        if os.path.exists(temp_filename):
            os.remove(temp_filename)


# =============================================================================
# MAIN EXECUTION
# =============================================================================

def main():
    print("=" * 70)
    print("CREATE NEW DATASET WITH METADATA (SOCRATA-PY)")
    print("=" * 70)
    print(f"Domain: {DOMAIN}")
    print(f"Username: {USERNAME}")
    print("=" * 70)
    print()

    dataset_name = get_dataset_name()
    print(f"Dataset Name: {dataset_name}")
    print()

    # Connect to Socrata using username/password authentication
    print("Connecting to Socrata with username/password...")
    auth = Authorization(
        DOMAIN,
        username=USERNAME,
        password=PASSWORD
    )
    socrata = Socrata(auth)
    print("  Connected to Socrata")
    print()

    # Create dataset with custom metadata
    try:
        revision, output, fourfour = create_new_dataset(
            DOMAIN, socrata, dataset_name, DATASET_DESCRIPTION
        )

        # Get revision sequence number for proper revision link
        revision_seq = revision.attributes.get('revision_seq', None)
        revision_link = f'https://{DOMAIN}/d/{fourfour}/revisions/{revision_seq}' if revision_seq is not None else None

        # Save output information to JSON file
        output_dict = {
            'dataset_draft_link': f'https://{DOMAIN}/d/{fourfour}',
            'fourfour': fourfour,
            'revision_id': revision.attributes.get('id', None),
            'revision_seq': revision_seq,
            'revision_link': revision_link
        }

        with open('outputs.json', 'w') as output_file:
            json.dump(output_dict, output_file, indent=2)

        print()
        if revision_link:
            print(f"  Revision: {revision_link}")
        print("  Output saved to outputs.json")
        print()
        print("=" * 70)

    except Exception as e:
        import traceback
        print(f"\nError creating dataset: {e}")
        print("\nFull traceback:")
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
