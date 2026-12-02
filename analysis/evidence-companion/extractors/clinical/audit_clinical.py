"""Rebuild the methods-only clinical candidate audit from bound local records."""
import csv
import hashlib
import json
from collections import Counter
from datetime import date
from pathlib import Path

output = Path(__file__).resolve().parent
workspace = output.parents[2]
pilot = workspace / "work/director-review-20261125/pi-rework"
full_text = workspace / "work/full-text-review-20261130"
canonical = workspace / "outputs/Medical-XR-Calibration-and-Full-Screening/resume-20261112/canonical"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def read_table(path, delimiter=","):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter=delimiter))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def local(path):
    return path.resolve().relative_to(workspace).as_posix()


index_path = pilot / "followups/spine-display-index.json"
index = read_json(index_path)
register_path = pilot / "spine-candidates-register.csv"
assert digest(register_path) == index["candidate_register_sha256"]
register = read_table(register_path)
metadata_path = output / "source-observations.psv"
metadata = {row["publication_id"]: row for row in read_table(metadata_path, "|")}
holds = {}
input_hashes = {local(path): digest(path) for path in (index_path, register_path, metadata_path)}
for path in (
    canonical / "integrity-holds-current.csv",
    pilot / "extraction-holds.csv",
    pilot / "followups/proposed-extraction-holds-with-conditions.csv",
):
    input_hashes[local(path)] = digest(path)
    for row in read_table(path):
        holds.setdefault(row["publication_id"], []).append(local(path))

display = {}
for filename, sha256 in index["review_receipts_sha256"].items():
    path = index_path.parent / filename
    assert digest(path) == sha256
    input_hashes[local(path)] = sha256
    document = read_json(path)
    for row in document.get("candidates", document.get("records")):
        assert row["publication_id"] not in display
        display[row["publication_id"]] = row

progress_path = full_text / "reading-progress.json"
progress = read_json(progress_path)
input_hashes[local(progress_path)] = digest(progress_path)
wave_results = {}
for wave in ("07", "08", "15", "47", "57", "69", "70", "75"):
    wave_folder = full_text / f"wave-{wave}"
    receipt_file = wave_folder / "review-receipt.json"
    assert digest(receipt_file) == progress["wave_and_recovery_receipts_sha256"][receipt_file.relative_to(full_text).as_posix()]
    receipt = read_json(receipt_file)
    input_hashes[local(receipt_file)] = digest(receipt_file)
    for filename, sha256 in receipt["result_files_sha256"].items():
        path = wave_folder / filename
        for row in read_json(path):
            publication_id = row["publication_id"]
            if publication_id in metadata:
                assert publication_id not in wave_results
                assert digest(path) == sha256
                input_hashes[local(path)] = sha256
                wave_results[publication_id] = (row, local(path))

checks = {row["publication_id"]: row for row in index["report_checks"]}
assert set(display) == set(checks)
assert set(metadata) == {key for key, value in checks.items() if value["check"] == "CONFIRMED"}

rows = []
for record in register:
    pid = record["publication_id"]
    check = checks.get(pid, {})
    source = display.get(pid, {})
    reading, reading_path = wave_results.get(pid, ({}, ""))
    readings = {key: value for key, value in metadata.get(pid, {}).items() if key != "publication_id"}
    rows.append({
        "publication_id": pid,
        "title": record["title"],
        "doi": record["doi"],
        "index_year": record["year"],
        "registered_disposition": record["adjudicated_eligibility"],
        "register_triage": record["triage"],
        "display_check": check.get("check", "NOT_SELECTED"),
        "display_receipt": local(index_path.parent / check["receipt"]) if check else "",
        "criteria_evidence": json.dumps(source.get("criteria", {}), ensure_ascii=False),
        "source_url": source.get("source_url", source.get("url", "")),
        "source_locator": source.get("locator", ""),
        "wave_result": reading_path,
        "wave_access": reading.get("source_access", ""),
        "wave_disposition": reading.get("decision", ""),
        "hold_ledgers": " | ".join(holds.get(pid, [])),
        "wave_hold_scope": reading.get("hold_scope", ""),
        "human_verification": record["human_verification"],
        **readings,
    })

with (output / "candidate-evidence.csv").open("w", encoding="utf-8-sig", newline="") as stream:
    fields = list(dict.fromkeys(key for row in rows for key in row))
    writer = csv.DictWriter(stream, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)

confirmed = [row for row in rows if row["display_check"] == "CONFIRMED"]
clinical = [row for row in confirmed if row["setting"] == "clinical"]
dated = [row for row in clinical if row["use_period"]]
grs_labels = {"postoperative", "mixed timing", "confirmatory timing unspecified"}
grs = [row for row in clinical if row["grs_ct"] in grs_labels]

landmark_path = output / "landmark-events.psv"
events = {event["event_id"]: event for event in read_table(landmark_path, "|")}
input_hashes[local(landmark_path)] = digest(landmark_path)


def lag_days(start, end):
    return [
        (date.fromisoformat(end["date_earliest"]) - date.fromisoformat(start["date_latest"])).days,
        (date.fromisoformat(end["date_latest"]) - date.fromisoformat(start["date_earliest"])).days,
    ]


summary = {
    "base_clearance_to_hopkins_first_use_days": lag_days(events["FDA-K190929"], events["JH-FIRST"]),
    "base_clearance_to_washington_university_first_documented_use_days": lag_days(
        events["FDA-K190929"], events["WU-FIRST"]
    ),
    "hopkins_first_use_to_later_case_end_month_days": lag_days(events["JH-FIRST"], events["JH-LATER"]),
    "register": len(register),
    "register_dispositions": Counter(row["registered_disposition"] for row in rows),
    "triage": Counter(row["register_triage"] for row in rows),
    "display_checks": Counter(row["display_check"] for row in rows),
    "confirmed_settings": Counter(row["setting"] for row in confirmed),
    "confirmed_with_sealed_wave_result": len(wave_results),
    "sealed_wave_statuses_in_matched_reports": Counter(result[0]["decision"] for result in wave_results.values()),
    "confirmed_with_explicit_hold_ledger_match": sum(bool(row["hold_ledgers"]) for row in confirmed),
    "confirmed_with_wave_hold_scope": sum(bool(row["wave_hold_scope"]) for row in confirmed),
    "confirmed_clinical_dated_use": [row["publication_id"] for row in dated],
    "clinical_ct_grs": [row["publication_id"] for row in grs],
    "clinical_dated_ct_grs_any_timing": [row["publication_id"] for row in dated if row in grs],
    "clinical_dated_postoperative_ct_grs": [row["publication_id"] for row in dated if row["grs_ct"] == "postoperative"],
    "input_sha256": input_hashes,
}
(output / "audit.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps({key: value for key, value in summary.items() if key != "input_sha256"}, indent=2))
