from socrata import http
import sys
from datetime import datetime
from dateutil import tz
from configure_connections import *

#PARAMETERS
#snow_table_name - schema and table name of production table to upload, e.g. pol.fct_pol_0015_public__hate_crimes
#socrata_dataset_id - 4x4 id of dataset to be updated
#upsert - indicating if the job is an upsert job. default is replace
#check_for_update - specify "check_for_update" if the script should compare row counts before publishing


def publish_table(snow_table_name, socrata_dataset_id, upsert, check_for_update):
	
	#connect to Snowflake

	snow_con, snow_cur = connect_to_snowflake()

	#throw error if Snowflake table is empty

	snow_row_count = snow_cur.execute('select count(*) from ' + snow_table_name).fetch_pandas_all().iat[0, 0]
	if snow_row_count == 0:
		
		raise Exception('snowflake table ' + snow_table_name + ' is empty') 

	#connect to Socrata

	socrata, socrata_auth = connect_to_socrata()

	#if check_for_update specified, compare row counts of Snowflake table and Socrata dataset
	#if the row counts are the same, the dataset does not need to be updated, and the function quits early

	if check_for_update:

		print('comparing row counts')

		socrata_row_count_response = http.get('https://data.staff.sf.gov/resource/' + socrata_dataset_id + '.json?$select=count(*)', socrata_auth)[0]
		socrata_row_count = int(socrata_row_count_response[list(socrata_row_count_response.keys())[0]])

		if snow_row_count == socrata_row_count:

			print('no updates to be published')

			return

	#call publish sub-function depending on if job is upsert or replace

	if upsert:

		#push delete revision

		try:
			snow_row_count_deleted = snow_cur.execute('select count(*) from ' + snow_table_name + '__deleted').fetch_pandas_all().iat[0, 0]
			if snow_row_count_deleted > 0:
				publish_to_socrata(snow_cur, snow_table_name + '__deleted', socrata, socrata_dataset_id, 'delete')
				
		except snowflake.connector.errors.ProgrammingError:
			print('no deleted table found')
			pass

		#push update revision

		snow_row_count_updated = snow_cur.execute('select count(*) from ' + snow_table_name + '__updated').fetch_pandas_all().iat[0, 0]

		if snow_row_count_updated == 0:
			print('no updates to be published')
		else:
			publish_to_socrata(snow_cur, snow_table_name + '__updated', socrata, socrata_dataset_id, 'update')

	else:

		publish_to_socrata(snow_cur, snow_table_name, socrata, socrata_dataset_id, 'replace')

	snow_con.close()

	return


def publish_to_socrata(snow_cur, snow_table_name, socrata, socrata_dataset_id, socrata_upload_method):

	timezone_pst = tz.gettz('US/Pacific')
	upload_start_time = datetime.now(tz=timezone_pst).isoformat()

	#store Snowflake table as pandas DataFrame

	print('downloading table ' + snow_table_name)
	
	snow_dataset_df = snow_cur.execute('select * from ' + snow_table_name).fetch_pandas_all()
	snow_row_count = len(snow_dataset_df.index)

	# remove timestamp_invalid columns

	snow_dataset_df.drop(list(snow_dataset_df.filter(regex = '__TIMESTAMP_INVALID')), axis = 1, inplace = True)

	if socrata_upload_method == 'delete':
		print('deleting ' + str(snow_row_count) + ' rows')
	else:
		print('publishing ' + str(snow_row_count) + ' rows')

	#create different revision based on upload method

	view = socrata.views.lookup(socrata_dataset_id)

	if socrata_upload_method == 'update':
		revision = view.revisions.create_update_revision(permission=None)
	elif socrata_upload_method == 'delete':
		revision = view.revisions.create_delete_revision(permission=None)
	else:
		revision = view.revisions.create_replace_revision(permission=None)

	#upload Snowflake dataframe to revision

	upload = revision.create_upload(snow_table_name.replace('.', '_'))
	source = upload.df(snow_dataset_df)

	output = source.get_latest_input_schema().get_latest_output_schema()
	output = output.run()
	output = output.wait_for_finish()

	print('checking for errors')

	try:

		assert output.attributes['error_count'] == 0

	except AssertionError:

		f = open('socrata_upload_errors.csv', 'a', encoding= 'utf-8')
		errors = output.schema_errors_csv()
		error_string = ''

		for line in errors.iter_lines():
			print(line)
			error_string += line.decode('utf-8')
			f.write(line.decode('utf-8') + '\n')

		f.close()
		print('errors written to wd/socrata_upload_errors.csv')

		log_publish_activity(snow_cur, snow_table_name, socrata_dataset_id, socrata_upload_method, 'ERROR', error_string, upload_start_time)

		raise

	try:

		job = revision.apply()
		job = job.wait_for_finish()

	except UnexpectedResponseException as e:

		# exit without error if revision is currently in progress

		error_message = e.response.json().get("message", "")

		if e.response.status_code == 409 and "there are other revisions currently being applied" in error_message:
			print(error_message)
		else:
			raise

	if socrata_upload_method == 'replace':
		print('dataset ' + socrata_dataset_id + ' refreshed successfully')
	else:
		print('dataset ' + socrata_dataset_id + ' updated successfully')


	log_publish_activity(snow_cur, snow_table_name, socrata_dataset_id, socrata_upload_method, str(snow_row_count), '', upload_start_time)


def log_publish_activity(snow_cur, snow_table_name, socrata_dataset_id, socrata_upload_method, rows_written, errors, upload_start_time):

	values = "','".join([snow_table_name, socrata_dataset_id, socrata_upload_method, rows_written, errors, upload_start_time])
	snow_cur.execute("INSERT INTO ANALYTICS.MONITORING.LOGS_SOCRATA_WRITES SELECT '" + values + "', current_timestamp()")


def main():

	args = sys.argv[1:]

	snow_table_name = 'marts.' + args[0]
	socrata_dataset_id = args[1]

	upsert = 'upsert' in args
	check_for_update = 'check_for_update' in args

	publish_table(snow_table_name, socrata_dataset_id, upsert, check_for_update)


main()