# Customer Pattern Scripts

Scripts adapted from the customer's existing workflow pattern, modified to include custom metadata functionality.

## Scripts

### create_new_dataset_with_metadata.py
Creates a new dataset from Snowflake data with custom metadata fields. Follows the customer's existing pattern using eval() for building operation chains.

**Documentation:** [create_new_dataset_with_metadata.md](create_new_dataset_with_metadata.md)

**Usage:**
```bash
python3 create_new_dataset_with_metadata.py <table_name> <schema> <dataset_name>
```

### update_dataset_metadata.py
Updates an existing dataset with fresh Snowflake data AND updated custom metadata. Uses socrata-py's `create_update_revision` to update both together.

**Documentation:** [update_dataset_metadata.md](update_dataset_metadata.md)

**Usage:**
```bash
python3 update_dataset_metadata.py <dataset_fourfour> <table_name> <schema>
```

**Note:** This updates the existing dataset directly (not a draft). Both data and metadata are updated together.

## Key Differences from Examples Folder

### Customer Pattern Characteristics

1. **Snowflake Integration**
   - Downloads data from Snowflake before creating/updating datasets
   - Extracts metadata values from actual data
   - Uses pandas DataFrames

2. **Eval Pattern**
   - Builds operation chain as string: `'output.add_column(...).change_column_metadata(...)'`
   - Executes with `eval(new_output_str + '.run()')`
   - Allows dynamic column transformations

3. **Column Standardization**
   - Lowercases all column names
   - Adds `data_loaded_at` timestamp column
   - Standardizes date formats
   - Handles column rename conflicts

4. **External Dependencies**
   - Requires `configure_connections.py` for Socrata connection
   - Requires `download_pandas_table.py` for Snowflake connection
   - Customer-specific connection logic

### Metadata Integration Points

#### In Create Script
Custom metadata is added **between** building the operation chain and executing it:
```python
# Build operation chain
new_output_str = 'output.add_column(...).change_column_metadata(...)'

# ADD CUSTOM METADATA (new step)
add_custom_metadata(DOMAIN, fourfour, USERNAME, PASSWORD, field_values)

# Execute operation chain
eval(new_output_str + '.run()')
```

#### In Update Script
Metadata is extracted from Snowflake data before updating the draft:
```python
# Download from Snowflake
snow_dataset_df = download_pandas_table(snow_table_name, snow_schema)

# Extract metadata from data
field_values = extract_metadata_from_dataframe(snow_dataset_df)

# Create draft and update metadata
update_dataset_metadata(...)
```

## Configuration Required

Both scripts need:

### 1. Socrata Configuration
```python
DOMAIN = "data.staff.sf.gov"
USERNAME = "your_username"
PASSWORD = "your_password"
```

### 2. Connection Functions
Implement these placeholder functions with your actual connection logic:

```python
def download_pandas_table(snow_table_name, snow_schema):
    # Your Snowflake connection code
    pass

def connect_to_socrata():
    # Your Socrata connection code
    # Return (socrata, socrata_auth)
    pass
```

### 3. Metadata Extraction (Update Script)
Customize `extract_metadata_from_dataframe()` to extract the metadata values you need from your Snowflake data.

## Comparison with Examples Folder

| Feature | Customer Pattern | Examples Pattern |
|---------|------------------|------------------|
| Data Source | Snowflake | Minimal CSV |
| Connection | External modules | Direct auth in script |
| Column Processing | Full standardization | Minimal |
| Operation Chain | Eval pattern | Direct method calls |
| Metadata Values | From Snowflake data | Random generation |
| Use Case | Production workflows | Simple demonstrations |

## When to Use Which

### Use Customer Pattern When:
- Integrating with existing customer workflows
- Need Snowflake data integration
- Require column standardization
- Need dynamic column transformations
- Want metadata from actual data

### Use Examples Pattern When:
- Learning the API
- Prototyping
- No Snowflake dependency
- Simple use cases
- Self-contained scripts

## Requirements

```bash
pip3 install socrata-py requests pandas snowflake-connector-python
```

Plus your organization's connection modules:
- `configure_connections.py`
- `download_pandas_table.py`

## Output Files

Both scripts create `outputs.json` with dataset/draft information and custom field values.
