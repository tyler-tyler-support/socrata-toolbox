#!/usr/bin/env python3

"""
Create Simple Dataset

Creates a new dataset on a Socrata domain using socrata-py.
No metadata updates - just creates a basic dataset for manual testing.
"""

import sys
import json
import tempfile
import os
from datetime import datetime
from socrata.authorization import Authorization
from socrata import Socrata

# API Configuration
DOMAIN = "tyler-odp.demo.socrata.com"
USERNAME = os.environ.get("SOCRATA_USERNAME", "")
PASSWORD = os.environ.get("SOCRATA_PASSWORD", "")

def get_dataset_name():
    """Generate dataset name with current time"""
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return f"Metadata Test: {current_time}"

DATASET_DESCRIPTION = "This is a test dataset created via API."


def main():
    print("=" * 70)
    print("CREATE SIMPLE DATASET (FOR MANUAL METADATA TESTING)")
    print("=" * 70)
    print(f"Domain: {DOMAIN}")
    print(f"Username: {USERNAME}")
    print("=" * 70)
    print()

    # Generate dataset name with current time
    dataset_name = get_dataset_name()
    print(f"Dataset Name: {dataset_name}")
    print()

    # Connect to Socrata
    print("Connecting to Socrata with username/password...")
    auth = Authorization(
        DOMAIN,
        username=USERNAME,
        password=PASSWORD
    )
    socrata = Socrata(auth)
    print("  ✓ Connected to Socrata")
    print()

    # Create a temporary CSV file with minimal data
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as temp_file:
        temp_file.write("column1\n")
        temp_file.write("placeholder\n")
        temp_filename = temp_file.name

    try:
        # Create dataset and load the minimal CSV
        print(f"Creating dataset: {dataset_name}")
        create_operation = socrata.create(
            name=dataset_name,
            description=DATASET_DESCRIPTION
        )

        # Run the operation with CSV file
        with open(temp_filename, 'r') as csv_file:
            (revision, output) = create_operation.csv(csv_file)

        fourfour = revision.attributes['fourfour']

        print()
        print(f"✅ Dataset created successfully!")
        print(f"  - Dataset ID (4x4): {fourfour}")
        print(f"  - Revision ID: {revision.attributes.get('id', 'N/A')}")
        print(f"  - Draft link: https://{DOMAIN}/d/{fourfour}")
        print()

        # Apply the initial revision
        print(f"Applying initial revision...")
        output.run()
        print(f"  ✓ Initial revision applied")
        print()

        # Save output to JSON file
        output_dict = {
            'dataset_draft_link': f'https://{DOMAIN}/d/{fourfour}',
            'fourfour': fourfour,
            'revision_id': revision.attributes.get('id', None)
        }

        with open('simple_dataset_output.json', 'w') as output_file:
            json.dump(output_dict, output_file, indent=2)

        print("  ✓ Output saved to simple_dataset_output.json")
        print()
        print("=" * 70)
        print("READY FOR MANUAL METADATA TESTING")
        print("=" * 70)
        print()
        print("Next steps:")
        print("  1. Open your browser with network tools (F12)")
        print("  2. Go to the draft link above")
        print("  3. Click 'Edit Dataset'")
        print("  4. Add custom metadata in the 'Custom Test' fieldset")
        print("  5. Save the HAR file with the network traffic")
        print()

    except Exception as e:
        import traceback
        print(f"\n❌ Error creating dataset: {e}")
        print("\nFull traceback:")
        traceback.print_exc()
        sys.exit(1)
    finally:
        # Clean up temp file
        if os.path.exists(temp_filename):
            os.remove(temp_filename)


if __name__ == "__main__":
    main()
