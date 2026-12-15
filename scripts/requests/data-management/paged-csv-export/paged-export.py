#!/usr/bin/env python3

import csv
import os
import sys
import time
from typing import Any, Dict, Iterable, List, Optional

import requests


ENDPOINT = "https://data.cityofnewyork.us/api/v3/views/nc67-uf89/query.json"
OUTPUT_CSV = "nc67-uf89.csv"

# Tune this based on performance and timeout behavior.
PAGE_SIZE = 50_000

ORDERING_SPECIFIER = "no_preserve"
FALLBACK_ORDERING_SPECIFIER = "discard"

APP_TOKEN = os.getenv("SOCRATA_APP_TOKEN")

# Optional basic auth. Use only if needed for your environment.
USERNAME = os.getenv("SOCRATA_USERNAME")
PASSWORD = os.getenv("SOCRATA_PASSWORD")


def soql_string(value: str) -> str:
    """Escape a Python string for a single-quoted SoQL literal."""
    return "'" + value.replace("'", "''") + "'"


def build_query(last_id: Optional[str]) -> str:
    if last_id is None:
        return f"SELECT :*, * ORDER BY :id LIMIT {PAGE_SIZE}"

    return (
        "SELECT :*, * "
        f"WHERE :id > {soql_string(last_id)} "
        f"ORDER BY :id "
        f"LIMIT {PAGE_SIZE}"
    )


def extract_rows(response_json: Any) -> List[Dict[str, Any]]:
    """
    Be tolerant of response shape.
    Most SODA query JSON responses are list-like, but this also handles wrappers.
    """
    if isinstance(response_json, list):
        return response_json

    if isinstance(response_json, dict):
        for key in ("data", "rows", "results"):
            value = response_json.get(key)
            if isinstance(value, list):
                return value

    raise ValueError(f"Unexpected response shape: {type(response_json).__name__}")


def post_query(query: str, ordering_specifier: str) -> List[Dict[str, Any]]:
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    if APP_TOKEN:
        headers["X-App-Token"] = APP_TOKEN

    payload = {
        "query": query,
        "orderingSpecifier": ordering_specifier,
        "includeSystem": True,
        "includeSynthetic": True,
        "timeout": 600,
    }

    auth = (USERNAME, PASSWORD) if USERNAME and PASSWORD else None

    response = requests.post(
        ENDPOINT,
        json=payload,
        headers=headers,
        auth=auth,
        timeout=650,
    )

    # If the internal value "no_preserve" is not accepted on a domain, retry
    # once with the "discard" value.
    if (
        response.status_code == 400
        and ordering_specifier == ORDERING_SPECIFIER
        and FALLBACK_ORDERING_SPECIFIER
    ):
        payload["orderingSpecifier"] = FALLBACK_ORDERING_SPECIFIER
        response = requests.post(
            ENDPOINT,
            json=payload,
            headers=headers,
            auth=auth,
            timeout=650,
        )

    try:
        response.raise_for_status()
    except requests.HTTPError:
        print("Request failed.")
        print("Status:", response.status_code)
        print("Body:", response.text[:4000])
        raise

    return extract_rows(response.json())


def normalize_value(value: Any) -> Any:
    """
    CSV-friendly conversion.
    Dicts/lists are serialized compactly so nested values do not break CSV output.
    """
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        import json

        return json.dumps(value, separators=(",", ":"), ensure_ascii=False)
    return value


def write_paged_csv() -> None:
    last_id: Optional[str] = None
    total_rows = 0
    writer: Optional[csv.DictWriter] = None
    output_file = None

    try:
        while True:
            query = build_query(last_id)
            rows = post_query(query, ORDERING_SPECIFIER)

            if not rows:
                break

            if ":id" not in rows[-1]:
                raise KeyError(
                    "The response did not include ':id'. "
                    "Confirm the query includes system columns with SELECT :*, *."
                )

            if writer is None:
                # Use first page keys as the CSV header.
                # SELECT :*, * should return a stable set of fields for the dataset.
                fieldnames = list(rows[0].keys())

                output_file = open(OUTPUT_CSV, "w", newline="", encoding="utf-8")
                writer = csv.DictWriter(
                    output_file,
                    fieldnames=fieldnames,
                    extrasaction="ignore",
                )
                writer.writeheader()

            for row in rows:
                writer.writerow({key: normalize_value(value) for key, value in row.items()})

            total_rows += len(rows)
            last_id = str(rows[-1][":id"])

            print(f"Wrote {total_rows:,} rows; last :id = {last_id}", flush=True)

            if len(rows) < PAGE_SIZE:
                break

            # Small pause to be polite to the API.
            time.sleep(0.1)

    finally:
        if output_file:
            output_file.close()

    print(f"Done. Wrote {total_rows:,} rows to {OUTPUT_CSV}")


if __name__ == "__main__":
    try:
        write_paged_csv()
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        sys.exit(130)