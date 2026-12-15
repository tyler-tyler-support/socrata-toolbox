#!/usr/bin/env python3
"""
Probe for a per-dataset aggregate vertex/complexity limit on a43z-7evg,
separate from the known per-geometry cap of 500,000 vertices.

Two experiments, run against the same dataset:
1. Append (update revision) - add one 100k-vertex row at a time and watch
   for a failure once the running total crosses multiples of 100k.
2. Replace (replace revision) - fully replace the dataset with a growing
   number of 100k-vertex rows, watching for the same thing.

Reuses the revision workflow (auth, connect, publish_to_socrata) from
publish_to_open_data_csv_revision.py instead of duplicating it.
"""

import os
import sys
import csv
import math
import importlib.util

STEP_VERTICES = 100_000
MAX_STEPS = 8  # up to 800k aggregate vertices per experiment

HERE = os.path.dirname(__file__)

spec = importlib.util.spec_from_file_location(
    "pub", os.path.join(HERE, "publish_to_open_data_csv_revision.py")
)
pub = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pub)

SCHEMA_COLUMNS = [
    "mapblklot", "blklot", "block_num", "lot_num", "from_address_num", "to_address_num",
    "street_name", "street_type", "odd_even", "in_asr_secured_roll", "pw_recorded_map",
    "zoning_code", "zoning_district", "date_rec_add", "date_rec_drop", "date_map_add",
    "date_map_drop", "date_map_alt", "project_id_add", "project_id_drop", "project_id_alt",
    "active", "shape", "centroid_latitude", "centroid_longitude", "supdist",
    "supervisor_district", "supdistpad", "numbertext", "supname", "analysis_neighborhood",
    "police_district", "police_company", "planning_district", "planning_district_number",
    "data_as_of", "data_loaded_at",
]


def build_circle_wkt(n_vertices, center_lon, center_lat, radius=0.03):
    ring = []
    for i in range(n_vertices - 1):
        angle = 2 * math.pi * i / (n_vertices - 1)
        lon = center_lon + radius * math.cos(angle)
        lat = center_lat + radius * math.sin(angle)
        ring.append(f"{lon:.7f} {lat:.7f}")
    ring.append(ring[0])
    return "MULTIPOLYGON (((" + ",".join(ring) + ")))"


def write_csv(path, row_specs):
    """row_specs: list of (label, n_vertices) tuples"""
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=SCHEMA_COLUMNS)
        writer.writeheader()
        for i, (label, n_vertices) in enumerate(row_specs):
            out = {c: "" for c in SCHEMA_COLUMNS}
            out["mapblklot"] = label
            out["shape"] = build_circle_wkt(
                n_vertices,
                center_lon=-122.30 + i * 0.10,
                center_lat=37.80,
            )
            writer.writerow(out)


def publish(csv_path, row_count, socrata, method):
    """Wraps pub.publish_to_socrata, returns (ok, detail)."""
    try:
        pub.publish_to_socrata(csv_path, row_count, socrata, pub.DATASET_ID, method)
        return True, None
    except Exception as e:
        return False, str(e)


def run_append_experiment(socrata):
    print("\n" + "=" * 70)
    print("EXPERIMENT 1: incremental APPEND (update revision)")
    print("=" * 70)

    baseline_path = os.path.join(HERE, "complexity_test_baseline.csv")
    write_csv(baseline_path, [("Baseline", STEP_VERTICES)])
    print(f"Resetting dataset via replace: 1 row x {STEP_VERTICES} vertices (baseline)")
    ok, detail = publish(baseline_path, 1, socrata, "replace")
    print(f"  -> {'OK' if ok else 'FAILED: ' + detail}")
    if not ok:
        return

    aggregate = STEP_VERTICES
    for step in range(2, MAX_STEPS + 1):
        step_path = os.path.join(HERE, f"complexity_test_append_{step}.csv")
        write_csv(step_path, [(f"Append-{step}", STEP_VERTICES)])
        aggregate += STEP_VERTICES
        print(f"\nAppending row {step} ({STEP_VERTICES} vertices) -> aggregate = {aggregate}")
        ok, detail = publish(step_path, 1, socrata, "update")
        print(f"  -> {'OK' if ok else 'FAILED: ' + detail}")
        if not ok:
            print(f"\n*** Append experiment: first failure at aggregate = {aggregate} "
                  f"({step} rows total) ***")
            return
        os.remove(step_path)

    print(f"\nAppend experiment: no failure up to aggregate = {aggregate} ({MAX_STEPS} rows)")


def run_replace_experiment(socrata):
    print("\n" + "=" * 70)
    print("EXPERIMENT 2: incremental full REPLACE")
    print("=" * 70)

    for num_rows in range(1, MAX_STEPS + 1):
        aggregate = num_rows * STEP_VERTICES
        specs = [(f"Replace-{i+1}", STEP_VERTICES) for i in range(num_rows)]
        step_path = os.path.join(HERE, f"complexity_test_replace_{num_rows}.csv")
        write_csv(step_path, specs)

        print(f"\nReplacing dataset with {num_rows} row(s) ({STEP_VERTICES} vertices each) "
              f"-> aggregate = {aggregate}")
        ok, detail = publish(step_path, num_rows, socrata, "replace")
        print(f"  -> {'OK' if ok else 'FAILED: ' + detail}")
        os.remove(step_path)
        if not ok:
            print(f"\n*** Replace experiment: first failure at aggregate = {aggregate} "
                  f"({num_rows} rows total) ***")
            return

    print(f"\nReplace experiment: no failure up to aggregate = {num_rows * STEP_VERTICES} "
          f"({MAX_STEPS} rows)")


def main():
    socrata, _auth = pub.connect_to_socrata(pub.DOMAIN)

    run_append_experiment(socrata)
    run_replace_experiment(socrata)


if __name__ == "__main__":
    main()
