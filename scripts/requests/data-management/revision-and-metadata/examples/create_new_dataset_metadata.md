# Create New Dataset with Metadata

## Overview

Creates a new dataset on a Socrata domain using the socrata-py library and adds custom metadata fields before finalizing the dataset.

## How It Works

### 1. Dataset Creation
- Uses socrata-py to create a new dataset with minimal CSV data
- Creates a draft revision (not published)

### 2. Metadata Update
- Fetches the draft revision from the Publishing API
- Updates custom metadata in two locations:
  - `metadata.metadata.custom_fields`: For UI display
  - `metadata.inputs` array: For backend persistence
- Uses PUT request to `/api/publishing/v1/revision/{fourfour}/0`

### 3. Revision Application
- Applies the revision using socrata-py's `output.run()`
- Finalizes the dataset with custom metadata included

### 4. Verification
- Verifies custom metadata was persisted correctly
- Outputs dataset information to `outputs.json`

## Why This Approach

### Publishing API Payload Format
The Publishing API requires a specific payload structure:
```json
{
  "metadata": {...},
  "attachments": []
}
```

**Not** wrapped in a `resource` object (common mistake).

### Dual Metadata Storage
Custom metadata must be stored in two places:
1. **custom_fields**: Displayed in the UI "About this Dataset" section
2. **inputs array**: Backend persistence with qualifier `_custom_test`

Both are required for metadata to persist correctly.

### Timing
Metadata must be updated **before** applying the revision. Once applied, the revision structure changes and direct metadata updates become more complex.

## Configuration

Edit these variables at the top of the script:
- `DOMAIN`: Socrata domain
- `USERNAME`: Authentication username
- `PASSWORD`: Authentication password
- `DATASET_DESCRIPTION`: Dataset description text

## Output

Creates `outputs.json` with:
- `dataset_draft_link`: Link to the created dataset
- `fourfour`: Dataset 4x4 ID
- `revision_id`: Revision ID

## Usage

```bash
python3 create_new_dataset_metadata.py
```

Each run creates a new dataset with randomly generated custom metadata values.
