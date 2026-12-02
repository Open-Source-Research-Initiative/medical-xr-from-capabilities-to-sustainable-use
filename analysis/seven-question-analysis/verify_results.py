"""Check frozen MATLAB source and regenerated public result tables."""

import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REFERENCE = ROOT / "reference-results"
RESULTS = ROOT / "matlab-results"
BOOTSTRAP_COLUMNS = {"resample_p025", "resample_p975"}


def load_table(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        return reader.fieldnames, list(reader)


def equivalent(expected, actual):
    if expected == actual:
        return True
    if expected.lower() in {"", "nan"} and actual.lower() in {"", "nan"}:
        return True
    try:
        return math.isclose(float(expected), float(actual), rel_tol=1e-11, abs_tol=1e-10)
    except ValueError:
        return False


def verify_sources():
    manifest = json.loads((ROOT / "frozen-source-sha256.json").read_text(encoding="utf-8"))
    for filename, expected in manifest["original_matlab_files_sha256"].items():
        snapshot = ROOT / "source-snapshot" / filename
        source = snapshot if snapshot.is_file() else ROOT / filename
        if hashlib.sha256(source.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Original source hash mismatch for {filename}")


def verify_archived_intervals(historical):
    _, vendor_rows = load_table(RESULTS / "headset-vendor-shares.csv")
    _, source_rows = load_table(RESULTS / "headsets-source-cells.csv")
    _, archived = load_table(ROOT / "headsets" / "bootstrap-draw-counts.csv")
    replicates = 5000
    if len(archived) != 2 * replicates:
        raise ValueError("Expected 5,000 archive draw rows per era")
    meta_position = next(i for i, row in enumerate(vendor_rows) if row["vendor"] == "Meta")
    source_sizes = [int(row["pairs_early"]) + int(row["pairs_late"]) for row in source_rows]
    weights = [n / sum(source_sizes) for n in source_sizes]
    draw_metrics = []
    for i, row in enumerate(archived):
        if int(row["replicate"]) != i % replicates + 1 or int(row["era"]) != i // replicates + 1:
            raise ValueError("Archive draw replicates or eras are out of order")
        vendor_counts = [int(row[f"vendor_{j}"]) for j in range(1, len(vendor_rows) + 1)]
        cell_counts = [int(row[f"pairs_{j}"]) for j in range(1, len(source_rows) + 1)]
        meta_counts = [int(row[f"meta_{j}"]) for j in range(1, len(source_rows) + 1)]
        total = sum(vendor_counts)
        if total != sum(cell_counts) or vendor_counts[meta_position] != sum(meta_counts):
            raise ValueError("Archive vendor and source counts disagree")
        shares = [count / total for count in vendor_counts]
        draw_metrics.append((
            100 * shares[meta_position],
            100 * sum(w * meta / count for w, meta, count in zip(weights, meta_counts, cell_counts)),
            10000 * sum(share ** 2 for share in shares),
        ))
    for j, row in enumerate(historical):
        differences = sorted(
            draw_metrics[i + replicates][j] - draw_metrics[i][j] for i in range(replicates)
        )
        # MATLAB midpoint percentile ranks fall halfway between these two observations.
        for field, boundary in (("resample_p025", 125), ("resample_p975", 4875)):
            endpoint = (differences[boundary - 1] + differences[boundary]) / 2
            if not equivalent(str(endpoint), row[field]):
                raise ValueError(f"{row['metric']}: independently recomputed {field} differs")


def verify_results():
    references = sorted(REFERENCE.glob("*.csv"))
    if len(references) != 17:
        raise ValueError(f"Expected 17 frozen reference tables, found {len(references)}")
    for reference in references:
        expected_fields, expected_rows = load_table(reference)
        actual_fields, actual_rows = load_table(RESULTS / reference.name)
        if actual_fields != expected_fields or len(actual_rows) != len(expected_rows):
            raise ValueError(f"{reference.name}: row count or column names differ")
        for row_number, (expected, actual) in enumerate(zip(expected_rows, actual_rows), 2):
            for field in expected_fields:
                if not equivalent(expected[field], actual[field]):
                    raise ValueError(
                        f"{reference.name}:{row_number}, {field}: "
                        f"expected {expected[field]!r}, got {actual[field]!r}"
                    )

    concentration_fields, historical = load_table(RESULTS / "headset-concentration.csv")
    verify_archived_intervals(historical)
    sensitivity_fields, sensitivity = load_table(RESULTS / "headset-concentration-count-only.csv")
    if concentration_fields != sensitivity_fields or len(historical) != len(sensitivity):
        raise ValueError("Count-only sensitivity table schema differs")
    for original, alternate in zip(historical, sensitivity):
        for field in set(concentration_fields) - BOOTSTRAP_COLUMNS:
            if not equivalent(original[field], alternate[field]):
                raise ValueError(f"Count-only sensitivity changed point estimate {field}")
        if float(alternate["resample_p025"]) > float(alternate["resample_p975"]):
            raise ValueError("Count-only sensitivity percentile endpoints are out of order")
        for field in sorted(BOOTSTRAP_COLUMNS):
            shift = float(alternate[field]) - float(original[field])
            if not math.isfinite(shift):
                raise ValueError(f"Count-only sensitivity {field} is nonfinite")
            print(f"{original['metric']}: count-only {field} shift {shift:+.6f}")
    if not (RESULTS / "research-volume-and-headsets.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("MATLAB figure is not a PNG")
    print(f"Verified all six source hashes and {len(references)} table comparisons.")


if __name__ == "__main__":
    verify_sources()
    verify_results()
