"""Build provisional HMD counts from the Medical XR checkout using Python 3."""
import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

from device_matching_frozen import DEVICES, sentences, used_devices


REVIEW = Path("work/full-text-review-20261130")
HOLDS = Path("work/director-review-20261125/pi-rework/extraction-holds.csv")
INVENTORY = Path("outputs/Medical-XR-Calibration-and-Full-Screening/shared/snapshot/provisional_publications.csv")
LEVEL = {"UNAVAILABLE": 0, "ABSTRACT_ONLY": 1, "PARTIAL": 2, "FULL_TEXT": 3}
EXCLUDED = {
    "Leap Motion", "Kinect", "Nintendo Wii", "Motek CAREN", "GRAIL", "Eyesi",
    "Brainlab Curve", "Medivis", "zSpace", "RealWear", "BoboVR", "NeuroCom",
}
VENDORS = {
    "Quest": "Meta", "Rift": "Meta", "Oculus Go": "Meta",
    "HoloLens": "Microsoft", "HTC Vive": "HTC", "Pico": "Pico", "Samsung Gear VR": "Samsung",
    "Samsung Odyssey": "Samsung", "Google Cardboard": "Google", "Google Daydream": "Google",
    "Google Glass": "Google", "Apple Vision Pro": "Apple", "Magic Leap": "Magic Leap",
    "PlayStation VR": "Sony", "Valve Index": "Valve", "Lenovo Mirage Solo": "Lenovo",
    "HP Reverb": "HP", "Epson Moverio": "Epson", "Vuzix": "Vuzix",
    "Augmedics xvision": "Augmedics", "Novarad VisAR": "Novarad",
    "VR BOX": "Unresolved vendor", "Merge VR": "Merge", "Shinecon": "Shinecon",
    "Varjo": "Varjo", "DAQRI": "DAQRI", "RealWear": "RealWear",
}
FAMILY_LEVEL = {
    "HP Reverb", "Epson Moverio", "Vuzix smart glasses", "Vuzix AV", "Google Glass",
    "DAQRI smart glasses", "Merge VR", "Shinecon headset", "VR BOX",
    "Vive Pro Eye II (as reported)", "Samsung Odyssey",
}


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def checked(path, expected):
    data = path.read_bytes()
    if sha(data) != expected:
        raise ValueError(f"Hash mismatch: {path}")
    return data


def reconcile(project):
    review = project / REVIEW
    checkpoint = (review / "reading-progress.json").read_bytes()
    progress = json.loads(checkpoint)
    manifest_bytes = (review / "assignment-manifest.json").read_bytes()
    manifest = json.loads(manifest_bytes)
    checked(project / INVENTORY, manifest["frozen_inventory_sha256"])
    queues = {}
    for name in ("sol-queue.csv", "terra-queue.csv"):
        checked(review / name, manifest["files_sha256"][name])
        for row in read_csv(review / name):
            pid = row["publication_id"]
            if pid in queues:
                raise ValueError(f"Duplicate publication in queues: {pid}")
            queues[pid] = row
    receipts = progress["wave_and_recovery_receipts_sha256"]
    reviews = {}
    for name in sorted(receipts, key=lambda x: (x.startswith("recovery-"), x)):
        receipt = json.loads(checked(review / name, receipts[name]))
        for row in receipt["results"]:
            pid = row["publication_id"]
            old = reviews.get(pid)
            if old and (old[0]["source_access"] == "FULL_TEXT" or
                        LEVEL[old[0]["source_access"]] > LEVEL[row["source_access"]]):
                continue
            reviews[pid] = (row, name)
    observed_decisions = Counter(row["decision"] for row, _ in reviews.values())
    observed_full_text = sum(row["source_access"] == "FULL_TEXT" for row, _ in reviews.values())
    if (len(queues) != progress["total_queued"] or len(reviews) != progress["assessed"]
            or observed_decisions != progress["decision_counts"]
            or observed_full_text != progress["full_text_read"]
            or not reviews.keys() <= queues.keys()):
        raise ValueError("Queues or receipts disagree with checkpoint")
    hold_rows = read_csv(project / HOLDS)
    held = {row["publication_id"] for row in hold_rows}
    if len(hold_rows) != len(held):
        raise ValueError("Hold ledger repeats publication IDs")
    manifest = {
        "input_hashes": {
            (REVIEW / "reading-progress.json").as_posix(): sha(checkpoint),
            (REVIEW / "assignment-manifest.json").as_posix(): sha(manifest_bytes),
            HOLDS.as_posix(): sha((project / HOLDS).read_bytes()),
            INVENTORY.as_posix(): manifest["frozen_inventory_sha256"],
            **{(REVIEW / name).as_posix(): digest for name, digest in manifest["files_sha256"].items()
               if name in ("sol-queue.csv", "terra-queue.csv")},
            **{(REVIEW / name).as_posix(): digest for name, digest in receipts.items()},
        },
        "decisions": dict(observed_decisions), "full_text": observed_full_text,
        "queue_rows": len(queues), "held_ledger_rows": len(held),
    }
    return queues, reviews, held, manifest


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def model_is_specific(model):
    return "unspecified" not in model and model not in FAMILY_LEVEL


