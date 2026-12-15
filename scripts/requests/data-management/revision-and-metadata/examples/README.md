# Socrata Custom Metadata Examples

This folder contains example scripts for working with custom metadata on Socrata datasets.

## Scripts

### create_new_dataset_metadata.py
Creates a new dataset with custom metadata fields using socrata-py and the Publishing API.

**Documentation:** [create_new_dataset_metadata.md](create_new_dataset_metadata.md)

**Usage:**
```bash
python3 create_new_dataset_metadata.py
```

### update_dataset_metadata.py
Creates a draft with updated custom metadata for an existing published dataset. Uses copySchema workflow for metadata-only updates.

**Documentation:** [update_dataset_metadata.md](update_dataset_metadata.md)

**Usage:**
```bash
python3 update_dataset_metadata.py
```

### update_dataset_with_data_metadata.py
Updates an existing dataset with fresh data AND updated custom metadata. Uses socrata-py's `create_update_revision` to update both together.

**Documentation:** [update_dataset_with_data_metadata.md](update_dataset_with_data_metadata.md)

**Usage:**
```bash
python3 update_dataset_with_data_metadata.py
```

**Note:** This updates the existing dataset directly (not a draft). Both data and metadata are updated together.

## Configuration

Both scripts require configuration at the top of each file:
- `DOMAIN`: Socrata domain (e.g., "example.demo.socrata.com")
- `USERNAME`: Authentication username
- `PASSWORD`: Authentication password

## When to Use Which Update Script

### update_dataset_metadata.py (Metadata Only)
Use when:
- Only updating metadata (no data changes)
- Want to review changes in draft before applying
- Need working copy workflow
- Simpler metadata-only updates

### update_dataset_with_data_metadata.py (Data + Metadata)
Use when:
- Updating dataset with fresh data
- Want metadata to reflect current data
- Need automated data refresh workflow
- Data and metadata should update together

## Output Files

- `outputs.json`: Created by create script with dataset information
- `update_output.json`: Created by update_dataset_metadata.py with draft information
- `update_with_data_output.json`: Created by update_dataset_with_data_metadata.py with update information

## Requirements

```bash
pip3 install socrata-py requests
```
