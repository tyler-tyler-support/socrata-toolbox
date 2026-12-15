#!/usr/bin/env python3

"""
Create New Dataset with Metadata (Customer Pattern)

Creates a new dataset using socrata-py with data from Snowflake,
standardizes columns, and adds custom metadata before applying the revision.

Follows the customer's pattern of using eval() to build and execute
output operations dynamically.
"""

import sys
import json
import random
import string
import requests

# =============================================================================
# CONFIGURATION
# =============================================================================

# Socrata domain for metadata API calls
DOMAIN = "data.staff.sf.gov"

# Authentication credentials
# These would normally come from configure_connections.py
USERNAME = "your_username"
PASSWORD = "your_password"


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def generate_random_string(length=6):
	"""Generate random alphanumeric string"""
	return ''.join(random.choices(string.ascii_letters + string.digits, k=length))


def download_pandas_table(snow_table_name, snow_schema):
	"""
	Download pandas dataframe from Snowflake.

	Replace this with your Snowflake connection logic.
	"""
	# Placeholder - implement your Snowflake download logic here
	raise NotImplementedError("Implement Snowflake download logic")


def connect_to_socrata():
	"""
	Connect to Socrata and return (socrata, socrata_auth).

	Replace this with your connection logic.
	"""
	# Placeholder - implement your Socrata connection logic here
	raise NotImplementedError("Implement Socrata connection logic")


# =============================================================================
# METADATA FUNCTIONS
# =============================================================================

def add_custom_metadata(domain, fourfour, username, password, field_values):
	"""
	Add custom metadata to draft revision before applying.

	Args:
		domain: Socrata domain
		fourfour: Dataset 4x4 ID
		username: Username for authentication
		password: Password for authentication
		field_values: Dict with keys 'field_a', 'field_b', 'field_c'

	Returns:
		bool: True if successful, False otherwise
	"""
	# Fetch current draft revision (sequence 0)
	revision_url = f"https://{domain}/api/publishing/v1/revision/{fourfour}/0"

	rev_response = requests.get(
		revision_url,
		auth=(username, password),
		timeout=30
	)

	if rev_response.status_code != 200:
		return False

	rev_data = rev_response.json()
	metadata = rev_data.get('resource', {}).get('metadata', {})

	# Initialize metadata structures
	if 'metadata' not in metadata:
		metadata['metadata'] = {}
	if 'custom_fields' not in metadata['metadata']:
		metadata['metadata']['custom_fields'] = {}
	if 'inputs' not in metadata:
		metadata['inputs'] = []

	# Add custom_fields structure (for display)
	metadata['metadata']['custom_fields']['Custom Test'] = {
		"Test Field A": field_values['field_a'],
		"Test Field B": field_values['field_b'],
		"Test Field C": field_values['field_c']
	}

	# Remove existing custom_test inputs
	metadata['inputs'] = [
		inp for inp in metadata['inputs']
		if inp.get('qualifier') != '_custom_test'
	]

	# Add to inputs array (for persistence)
	metadata['inputs'].extend([
		{
			"qualifier": "_custom_test",
			"field_name": "test_field_a",
			"value": field_values['field_a']
		},
		{
			"qualifier": "_custom_test",
			"field_name": "test_field_b",
			"value": field_values['field_b']
		},
		{
			"qualifier": "_custom_test",
			"field_name": "test_field_c",
			"value": field_values['field_c']
		}
	])

	# Build PUT payload (root-level metadata, not wrapped in resource)
	put_payload = {
		"metadata": metadata,
		"attachments": []
	}

	# Update draft revision
	update_response = requests.put(
		revision_url,
		auth=(username, password),
		json=put_payload,
		headers={'Content-Type': 'application/json'},
		timeout=30
	)

	if update_response.status_code in [200, 201, 202]:
		return True
	else:
		return False


# =============================================================================
# DATASET CREATION
# =============================================================================

def create_new_dataset(snow_table_name, snow_schema, dataset_name):

	# -------------------------------------------------------------------------
	# Step 1: Download pandas dataframe from Snowflake
	# -------------------------------------------------------------------------
	snow_dataset_df = download_pandas_table(snow_table_name, snow_schema)

	# -------------------------------------------------------------------------
	# Step 2: Connect to Socrata
	# -------------------------------------------------------------------------
	socrata, socrata_auth = connect_to_socrata()

	# -------------------------------------------------------------------------
	# Step 3: Create dataset with standard description
	# -------------------------------------------------------------------------
	dataset_description = "<strong>A. SUMMARY</strong>\n" + \
		"[What is this dataset?  What purpose does it serve? \n" + \
		" Are there relevant links to your department's website? \n" + \
		" Try to make this description understandable by the general public.]\n" + \
		"\n" + \
		"<strong>B. HOW THE DATASET IS CREATED</strong>\n" + \
		"[Describe the business process that generates this data.]\n" + \
		"\n" + \
		"<strong>C. UPDATE PROCESS</strong>\n" + \
		"[What is the process for updating this dataset and how often will it happen?]\n" + \
		"\n" + \
		"<strong>D. HOW TO USE THIS DATASET</strong>\n" + \
		"[Describe what an analyst should know about this dataset to use appropriately,\n" + \
		" e.g. what to watch out for, what to filter, etc.]\n" + \
		"\n" + \
		"<strong>E. RELATED DATASETS</strong>\n" + \
		"[Please list any closely related datasets here with hyperlinks to the datasets.\n" + \
		" See below for hyperlink formatting]\n" + \
		" \n" + \
		"...if internal...\n" + \
		"\n" + \
		"<strong>F. KNOWN USES (please add)</strong>\n" + \
		"[Who is using this dataset? what is the business process it is being used for?] \n" + \
		"[Please list them off using the unstructured list &lt;li&gt; html function]\n" + \
		" \n" + \
		" \n" + \
		"Hyperlink formatting:\n" + \
		"<u><a href=\"https://tinyurl.com/7fruttpx\">Whatever text you want</a></u>"

	(revision, output) = socrata.create(
		name = dataset_name,
		description = dataset_description
	).df(snow_dataset_df)

	fourfour = revision.attributes['fourfour']

	# -------------------------------------------------------------------------
	# Step 4: Standardize dataset using eval pattern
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
	# Step 5: Add custom metadata BEFORE applying revision
	# This is the key difference from the original customer script
	# -------------------------------------------------------------------------
	# Generate random values for custom fields
	field_values = {
		'field_a': generate_random_string(6),
		'field_b': generate_random_string(6),
		'field_c': generate_random_string(6)
	}

	metadata_success = add_custom_metadata(
		DOMAIN,
		fourfour,
		USERNAME,
		PASSWORD,
		field_values
	)

	# -------------------------------------------------------------------------
	# Step 6: Execute command string and apply revision
	# -------------------------------------------------------------------------
	eval(new_output_str + '.run()')

	# -------------------------------------------------------------------------
	# Step 7: Save output
	# -------------------------------------------------------------------------
	output_dict = {'dataset_draft_link': 'https://' + DOMAIN + '/d/' + fourfour}

	with open('outputs.json', 'w') as output_file:
		json.dump(output_dict, output_file)


# =============================================================================
# MAIN EXECUTION
# =============================================================================

def main():
	args = sys.argv[1:]

	snow_table_name = args[0]
	snow_schema = args[1]
	dataset_name = args[2]

	create_new_dataset(snow_table_name, snow_schema, dataset_name)


main()
