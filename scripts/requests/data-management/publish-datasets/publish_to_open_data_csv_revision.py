#!/usr/bin/env python3
"""
Publish CSV to Open Data Portal via the Socrata Publisher (revision) API.

Combines:
- The staged revision/upload/apply workflow from publish_to_open_data.py
  (create revision -> upload -> run output schema -> check errors -> apply -> wait)
- A CSV file as the data source, in place of a Snowflake table
- Cookie authentication and the domain/dataset from publish_to_open_data_updated.py

Usage:
    python3 publish_to_open_data_csv_revision.py [upsert] [check_for_update]
"""

import os
import sys
import csv
import importlib.util
from datetime import datetime

from requests.auth import AuthBase

from socrata import Socrata
from socrata.authorization import Authorization
from socrata.http import get as socrata_get, UnexpectedResponseException

csv.field_size_limit(sys.maxsize)

# Import the browser cookie authentication module (same as publish_to_open_data_updated.py)
spec = importlib.util.spec_from_file_location(
    "auth_script",
    os.path.join(os.path.dirname(__file__), "..", "remove-roles", "auth-script.py")
)
auth_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(auth_module)
SocrataAuth = auth_module.SocrataAuth


# CONFIGURATION
DOMAIN = "tyler-edp.demo.socrata.com"
DATASET_ID = "a43z-7evg"
CSV_FILE = "geometry_multipolygon_1_row_550k_wkt.csv"

ERROR_LOG_FILE = os.path.join(os.path.dirname(__file__), "socrata_upload_errors.csv")
ACTIVITY_LOG_FILE = os.path.join(os.path.dirname(__file__), "socrata_publish_log.csv")


class CookieAuthBase(AuthBase):
    """requests auth hook that attaches a browser session cookie + CSRF token
    instead of HTTP Basic auth."""

    def __init__(self, cookie_string, csrf_token):
        self.cookie_string = cookie_string
        self.csrf_token = csrf_token

    def __call__(self, request):
        request.headers["Cookie"] = self.cookie_string
        if self.csrf_token:
            request.headers["X-CSRF-Token"] = self.csrf_token
        return request


class CookieAuthorization(Authorization):
    """socrata-py Authorization that uses browser cookies instead of a
    username/password pair. Duck-types the same interface (.domain, .basic,
    .verify, .request_id_prefix()) that socrata.http expects."""

    def __init__(self, domain, cookie_string, csrf_token, request_id_prefix=""):
        self.domain = domain
        self.proto = "https://"
        self.verify = True
        self._request_id_prefix = request_id_prefix
        self.basic = CookieAuthBase(cookie_string, csrf_token)


def connect_to_socrata(domain):
    print("Getting authentication from browser...")
    browser_auth = SocrataAuth(domain, verbose=True)
    cookie_string = browser_auth.get_cookies()
    csrf_token = browser_auth.get_csrf_token()

    if not cookie_string:
        raise Exception("No cookies found - please log in to the domain in your browser")

    print()

    auth = CookieAuthorization(domain, cookie_string, csrf_token)
    return Socrata(auth), auth


def csv_row_count(csv_file_path):
    with open(csv_file_path, "r", encoding="utf-8") as f:
        return sum(1 for _ in csv.reader(f)) - 1  # exclude header


def publish_csv(csv_file_path, socrata_dataset_id, domain, upsert, check_for_update):
    #throw error if CSV is empty

    row_count = csv_row_count(csv_file_path)
    if row_count <= 0:
        raise Exception(f"CSV file {csv_file_path} is empty")

    #connect to Socrata

    socrata, auth = connect_to_socrata(domain)

    #if check_for_update specified, compare row counts of CSV and Socrata dataset
    #if the row counts are the same, the dataset does not need to be updated, and the function quits early

    if check_for_update:

        print("comparing row counts")

        socrata_row_count_response = socrata_get(
            f"https://{domain}/resource/{socrata_dataset_id}.json?$select=count(*)",
            auth
        )[0]
        socrata_row_count = int(socrata_row_count_response[list(socrata_row_count_response.keys())[0]])

        if row_count == socrata_row_count:

            print("no updates to be published")

            return

    #call publish sub-function depending on if job is upsert or replace

    if upsert:
        publish_to_socrata(csv_file_path, row_count, socrata, socrata_dataset_id, "update")
    else:
        publish_to_socrata(csv_file_path, row_count, socrata, socrata_dataset_id, "replace")


def publish_to_socrata(csv_file_path, row_count, socrata, socrata_dataset_id, socrata_upload_method):

    upload_start_time = datetime.now().isoformat()
    source_name = os.path.basename(csv_file_path).replace(".", "_")

    print(f"publishing {row_count} rows")

    #create different revision based on upload method

    view = socrata.views.lookup(socrata_dataset_id)

    if socrata_upload_method == "update":
        revision = view.revisions.create_update_revision(permission=None)
    else:
        revision = view.revisions.create_replace_revision(permission=None)

    #upload CSV file to revision

    upload = revision.create_upload(source_name)
    with open(csv_file_path, "rb") as f:
        source = upload.csv(f)

    output = source.get_latest_input_schema().get_latest_output_schema()
    output = output.run()
    output = output.wait_for_finish()

    print("checking for errors")

    try:

        assert output.attributes["error_count"] == 0

    except AssertionError:

        f = open(ERROR_LOG_FILE, "a", encoding="utf-8")
        errors = output.schema_errors_csv()
        error_string = ""

        for line in errors.iter_lines():
            print(line)
            error_string += line.decode("utf-8")
            f.write(line.decode("utf-8") + "\n")

        f.close()
        print(f"errors written to {ERROR_LOG_FILE}")

        log_publish_activity(source_name, socrata_dataset_id, socrata_upload_method, "ERROR", error_string, upload_start_time)

        raise

    try:

        job = revision.apply()
        job = job.wait_for_finish()

    except UnexpectedResponseException as e:

        # exit without error if revision is currently in progress

        error_message = e.body.get("message", "") if isinstance(e.body, dict) else str(e.body)

        if e.status == 409 and "there are other revisions currently being applied" in error_message:
            print(error_message)
        else:
            raise

    if socrata_upload_method == "replace":
        print(f"dataset {socrata_dataset_id} refreshed successfully")
    else:
        print(f"dataset {socrata_dataset_id} updated successfully")

    log_publish_activity(source_name, socrata_dataset_id, socrata_upload_method, str(row_count), "", upload_start_time)


def log_publish_activity(source_name, socrata_dataset_id, socrata_upload_method, rows_written, errors, upload_start_time):
    file_exists = os.path.exists(ACTIVITY_LOG_FILE)

    with open(ACTIVITY_LOG_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["source", "dataset_id", "upload_method", "rows_written", "errors", "upload_start_time", "logged_at"])
        writer.writerow([source_name, socrata_dataset_id, socrata_upload_method, rows_written, errors, upload_start_time, datetime.now().isoformat()])


def main():

    args = sys.argv[1:]

    upsert = "upsert" in args
    check_for_update = "check_for_update" in args

    csv_file = os.path.join(os.path.dirname(__file__), CSV_FILE)

    print("Publishing to Open Data Portal (revision workflow)")
    print("=" * 70)
    print(f"Domain: {DOMAIN}")
    print(f"Dataset: {DATASET_ID}")
    print(f"Source: {CSV_FILE}")
    print(f"Mode: {'upsert' if upsert else 'replace'}{' + check_for_update' if check_for_update else ''}")
    print("=" * 70)
    print()

    try:
        publish_csv(csv_file, DATASET_ID, DOMAIN, upsert, check_for_update)
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        print(f"\nError: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
