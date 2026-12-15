# Create New Dataset with Metadata (Customer Pattern)

## Overview

Creates a new dataset using socrata-py with data from Snowflake, standardizes columns following the customer's pattern, and adds custom metadata before applying the revision.

## Key Differences from Original Customer Script

### 1. Added Custom Metadata Function
```python
def add_custom_metadata(domain, fourfour, username, password, field_values):
```

New function that:
- Fetches draft revision from Publishing API
- Adds custom metadata to both `custom_fields` and `inputs` array
- Uses PUT request with root-level metadata (not wrapped in `resource`)
- Called BEFORE `eval(new_output_str + '.run()')`

### 2. Metadata Added Before Revision Apply
**Original:**
```python
eval(new_output_str + '.run()')
# Script ends
```

**Modified:**
```python
# Generate random values
field_values = {...}

# Add custom metadata BEFORE applying
add_custom_metadata(DOMAIN, fourfour, USERNAME, PASSWORD, field_values)

# Then apply revision
eval(new_output_str + '.run()')
```

### 3. Configuration Section
Added constants at top of file:
- `DOMAIN`: Socrata domain for API calls
- `USERNAME`: Authentication username
- `PASSWORD`: Authentication password

These were previously in `configure_connections.py`.

### 4. Enhanced Output
**Original:**
```json
{
  "dataset_draft_link": "https://..."
}
```

**Modified:**
```json
{
  "dataset_draft_link": "https://...",
  "fourfour": "abc1-2def",
  "custom_fields": {
    "field_a": "Xy3kL9",
    "field_b": "mN4pQ2",
    "field_c": "rT8vW1"
  }
}
```

## How It Works

### 1. Download from Snowflake
Downloads pandas DataFrame from Snowflake table (same as original).

### 2. Create Dataset
Uses socrata-py to create dataset with DataFrame (same as original).

### 3. Standardize Columns
- Adds `data_loaded_at` column
- Lowercases all column names
- Standardizes date columns
- Uses eval() pattern to build operation chain (same as original)

### 4. Add Custom Metadata (NEW)
Before applying revision:
- Generates random 6-character values for three test fields
- Calls Publishing API to add custom metadata
- Updates both display structure and persistence layer

### 5. Apply Revision
Executes the built operation chain using eval() (same as original).

### 6. Save Output
Saves dataset information including custom field values.

## Why This Approach

### Timing is Critical
Custom metadata must be added BEFORE applying the revision because:
1. Publishing API `/api/publishing/v1/revision/{fourfour}/0` is only available for draft revisions
2. After `output.run()` is called, the revision structure changes
3. Updating metadata post-apply requires different API calls

### Dual Storage Required
Custom metadata needs both:
- `metadata.metadata.custom_fields`: For UI display in "About this Dataset"
- `metadata.inputs` array with `qualifier="_custom_test"`: For backend persistence

If only one is updated, metadata may not display correctly or may be lost.

### Root-Level Payload
Publishing API requires:
```python
{
  "metadata": {...},
  "attachments": []
}
```

**Not:**
```python
{
  "resource": {
    "metadata": {...}
  }
}
```

This is what the UI sends and what the API expects.

## Configuration

Edit these variables at the top of the script:
```python
DOMAIN = "data.staff.sf.gov"
USERNAME = "your_username"
PASSWORD = "your_password"
```

Also implement:
- `download_pandas_table()`: Your Snowflake connection logic
- `connect_to_socrata()`: Your Socrata connection logic

## Usage

```bash
python3 create_new_dataset_with_metadata.py <table_name> <schema> <dataset_name>
```

Example:
```bash
python3 create_new_dataset_with_metadata.py MY_TABLE PUBLIC "My Dataset Name"
```

## Output

Creates `outputs.json` with:
- `dataset_draft_link`: Link to created dataset
- `fourfour`: Dataset 4x4 ID
- `custom_fields`: Dictionary of generated metadata values (or null if failed)

## Notes

- Follows customer's eval() pattern for building operation chains
- Maintains backward compatibility with original script structure
- Custom metadata addition is isolated in separate function
- Script continues if metadata addition fails (with warning)
