# Update Dataset with Data and Metadata (socrata-py)

## Overview

Updates an existing dataset with fresh data and updated custom metadata using socrata-py's `create_update_revision` method. This approach updates both data and metadata together in a single unified workflow.

## Key Differences from update_dataset_metadata.py

### update_dataset_metadata.py (CopySchema Method)
- Creates a separate draft via copySchema
- Updates metadata only (no data changes)
- Uses Views API for metadata updates
- Requires manual publishing step
- Good for metadata-only updates

### update_dataset_with_data_metadata.py (Replace Method)
- Uses `create_update_revision` with metadata parameter
- Updates both data AND metadata together
- Uses socrata-py's native API
- Applies revision automatically
- Good for data refresh workflows

## How It Works

### 1. Generate Metadata Values
Generates random values for demonstration. In production, extract these from your data source:
```python
field_values = {
    'field_a': generate_random_string(6),
    'field_b': generate_random_string(6),
    'field_c': generate_random_string(6)
}
```

### 2. Lookup Existing Dataset
Retrieves the dataset object using its 4x4 ID:
```python
view = socrata.views.lookup(fourfour)
```

### 3. Create Update Revision with Metadata
Creates an update revision with custom metadata embedded:
```python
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
```

This creates an update revision with custom metadata already configured.

### 4. Upload Data
Replaces dataset data with fresh CSV content:
```python
upload = revision.create_upload('Data Update via socrata-py')
source = upload.csv(csv_file)
```

### 5. Apply Revision
Finalizes the update with both data and metadata changes:
```python
output.run()
```

## Why This Approach

### Unified Workflow
- Data and metadata updated together in single operation
- No separate API calls needed for metadata
- Consistent with socrata-py design patterns
- Simpler code flow

### Replace Pattern
- Updates existing dataset directly
- No working copy/draft created
- Changes applied immediately upon revision apply
- Ideal for automated data refresh workflows

### Metadata Stays in Sync
- Metadata can be calculated from the data being uploaded
- No risk of stale metadata values
- Single source of truth for both data and metadata

## Configuration

Edit these variables at the top of the script:
```python
DOMAIN = "example.demo.socrata.com"
USERNAME = "your_username"
PASSWORD = "your_password"
DATASET_FOURFOUR = "abc1-2def"  # Dataset to update
```

## Usage

```bash
python3 update_dataset_with_data_metadata.py
```

## Output

Creates `update_with_data_output.json` with:
- `dataset_link`: Link to updated dataset
- `fourfour`: Dataset 4x4 ID
- `revision_id`: Update revision ID
- `updated_at`: Timestamp
- `custom_fields`: Dictionary of metadata values

## When to Use This vs Other Update Scripts

### Use update_dataset_with_data_metadata.py When:
- Updating dataset with fresh data
- Want metadata to reflect current data
- Need automated data refresh workflow
- Data and metadata should update together

### Use update_dataset_metadata.py When:
- Only updating metadata (no data changes)
- Want to review changes in draft before applying
- Need working copy workflow
- Metadata-only updates

### Use Customer Pattern When:
- Integrating with Snowflake data source
- Need column standardization (lowercase, date formats)
- Following existing customer eval() pattern
- Production workflows with specific data transformations

## Notes

- Updates existing dataset (does not create draft)
- Both data and metadata are updated together
- Revision is applied automatically
- Uses minimal CSV for demonstration (replace with your data)
- Metadata values are random (customize for your needs)
- Simpler than customer pattern (no eval, no column standardization)
