# Update Dataset with Data and Metadata (Customer Pattern)

## Overview

Updates an existing dataset with fresh data from Snowflake and updated custom metadata. Uses socrata-py's `create_update_revision` to update both data and metadata together in a single workflow.

## Key Architectural Changes

### Uses create_update_revision Instead of copySchema

**Previous Approach (copySchema):**
- Created separate working copy (draft)
- Updated metadata via Views API
- Required manual publishing step
- Data and metadata updated separately

**New Approach (create_update_revision):**
- Updates existing dataset directly
- Data and metadata updated together
- Uses socrata-py's native update workflow
- Applies revision automatically

###Follows Same Pattern as Create Script

Both scripts now follow identical workflow:
```python
1. Download pandas DataFrame from Snowflake
2. Extract metadata from data
3. Create/Update with metadata parameter
4. Upload DataFrame
5. Standardize columns (eval pattern)
6. Apply revision
7. Save output
```

The only difference is step 3:
- **Create:** `socrata.create(metadata={...}).df(df)`
- **Update:** `view.revisions.create_update_revision(metadata={...})`

## How It Works

### 1. Download from Snowflake
Downloads pandas DataFrame from specified Snowflake table (same as create).

### 2. Extract Metadata
Analyzes DataFrame to extract metadata values:
- Row counts, date ranges, statistics
- Data quality indicators
- Business metrics from actual data

### 3. Create Update Revision with Metadata
Uses `view.revisions.create_update_revision()` with metadata parameter:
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

This creates an update revision with custom metadata already embedded.

### 4. Upload Data
Replaces dataset data with fresh Snowflake data:
```python
upload = revision.create_upload('Snowflake Data Update')
source = upload.df(snow_dataset_df)
```

### 5. Standardize Columns
Uses eval pattern to build operation chain (same as create script):
- Adds `data_loaded_at` column
- Lowercases column names
- Standardizes date formats
- Handles column rename conflicts

### 6. Apply Revision
Executes operation chain: `eval(new_output_str + '.run()')`

### 7. Save Output
Saves update information including metadata values extracted from Snowflake.

## Why This Approach

### Unified Workflow
- Data and metadata updated together in single operation
- No separate metadata API calls needed
- Consistent with socrata-py design patterns
- Same pattern as create script (easier to maintain)

### Replace Pattern (Not Draft)
- Updates existing dataset directly
- No working copy created
- Changes applied immediately upon revision apply
- Simpler workflow for automated updates

### Metadata from Source Data
- Metadata stays in sync with actual data
- Calculated from the data being uploaded
- No stale metadata values
- Business logic for metadata extraction is customizable

## Comparison with Create Script

| Aspect | Create | Update |
|--------|--------|--------|
| Socrata Operation | `socrata.create()` | `view.revisions.create_update_revision()` |
| Target | New dataset | Existing dataset |
| Data Source | Snowflake DataFrame | Snowflake DataFrame |
| Metadata | Included in create | Included in update revision |
| Column Standardization | Yes (eval pattern) | Yes (eval pattern) |
| Apply Pattern | `output.run()` | `output.run()` |
| Result | New dataset created | Existing dataset updated |

## Configuration

Edit these variables at the top of the script:
```python
DOMAIN = "data.staff.sf.gov"
USERNAME = "your_username"
PASSWORD = "your_password"
```

Implement:
- `download_pandas_table()`: Your Snowflake connection logic
- `connect_to_socrata()`: Your Socrata connection logic
- `extract_metadata_from_dataframe()`: Your metadata extraction logic

## Usage

```bash
python3 update_dataset_metadata.py <dataset_fourfour> <table_name> <schema>
```

Example:
```bash
python3 update_dataset_metadata.py abc1-2def MY_TABLE PUBLIC
```

## Output

Creates `outputs.json` with:
- `dataset_link`: Link to updated dataset
- `fourfour`: Dataset 4x4 ID
- `revision_id`: Update revision ID
- `updated_at`: Timestamp
- `custom_fields`: Dictionary of metadata values extracted from Snowflake

## Important Differences from Examples Folder

### Examples Folder Update Script
- Creates draft via copySchema
- Updates metadata only (no data)
- Uses Views API for metadata
- Requires manual publish

### Customer Pattern Update Script
- Creates update revision via socrata-py
- Updates both data AND metadata
- Uses socrata-py's native API
- Applies revision automatically

### When to Use Each

**Use Customer Pattern When:**
- Updating dataset with fresh Snowflake data
- Want metadata to reflect current data
- Need automated data refresh workflow
- Following existing customer patterns

**Use Examples Pattern When:**
- Only updating metadata (no data changes)
- Want to review changes before applying
- Need working copy/draft workflow
- Simpler metadata-only updates

## Notes

- Updates existing dataset (does not create draft)
- Both data and metadata are updated together
- Revision is applied automatically
- Follows customer's existing eval pattern for column standardization
- Metadata values come from actual Snowflake data
- Customize `extract_metadata_from_dataframe()` for your needs