def vendor_set(models, families):
    return {VENDORS[families[model]] for model in models}


def build(project, out):
    queues, reviews, held, manifest = reconcile(project)
    inventory = {row["publication_id"]: row for row in read_csv(project / INVENTORY)}
    family_for = {model: family for model, family, _ in DEVICES}
    if set(family_for.values()) != EXCLUDED | (VENDORS.keys() - {"RealWear"}):
        raise ValueError("Dictionary taxonomy is incomplete")
    publications, models, brands, variants, excluded = [], [], [], [], []
    for pid, (review, receipt) in sorted(reviews.items()):
        if review["source_access"] != "FULL_TEXT" or review["decision"] != "ADVANCE":
            continue
        queue = queues[pid]
        if pid in held or queue["hold_scope"] or review.get("hold_scope"):
            excluded.append(pid)
            continue
        source_memberships = "+".join(sorted(set(json.loads(inventory[pid]["source_memberships_json"]))))
        eligible = {
            "publication_id": pid, "record_year": queue["year"], "map_unit": queue["map_unit"],
        }
        evidence = {
            "receipt": (REVIEW / receipt).as_posix(),
            "source_urls": " | ".join(review["source_urls"]),
            "evidence_locator": review["evidence_locator"],
        }
        kept, raw = used_devices(sentences(review["reason"]))
        hmd_matches = {model: match for model, match in kept.items() if match[0] not in EXCLUDED}
        raw_hmd = {model for model in raw if family_for[model] not in EXCLUDED}
        title_raw = {model for model, family, pattern in DEVICES
                     if family not in EXCLUDED and pattern.search(queue["title"])}
        raw_union = raw_hmd | title_raw | hmd_matches.keys()
        specific = {model for model in hmd_matches if model_is_specific(model)}
        vendors = vendor_set(hmd_matches, family_for)
        publications.append({
            **eligible, "doi": queue["doi"], **evidence, "source_membership": source_memberships,
            "historical_route": queue["historical_route"],
            "human_verification": review["human_verification"],
            "named_hmd": int(bool(hmd_matches)), "named_specific_model": int(bool(specific)),
            "raw_name_match": int(bool(raw_hmd)), "raw_reason_or_title_match": int(bool(raw_union)),
            "realwear_use_match": int("RealWear HMT-1" in kept),
        })
        for model, (family, literal, phrase) in sorted(hmd_matches.items()):
            models.append({
                **eligible, "model": model, "family": family, "vendor": VENDORS[family],
                "specific_model": int(model_is_specific(model)), "reported_name": literal,
                **evidence, "reason_clause": phrase,
            })
        brands.extend({**eligible, "vendor": vendor} for vendor in sorted(vendors))
        broader = {
            "base": set(hmd_matches),
            "include_realwear": set(hmd_matches) | (kept.keys() & {"RealWear HMT-1"}),
            "exact_model_label": specific,
            "reason_name_without_use_cue": raw_hmd | hmd_matches.keys(),
            "reason_or_title_name_without_use_cue": raw_union,
        }
        for variant, labels in broader.items():
            for vendor in sorted(vendor_set(labels, family_for)):
                variants.append({**eligible, "variant": variant, "vendor": vendor})
    if len(publications) + len(excluded) != manifest["decisions"]["ADVANCE"]:
        raise ValueError("ADVANCE reconciliation failed")
    if any(row["human_verification"] != "PENDING" for row in publications):
        raise ValueError("Review state differs from the provisional snapshot")
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in (("publications", publications), ("models", models), ("brands", brands),
                       ("brand_sensitivity", variants)):
        write_csv(out / (name + ".csv"), rows)
    manifest["excluded_hold_advance_ids"] = excluded
    manifest["outputs"] = {
        name: sha((out / name).read_bytes()) for name in
        ("publications.csv", "models.csv", "brands.csv", "brand_sensitivity.csv")
    }
    (out / "provenance.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    build(args.project.resolve(), args.out.resolve())
