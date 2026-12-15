#!/usr/bin/env python3
"""
Scaled-up version of test_complexity_limit.py: probe for an aggregate
vertex/complexity limit on a43z-7evg up to 10,000,000 total vertices.

Each row is built at the known per-geometry max (500,000 vertices), and
rows are added in batches of 5 (2,500,000 vertices per step) so we reach
checkpoints at 2.5M / 5.0M / 7.5M / 10.0M without doing 20 individual
single-row API calls per experiment.

Two experiments, same as before:
1. Append (update revision) - add a batch of 5 new 500k-vertex rows per
   step.
2. Replace (replace revision) - fully replace the dataset with a growing
   number of 500k-vertex rows (5, 10, 15, 20).
"""

import os
import sys
import csv
import math
import importlib.util

ROW_VERTICES = 500_000
ROWS_PER_STEP = 5
NUM_STEPS = 4  # 5, 10, 15, 20 rows -> 2.5M, 5.0M, 7.5M, 10.0M vertices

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
                center_lon=-122.30 + (i % 10) * 0.10,
                center_lat=37.80 + (i // 10) * 0.10,
            )
            writer.writerow(out)


def publish(csv_path, row_count, socrata, method):
    try:
        pub.publish_to_socrata(csv_path, row_count, socrata, pub.DATASET_ID, method)
        return True, None
    except Exception as e:
        return False, str(e)


def run_append_experiment(socrata):
    print("\n" + "=" * 70)
    print("EXPERIMENT 1: incremental APPEND (update revision) up to 10M")
    print("=" * 70)

    label_counter = 0

    def next_batch(n):
        nonlocal label_counter
        specs = []
        for _ in range(n):
            label_counter += 1
            specs.append((f"Row-{label_counter}", ROW_VERTICES))
        return specs

    baseline_path = os.path.join(HERE, "complexity_test_10m_baseline.csv")
    baseline_specs = next_batch(ROWS_PER_STEP)
    write_csv(baseline_path, baseline_specs)
    aggregate = ROWS_PER_STEP * ROW_VERTICES
    print(f"Resetting dataset via replace: {ROWS_PER_STEP} rows x {ROW_VERTICES} vertices "
          f"-> aggregate = {aggregate}")
    ok, detail = publish(baseline_path, ROWS_PER_STEP, socrata, "replace")
    print(f"  -> {'OK' if ok else 'FAILED: ' + detail}")
    os.remove(baseline_path)
    if not ok:
        return

    for step in range(2, NUM_STEPS + 1):
        step_path = os.path.join(HERE, f"complexity_test_10m_append_{step}.csv")
        specs = next_batch(ROWS_PER_STEP)
        write_csv(step_path, specs)
        aggregate += ROWS_PER_STEP * ROW_VERTICES
        print(f"\nAppending {ROWS_PER_STEP} rows ({ROWS_PER_STEP * ROW_VERTICES} vertices) "
              f"-> aggregate = {aggregate}")
        ok, detail = publish(step_path, ROWS_PER_STEP, socrata, "update")
        print(f"  -> {'OK' if ok else 'FAILED: ' + detail}")
        os.remove(step_path)
        if not ok:
            print(f"\n*** Append experiment: first failure at aggregate = {aggregate} ***")
            return

    print(f"\nAppend experiment: no failure up to aggregate = {aggregate}")


def run_replace_experiment(socrata):
    print("\n" + "=" * 70)
    print("EXPERIMENT 2: incremental full REPLACE up to 10M")
    print("=" * 70)

    for step in range(1, NUM_STEPS + 1):
        num_rows = step * ROWS_PER_STEP
        aggregate = num_rows * ROW_VERTICES
        specs = [(f"Replace-{i+1}", ROW_VERTICES) for i in range(num_rows)]
        step_path = os.path.join(HERE, f"complexity_test_10m_replace_{num_rows}.csv")
        write_csv(step_path, specs)

        print(f"\nReplacing dataset with {num_rows} row(s) ({ROW_VERTICES} vertices each) "
              f"-> aggregate = {aggregate}")
        ok, detail = publish(step_path, num_rows, socrata, "replace")
        print(f"  -> {'OK' if ok else 'FAILED: ' + detail}")
        os.remove(step_path)
        if not ok:
            print(f"\n*** Replace experiment: first failure at aggregate = {aggregate} ***")
            return

    print(f"\nReplace experiment: no failure up to aggregate = {aggregate}")


def main():
    socrata, _auth = pub.connect_to_socrata(pub.DOMAIN)

    run_append_experiment(socrata)
    run_replace_experiment(socrata)


if __name__ == "__main__":
    main()
