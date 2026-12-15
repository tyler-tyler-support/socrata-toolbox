import sys
import json
from configure_connections import *
from download_pandas_table import *

def create_new_dataset(snow_table_name, snow_schema, dataset_name):

	# download pandas dataframe from Snowflake

	snow_dataset_df = download_pandas_table(snow_table_name, snow_schema)

	# connect to Socrata

	socrata, socrata_auth = connect_to_socrata()

	# create dataset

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

	# standardize dataset

	new_output_str = 'output'

	# add data_loaded_at

	new_output_str += '.add_column("data_loaded_at", "data_loaded_at", "to_floating_timestamp(source_created_at(), \\"US/Pacific\\")", "Timestamp the data was uploaded to the open data portal.")'
	new_output_str += '.change_column_metadata("data_loaded_at", "format").to({"view": "date_ymd_time"})'
	
	# format all columns

	existing_field_names = [c['field_name'] for c in output.attributes['output_columns']]

	new_output_str_add_to_end = ''

	for c in output.attributes['output_columns']:

		# replacing display name and field name with all lowercase version of display name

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
	
		# standardizing date columns

		if column_type == 'datetime64[ns, America/Los_Angeles]' or socrata_column_type == 'calendar_date':
			column_output_str += '.change_column_transform("' + standardized_column_name + '").to("to_floating_timestamp(`' + standardized_column_name + '`)")'
			column_output_str += '.change_column_metadata("' + standardized_column_name + '", "format").to({"view": "date_ymd_time"})'

		# avoid column rename conflicts

		if standardized_column_name in existing_field_names and field_name != standardized_column_name:
			new_output_str_add_to_end += column_output_str
		else:
			new_output_str += column_output_str

	new_output_str = new_output_str + new_output_str_add_to_end

	print(new_output_str)

	# execute command str and apply revision
	
	eval(new_output_str + '.run()')

	output_dict = {'dataset_draft_link': 'https://data.staff.sf.gov/d/' + revision.attributes['fourfour']}

	with open('outputs.json', 'w') as output_file:
		json.dump(output_dict, output_file)


def main():

	args = sys.argv[1:]

	snow_table_name = args[0]
	snow_schema = args[1]
	dataset_name = args[2]

	create_new_dataset(snow_table_name, snow_schema, dataset_name)

main()