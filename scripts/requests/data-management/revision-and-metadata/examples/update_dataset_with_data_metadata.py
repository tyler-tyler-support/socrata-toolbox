#!/usr/bin/env python3

"""
Update Dataset with Data and Metadata (socrata-py pattern)

Updates an existing dataset with fresh data and updated custom metadata.
Uses socrata-py's create_update_revision to update both data and metadata together.

Key steps:
1. Load data from CSV file
2. Create update revision with custom metadata
3. Upload data to replace existing dataset content
4. Apply revision to finalize changes
"""

import os
import sys
import json
import random
import string
import tempfile
from datetime import datetime
from socrata.authorization import Authorization
from socrata import Socrata

# =============================================================================
# CONFIGURATION
# =============================================================================

DOMAIN = "tyler-odp.demo.socrata.com"
USERNAME = os.environ.get("SOCRATA_USERNAME", "")
PASSWORD = os.environ.get("SOCRATA_PASSWORD", "")

# Dataset to update (provide 4x4 ID)
DATASET_FOURFOUR = "9tvy-dgey"


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def generate_random_string(length=6):
    """Generate random alphanumeric string for test metadata values"""
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))


# =============================================================================
# DATASET UPDATE
# =============================================================================

def update_dataset_with_data(socrata, fourfour):
    """
    Update existing dataset with fresh data and custom metadata.

    This approach:
    - Updates the existing dataset directly (not a draft)
    - Replaces data with new CSV content
    - Updates custom metadata at the same time
    - Uses socrata-py's native update workflow

    Args:
        socrata: Socrata client
        fourfour: Dataset 4x4 ID to update

    Returns:
        Tuple of (revision, output, field_values)
    """
    # -------------------------------------------------------------------------
    # Step 1: Generate random metadata values
    # In production, extract these from your data source
    # -------------------------------------------------------------------------
    field_values = {
        'field_a': generate_random_string(6),
        'field_b': generate_random_string(6),
        'field_c': generate_random_string(6)
    }

    print(f"Updating dataset {fourfour}...")
    print(f"  Metadata values:")
    print(f"    - Test Field A: {field_values['field_a']}")
    print(f"    - Test Field B: {field_values['field_b']}")
    print(f"    - Test Field C: {field_values['field_c']}")
    print()

    # -------------------------------------------------------------------------
    # Step 2: Lookup existing dataset
    # -------------------------------------------------------------------------
    print(f"Looking up dataset...")
    view = socrata.views.lookup(fourfour)
    print(f"  Found dataset: {view.attributes.get('name', 'N/A')}")
    print()

    # -------------------------------------------------------------------------
    # Step 3: Create update revision with metadata
    # The metadata parameter includes custom fields that will be applied
    # when the revision is finalized
    # -------------------------------------------------------------------------
    print(f"Creating update revision with metadata...")

    revision = view.revisions.create_update_revision(
        permission="site",
        metadata={
            "metadata": {
                "custom_fields": {
                    "Custom Test": {
                        "Test Field A": field_values['field_a'],
                        "Test Field B": field_values['field_b'],
                        "Test Field C": field_values['field_c']
                    }
                }
            }
        }
    )

    print(f"  Update revision created")
    print(f"    - Revision ID: {revision.attributes.get('id', 'N/A')}")
    print()

    # -------------------------------------------------------------------------
    # Step 4: Create temporary CSV file with new data
    # In production, this would be your actual data file
    # -------------------------------------------------------------------------
    print(f"Preparing data for upload...")

    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as temp_file:
        temp_file.write("column1,column2,column3\n")
        temp_file.write("updated_value_1,100,2024-01-15\n")
        temp_file.write("updated_value_2,200,2024-01-16\n")
        temp_file.write("updated_value_3,300,2024-01-17\n")
        temp_filename = temp_file.name

    # -------------------------------------------------------------------------
    # Step 5: Upload data to revision
    # This replaces the existing dataset data
    # -------------------------------------------------------------------------
    print(f"Uploading data to revision...")

    upload = revision.create_upload('Data Update via socrata-py')

    with open(temp_filename, 'r') as csv_file:
        source = upload.csv(csv_file)

    # Wait for upload processing to complete
    input_schema = source.get_latest_input_schema()
    output = input_schema.get_latest_output_schema()
    output = output.wait_for_finish()

    print(f"  Data uploaded successfully")
    print()

    # -------------------------------------------------------------------------
    # Step 6: Apply revision
    # This finalizes the update with both data and metadata changes
    # -------------------------------------------------------------------------
    print(f"Applying revision...")
    output.run()
    print(f"  Revision applied successfully")
    print()

    # Clean up temporary file
    import os
    if os.path.exists(temp_filename):
        os.remove(temp_filename)

    return revision, output, field_values


# =============================================================================
# MAIN EXECUTION
# =============================================================================

def main():
    """
    Update dataset with fresh data and metadata.

    Usage:
        python3 update_dataset_with_data_metadata.py
    """
    print("=" * 70)
    print("UPDATE DATASET WITH DATA AND METADATA (SOCRATA-PY)")
    print("=" * 70)
    print(f"Domain: {DOMAIN}")
    print(f"Dataset: {DATASET_FOURFOUR}")
    print("=" * 70)
    print()

    # Connect to Socrata
    print("Connecting to Socrata...")
    auth = Authorization(
        DOMAIN,
        username=USERNAME,
        password=PASSWORD
    )
    socrata = Socrata(auth)
    print("  Connected")
    print()

    # Update dataset with fresh data and metadata
    try:
        revision, output, field_values = update_dataset_with_data(
            socrata, DATASET_FOURFOUR
        )

        # Get revision sequence number for proper revision link
        revision_seq = revision.attributes.get('revision_seq', None)
        revision_link = f'https://{DOMAIN}/d/{DATASET_FOURFOUR}/revisions/{revision_seq}' if revision_seq is not None else None

        # Save output
        output_dict = {
            'dataset_link': f'https://{DOMAIN}/d/{DATASET_FOURFOUR}',
            'fourfour': DATASET_FOURFOUR,
            'revision_id': revision.attributes.get('id', None),
            'revision_seq': revision_seq,
            'revision_link': revision_link,
            'updated_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'custom_fields': field_values
        }

        with open('update_with_data_output.json', 'w') as output_file:
            json.dump(output_dict, output_file, indent=2)

        print("=" * 70)
        print("DATASET UPDATED SUCCESSFULLY")
        print("=" * 70)
        print()
        print(f"Dataset: https://{DOMAIN}/d/{DATASET_FOURFOUR}")
        if revision_link:
            print(f"Revision: {revision_link}")
        print(f"Both data and custom metadata updated")
        print()
        print(f"Output saved to update_with_data_output.json")
        print()

    except Exception as e:
        import traceback
        print(f"\nError updating dataset: {e}")
        print("\nFull traceback:")
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
