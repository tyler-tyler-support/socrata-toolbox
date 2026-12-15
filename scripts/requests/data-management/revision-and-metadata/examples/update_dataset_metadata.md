# Update Dataset Metadata

## Overview

Creates a new draft with updated custom metadata for an existing published dataset. Does not modify the published dataset directly.

## How It Works

### 1. Draft Creation
- Uses `copySchema` method to create a working copy of the published dataset
- Returns existing draft if one already exists (Socrata behavior)
- Creates new draft with ID different from published dataset

### 2. Metadata Update
- Updates draft metadata directly via Views API
- Uses PUT request to `/api/views/{draft_fourfour}.json`
- Updates only the `metadata.custom_fields` structure

### 3. Verification
- Verifies custom metadata was persisted in draft
- Outputs draft information to `update_output.json`

## Why This Approach

### CopySchema Method
The `copySchema` endpoint:
- Creates a working copy of a published dataset
- Preserves schema, columns, and data
- Returns existing working copy if one exists
- Does not create multiple drafts for same dataset

### Views API for Drafts
For draft datasets (unpublished), the Views API is simpler than the Publishing API:
- Direct metadata updates via PUT
- No need to manage revision sequences
- Immediate persistence

### Publishing API Limitation
The Publishing API `/api/publishing/v1/revision/{fourfour}/0` endpoint:
- Only works for datasets with active revision workflow
- May not exist for newly created drafts via copySchema
- Views API is more reliable for draft metadata updates

## Configuration

Edit these variables at the top of the script:
- `DOMAIN`: Socrata domain
- `USERNAME`: Authentication username
- `PASSWORD`: Authentication password
- `DATASET_FOURFOUR`: Published dataset 4x4 ID to create draft from

## Output

Creates `update_output.json` with:
- `published_dataset`: Original published dataset 4x4 ID
- `published_dataset_link`: Link to published dataset
- `draft_fourfour`: Draft dataset 4x4 ID
- `draft_link`: Link to draft dataset
- `created_at`: Timestamp of draft creation
- `custom_fields`: Updated metadata values

## Usage

```bash
python3 update_dataset_metadata.py
```

Each run updates the existing draft (or creates new one if none exists) with new random metadata values.

## Notes

- Draft must be manually published through UI or separate API call
- Running multiple times updates the same draft (copySchema returns existing draft)
- To create a fresh draft, delete the existing one first
