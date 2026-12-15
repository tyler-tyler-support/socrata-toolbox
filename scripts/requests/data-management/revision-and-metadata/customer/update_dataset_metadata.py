#!/usr/bin/env python3

"""
Update Dataset with Data and Metadata (Customer Pattern)

Updates an existing dataset with fresh data from Snowflake and updated custom metadata.
Uses socrata-py's create_update_revision to update both data and metadata together.

Follows the customer's existing pattern: download from Snowflake, standardize columns,
update dataset, and apply revision.
"""

import sys
import json
from datetime import datetime

# =============================================================================
# CONFIGURATION
# =============================================================================

# Socrata domain
DOMAIN = "data.staff.sf.gov"

# Authentication credentials
USERNAME = "your_username"
PASSWORD = "your_password"


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def download_pandas_table(snow_table_name, snow_schema):
	"""
	Download pandas dataframe from Snowflake.

	Replace this with your Snowflake connection logic.
	"""
	# Placeholder - implement your Snowflake connection logic here
	raise NotImplementedError("Implement Snowflake download logic")


def connect_to_socrata():
	"""
	Connect to Socrata and return (socrata, socrata_auth).

	Replace this with your connection logic.
	"""
	# Placeholder - implement your Socrata connection logic here
	raise NotImplementedError("Implement Socrata connection logic")


def extract_metadata_from_dataframe(df):
	"""
	Extract metadata values from Snowflake DataFrame.

	This example calculates statistics, but you can customize to:
	- Extract column metadata
	- Pull from specific metadata columns
	- Calculate business metrics
	- Get data quality indicators

	Args:
		df: Pandas DataFrame from Snowflake

	Returns:
		dict: Metadata values for custom fields
	"""
	# Example: Calculate row count and date range
	row_count = len(df)

	# Extract date range if date column exists
	date_columns = df.select_dtypes(include=['datetime64']).columns
	if len(date_columns) > 0:
		first_date = df[date_columns[0]].min().strftime('%Y-%m-%d')
		last_date = df[date_columns[0]].max().strftime('%Y-%m-%d')
		date_range = f"{first_date} to {last_date}"
	else:
		date_range = "N/A"

	# Example metadata values
	# Customize this based on your business needs
	return {
		'field_a': f"Rows: {row_count}",
		'field_b': f"Date Range: {date_range}",
		'field_c': f"Updated: {datetime.now().strftime('%Y-%m-%d')}"
	}


# =============================================================================
# DATASET UPDATE
# =============================================================================

def update_dataset(fourfour, snow_table_name, snow_schema):
	"""
	Update existing dataset with fresh data from Snowflake and updated custom metadata.

	Args:
		fourfour: The dataset 4x4 ID to update
		snow_table_name: Snowflake table name
		snow_schema: Snowflake schema name

	Returns:
		Tuple of (revision, output, field_values)
	"""
	# -------------------------------------------------------------------------
	# Step 1: Download data from Snowflake
	# -------------------------------------------------------------------------
	snow_dataset_df = download_pandas_table(snow_table_name, snow_schema)

	# -------------------------------------------------------------------------
	# Step 2: Extract metadata values from DataFrame
	# -------------------------------------------------------------------------
	field_values = extract_metadata_from_dataframe(snow_dataset_df)

	# -------------------------------------------------------------------------
	# Step 3: Connect to Socrata
	# -------------------------------------------------------------------------
	socrata, socrata_auth = connect_to_socrata()

	# -------------------------------------------------------------------------
	# Step 4: Create update revision with metadata
	# Uses socrata-py's create_update_revision to include custom metadata
	# -------------------------------------------------------------------------
	view = socrata.views.lookup(fourfour)

	# Create update revision with custom metadata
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

	# -------------------------------------------------------------------------
	# Step 5: Upload data using socrata-py
	# This replaces the dataset data with fresh Snowflake data
	# -------------------------------------------------------------------------
	upload = revision.create_upload('Snowflake Data Update')

	# Use DataFrame directly (socrata-py handles conversion)
	source = upload.df(snow_dataset_df)

	input_schema = source.get_latest_input_schema()
	output = input_schema.get_latest_output_schema()
	output = output.wait_for_finish()

	# -------------------------------------------------------------------------
	# Step 6: Standardize dataset using eval pattern (same as create script)
	# -------------------------------------------------------------------------

	new_output_str = 'output'

	# Add data_loaded_at column
	new_output_str += '.add_column("data_loaded_at", "data_loaded_at", "to_floating_timestamp(source_created_at(), \\"US/Pacific\\")", "Timestamp the data was uploaded to the open data portal.")'
	new_output_str += '.change_column_metadata("data_loaded_at", "format").to({"view": "date_ymd_time"})'

	# Format all columns (lowercase, standardize dates)
	existing_field_names = [c['field_name'] for c in output.attributes['output_columns']]
	new_output_str_add_to_end = ''

	for c in output.attributes['output_columns']:
		display_name = c['display_name']
		field_name = c['field_name']
		standardized_column_name = display_name.lower().strip()

		column_type = snow_dataset_df.dtypes[display_name]
		socrata_column_type = c['transform']['output_soql_type']

		column_output_str = ''

		if display_name != standardized_column_name:
			column_output_str += '.change_column_metadata("' + field_name + '", "display_name").to("' + standardized_column_name + '")'

		if field_name != standardized_column_name:
			column_output_str += '.change_column_metadata("' + field_name + '", "field_name").to("' + standardized_column_name + '")'

		# Standardize date columns
		if column_type == 'datetime64[ns, America/Los_Angeles]' or socrata_column_type == 'calendar_date':
			column_output_str += '.change_column_transform("' + standardized_column_name + '").to("to_floating_timestamp(`' + standardized_column_name + '`)")'
			column_output_str += '.change_column_metadata("' + standardized_column_name + '", "format").to({"view": "date_ymd_time"})'

		# Avoid column rename conflicts
		if standardized_column_name in existing_field_names and field_name != standardized_column_name:
			new_output_str_add_to_end += column_output_str
		else:
			new_output_str += column_output_str

	new_output_str = new_output_str + new_output_str_add_to_end

	print(new_output_str)

	# -------------------------------------------------------------------------
	# Step 7: Apply revision using eval pattern
	# -------------------------------------------------------------------------
	eval(new_output_str + '.run()')

	return revision, output, field_values


# =============================================================================
# MAIN EXECUTION
# =============================================================================

def main():
	"""
	Update dataset with fresh data and metadata from Snowflake.

	Usage:
		python3 update_dataset_metadata.py <dataset_fourfour> <table_name> <schema>

	Example:
		python3 update_dataset_metadata.py abc1-2def MY_TABLE PUBLIC
	"""
	args = sys.argv[1:]

	fourfour = args[0]
	snow_table_name = args[1]
	snow_schema = args[2]

	revision, output, field_values = update_dataset(
		fourfour, snow_table_name, snow_schema
	)

	# Save output
	output_dict = {'dataset_link': 'https://' + DOMAIN + '/d/' + fourfour}

	with open('outputs.json', 'w') as output_file:
		json.dump(output_dict, output_file)


main()
