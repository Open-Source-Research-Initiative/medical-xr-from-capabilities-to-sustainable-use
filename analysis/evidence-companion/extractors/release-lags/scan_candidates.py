"""Find exact-device leads in the frozen XR inventory and checkpoint evidence."""
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
READ = ROOT / "work/full-text-review-20261130"
INVENTORY = ROOT / "outputs/Medical-XR-Calibration-and-Full-Screening/shared/snapshot/provisional_publications.csv"
ALIASES = {
    "Meta Quest 2": r"\b(?:meta|oculus)?quest[\s‐‑–-]*(?:2|II)\b",
    "Meta Quest 3": r"\b(?:meta|oculus)?quest[\s‐‑–-]*(?:3|III)\b",
    "Meta Quest Pro": r"\b(?:meta|oculus)?quest[\s‐‑–-]*pro\b",
    "Apple Vision Pro": r"\b(?:apple[\s‐‑–-]*)?vision[\s‐‑–-]*pro\b",
    "Microsoft HoloLens 2": r"\bholo[\s‐‑–-]*lens[\s‐‑–-]*(?:2|II)\b",
    "Valve Index": r"\bvalve[\s‐‑–-]*index\b",
}
PATTERNS = {name: re.compile(pattern, re.I) for name, pattern in ALIASES.items()}
PID = re.compile(r"P\d{7}")
def digest(data):
    return hashlib.sha256(data).hexdigest()

def main():
    checkpoint_data = (READ / "reading-progress.json").read_bytes()
    checkpoint = json.loads(checkpoint_data)
    assert checkpoint["full_text_read"] == 5177
    assert digest(INVENTORY.read_bytes()) == "2b4eb990d6d03a6682e8133f19f0b39e144af887fba7a745a8c8040306c28d13"
    with INVENTORY.open(encoding="utf-8-sig", newline="") as handle:
        metadata = {r["publication_id"]: r for r in csv.DictReader(handle)}
    matches = {}
    coverage = Counter()
    ids = {}
    reviews = {}
    levels = {"UNAVAILABLE": 0, "ABSTRACT_ONLY": 1, "PARTIAL": 2, "FULL_TEXT": 3}

    def scan(pid, category, path, content):
        coverage[category] += 1
        ids.setdefault(category, set()).add(pid)
        for device, pattern in PATTERNS.items():
            match = pattern.search(content)
            if match:
                key = device, pid
                entry = matches.setdefault(key, {})
                if category not in entry:
                    text = content[max(0, match.start()-85):match.end()+185]
                    entry[category] = [path, " ".join(text.split())]

    for pid, row in metadata.items():
        scan(pid, "title_abstract", INVENTORY.relative_to(ROOT).as_posix(),
             " ".join([row["title"], row["abstract"]]))
    receipts = checkpoint["wave_and_recovery_receipts_sha256"]
    for source in sorted(receipts, key=lambda path: (not path.startswith("wave-"), path)):
        data = (READ / source).read_bytes()
        assert digest(data) == receipts[source], source
        for item in json.loads(data)["results"]:
            pid = item["publication_id"]
            scan(pid, "receipt_text", source, " ".join(str(item.get(field, "")) for field in (
                "source_identity", "reason", "evidence_locator", "remaining_check")))
            old = reviews.get(pid)
            if old is None or (old["source_access"] != "FULL_TEXT" and
                               levels[item["source_access"]] >= levels[old["source_access"]]):
                reviews[pid] = item
    assert len(reviews) == checkpoint["assessed"]
    assert sum(r["source_access"] == "FULL_TEXT" for r in reviews.values()) == 5177

    try:
        from pypdf import PdfReader
    except ImportError:
        PdfReader = None
    for path in sorted(READ.rglob("*")):
        match = PID.search(path.name)
        if match is None or not path.is_file() or match[0] not in metadata:
            continue
        pid = match[0]
        source = path.relative_to(READ).as_posix()
        if path.suffix in {".txt", ".xml", ".html"}:
            if "metadata" not in path.name:
                scan(pid, "text_cache", source, path.read_text(encoding="utf-8", errors="replace"))
        elif path.suffix == ".pdf" and PdfReader and metadata[pid]["year"] <= "2025":
            try:
                with path.open("rb") as handle:
                    content = "\n".join(page.extract_text() for page in PdfReader(handle).pages)
                if content.strip():
                    scan(pid, "pdf_cache", source, content)
                else:
                    coverage["pdf_no_text"] += 1
            except Exception:
                coverage["pdf_error"] += 1
        elif path.suffix == ".pdf":
            coverage["pdf_unsearched"] += 1
    with (HERE / "candidates.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["device", "publication_id", "inventory_year", "date_tags_json", "doi", "title",
                         "checkpoint_decision", "checkpoint_access", "source_identity", "matches_json"])
        for (device, pid), match in sorted(matches.items(), key=lambda pair:
                (pair[0][0], metadata[pair[0][1]]["year"], pair[0][1])):
            row = metadata[pid]
            review = reviews.get(pid, {})
            writer.writerow([device, pid, row["year"], row["date_tags_json"], row["doi"], row["title"],
                            review.get("decision"), review.get("source_access"), review.get("source_identity"),
                            json.dumps(match, ensure_ascii=False)])
    counts = {
        "checkpoint_sha256": digest(checkpoint_data), "checkpoint_fulltext": checkpoint["full_text_read"],
        "inventory_rows": len(metadata), "nonblank_inventory_abstracts": sum(bool(r["abstract"].strip()) for r in metadata.values()),
        "receipt_files": len(receipts), "scanned_sources": dict(coverage),
        "scanned_publication_ids": {key: len(values) for key, values in ids.items()},
        "cached_publication_ids": len(ids.get("text_cache", set()) | ids.get("pdf_cache", set())),
        "cached_ids_with_checkpoint_fulltext": sum(reviews.get(pid, {}).get("source_access") == "FULL_TEXT"
                                                 for pid in ids.get("text_cache", set()) | ids.get("pdf_cache", set())),
        "unique_device_publication_candidates": dict(Counter(device for device, pid in matches)),
    }
    (HERE / "coverage.json").write_text(json.dumps(counts, indent=2) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
