import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SNAP = ROOT / "outputs/Medical-XR-Calibration-and-Full-Screening/shared/snapshot"
WORK = ROOT / "work/full-text-review-20261130"
HOLD = ROOT / "work/director-review-20261125/pi-rework/extraction-holds.csv"
RIS = ROOT / "Meta Analysis Exports"
ACCESS = {"UNAVAILABLE": 0, "ABSTRACT_ONLY": 1, "PARTIAL": 2, "FULL_TEXT": 3}
ERAS = {"2021-2022": {2021, 2022}, "2024-2025": {2024, 2025}}
SOURCES = ["ALL", "Web of Science", "EBSCOhost", "ProQuest"]

DESIGN = {
    "randomized design": r"\brandomi[sz](?:ed|ation|e[sd]?)\b|\brandom(?:ly)? assign(?:ed|ment)\b",
    "nonrandomized or observational": r"\bnon[ -]?randomi[sz]ed\b|\b(?:retrospective|prospective) (?:clinical |observational )?(?:cohort|case series|comparison|study|review)\b|\b(?:observational|cross[ -]sectional|case[ -]control) (?:study|design|evaluation|analysis)\b|\bquasi[ -]experimental\b|\bpre[ -]*(?:and[ -]*)?post\b",
    "single case or case series": r"\bcase (?:report|series|study)\b|\bsingle (?:patient|clinical case)\b",
    "technical or phantom": r"\btechnical (?:validation|evaluation|assessment|bench|experiment|testing)\b|\b(?:bench|phantom|cadaver(?:ic)?)\b|\bproof.of.concept\b",
    "pilot feasibility usability": r"\b(?:pilot|feasibility|usability)\b",
    "qualitative or mixed methods": r"\b(?:qualitative|mixed[ -]methods?|thematic analysis|focus groups?|semi[ -]?structured interviews?)\b",
    "review or synthesis marker": r"\b(?:systematic|scoping|narrative|literature|umbrella) review\b|\bmeta[ -]?analysis\b",
    "protocol marker": r"\bstudy protocol\b|\btrial protocol\b|\bprotocol (?:for a|paper|article)\b",
}
APPLICATION = {
    "clinical and procedural training": r"\b(?:train(?:s|ing|ed)?|teach(?:es|ing)?|educat(?:ion|ional)|skills acquisition|curricul(?:um|a)|students?|trainees?|learning)\b",
    "anatomy and spatial learning": r"\b(?:anatomy|anatomical knowledge|anatomical education|anatomical learning)\b",
    "rehabilitation and motor therapy": r"\b(?:\w*rehabilitation|\w*rehab|physical therapy|physiotherapy|occupational therapy|gait train(?:ing)?|motor (?:recovery|training)|balance training)\b",
    "mental and behavioral support": r"\b(?:mental health|psychotherap\w*|phobia\w*|exposure therapy|PTSD|post.traumatic stress|depression|behavioral therapy|psychological treatment)\b",
    "pain distraction and comfort": r"\b(?:distraction|pain management|pain relief|pain reduction|analgesia|procedural anxiety|perioperative anxiety|preoperative anxiety)\b",
    "patient education and communication": r"\b(?:patient (?:education|communication|counsel(?:ing|ling)|understanding|engagement)|informed consent|shared decision[ -]making)\b",
    "planning and rehearsal": r"\b(?:(?:pre[ -]?operative|surgical|procedure|treatment) (?:planning|rehearsal)|surgical simulation|case rehearsal|patient.specific planning)\b",
    "procedural guidance and navigation": r"\b(?:(?:intra[ -]?operative|surgical|procedural|image[ -]?guided) (?:navigation|guidance|overlay|registration)|(?:intra[ -]?operative|during surgery|surgical navigation)|needle (?:guidance|placement)|screw (?:guidance|placement))\b",
    "assessment diagnosis and screening": r"\b(?:diagnostic|diagnosis|screening|assessment tool|clinical assessment|assessment of (?:gait|cognition| balance|visual acuity))\b",
    "remote care support and mentoring": r"\b(?:telemedicine|telehealth|teleconsult\w*|telepresence|telemonitor\w*|telerehab\w*|telementor\w*|remote mentoring|remote consultation|remote supervision)\b",
}
AFFILIATION = {
    "academic affiliation marker": r"\b(?:univ(?:ersit(?:y|ies|aire|at|ät|à)|ersidad(?:e)?|\.?)|polytechnic(?:al)?|college|ecole polytechnique|faculty of medicine)\b",
    "hospital or clinical affiliation marker": r"\b(?:hosp(?:ital(?:s|ier|ière)?|\.)?|hôpital|klinikum|university clinic|medical cent(?:er|re)|med (?:ctr|cent(?:er|re))|health system|healthcare system|NHS (?:trust|foundation)|CHU|IRCCS)\b",
    "company legal-form affiliation marker": r"\b(?:inc|incorporated|LLC|LLP|ltd|limited|GmbH|corporation|corp|Pte|Pty|PLC|sarl)\b",
}
AI = r"\b(?:artificial intelligence|machine learning|deep learning|AI[ -](?:powered|based|driven|assisted|generated)|large language model|LLM|GPT(?:-[0-9a-z.]+)?|ChatGPT|neural networks?|CNN|YOLO(?:v\d+)?|U[ -]?Net|random forests?|support vector machines?|reinforcement learning|computer vision)\b"


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def read_decisions(path, key):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return {row[key]: row for row in csv.DictReader(f, delimiter="|")}


def write_csv(name, rows):
    with (HERE / name).open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verified(path, expected):
    actual = sha(path)
    if actual != expected:
        raise ValueError(f"Changed file: {path}: {actual} != {expected}")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def assemble_reviews(progress, manifest):
    queues = {}
    for lane, model in [("sol", "gpt-6.2-sol"), ("terra", "gpt-6.1-terra")]:
        f = WORK / f"{lane}-queue.csv"
        verified(f, manifest["files_sha256"][f.name])
        for row in read_csv(f):
            pid = row["publication_id"]
            require(pid not in queues, f"Duplicate queue ID {pid}")
            queues[pid] = {**row, "configured_model": model}
    receipts = progress["wave_and_recovery_receipts_sha256"]
    reviews = {}
    manifest_sha = sha(WORK / "assignment-manifest.json")
    for key in sorted(receipts, key=lambda name: (name.startswith("recovery"), name)):
        path = WORK / key
        verified(path, receipts[key])
        data = json.loads(path.read_bytes())
        recovery = key.startswith("recovery")
        if recovery:
            require(receipts[data["base_receipt"]] == data["base_receipt_sha256"], key)
        else:
            require(data["assignment_manifest_sha256"] == manifest_sha, key)
        if "dispatch_sha256" in data:
            verified(path.parent / "dispatch.json", data["dispatch_sha256"])
        for name, digest in data["result_files_sha256"].items():
            verified(path.parent / name, digest)
        for result in data["results"]:
            pid = result["publication_id"]
            require(result["configured_model"] == queues[pid]["configured_model"], f"Wrong lane {pid}")
            if recovery:
                previous = reviews[pid]["source_access"]
                if previous == "FULL_TEXT" or ACCESS[result["source_access"]] < ACCESS[previous]:
                    continue
            else:
                require(pid not in reviews, f"Duplicate first read {pid}")
            reviews[pid] = {**result, "receipt": key, "receipt_sha256": receipts[key]}
    require(reviews.keys() == queues.keys(), "Queue and receipt membership mismatch")
    require(len(reviews) == progress["assessed"] == 7873, "Unexpected queue total")
    require(sum(r["source_access"] == "FULL_TEXT" for r in reviews.values()) == 5177, "Unexpected full text count")
    require(Counter(r["decision"] for r in reviews.values()) == progress["decision_counts"], "Review count mismatch")
    return reviews, queues


def read_ris(path, encoding):
    fields = defaultdict(list)
    for line in path.read_text(encoding=encoding).splitlines():
        match = re.match(r"^([A-Z0-9]{2})  -\s?(.*)$", line)
        if match:
            tag, value = match.groups()
            if tag == "ER":
                yield fields
                fields = defaultdict(list)
            else:
                fields[tag].append(value.strip())
    require(not fields, f"Unterminated RIS record {path}")


def affiliations():
    members = defaultdict(dict)
    for row in read_csv(SNAP / "record_membership.csv"):
        name, ordinal = row["source_filename"], int(row["source_ordinal"])
        require(ordinal not in members[name], f"Duplicate source ordinal: {name}/{ordinal}")
        members[name][ordinal] = row
    values = defaultdict(set)
    audit = []
    for f in read_csv(SNAP / "file_manifest.csv"):
        name = f["filename"]
        path = RIS / name
        verified(path, f["sha256"])
        count = 0
        unmatched = 0
        tags = Counter()
        for ordinal, fields in enumerate(read_ris(path, f["encoding"]), 1):
            count += 1
            row = members[name].get(ordinal)
            text_values = [v for v in fields["AD"] + fields["C3"] if v]
            tags.update(tag for tag in ("AD", "C3") if any(fields[tag]))
            if row is None:
                require(not text_values, f"Unmatched affiliation ordinal {name}/{ordinal}")
                unmatched += 1
                continue
            if not text_values:
                continue
            source_title = next((v for tag in ("TI", "T1") for v in fields[tag] if v), "")
            normalize = lambda s: " ".join(s.casefold().split())
            require(normalize(row["title"]) == normalize(source_title), f"Affiliation title mismatch {name}/{ordinal}")
            values[row["publication_id"]].update(text_values)
        require(count == int(f["records"]), f"RIS count mismatch {name}")
        require(all(v <= count for v in members[name]), f"Out-of-range source ordinal {name}")
        expected = json.loads(f["records_with_each_nonempty_tag"])
        require(all(tags[x] == expected.get(x, 0) for x in ("AD", "C3")), f"Affiliation counts changed {name}")
        audit.append({"file": name, "source": f["observed_sources"], "record_count": count,
                      "unmatched_ordinals_without_affiliations": unmatched, "AD_records": tags["AD"],
                      "C3_records": tags["C3"], "sha256": f["sha256"]})
    return values, audit


def markers(patterns, content):
    return {label for label, pattern in patterns.items() if re.search(pattern, content, re.I)}


def main():
    progress = json.loads((WORK / "reading-progress.json").read_bytes())
    manifest = json.loads((WORK / "assignment-manifest.json").read_bytes())
    inventory_path = SNAP / "provisional_publications.csv"
    verified(inventory_path, manifest["frozen_inventory_sha256"])
    review, queue = assemble_reviews(progress, manifest)
    affiliations_by_id, source_audit = affiliations()
    holds = {r["publication_id"]: r for r in read_csv(HOLD)}
    previous_holds = {pid for pid, row in queue.items() if row["hold_scope"]}
    blocked = set(holds) | previous_holds
    summary = defaultdict(Counter)
    ledger = []
    ai_candidates = []
    ai_decisions_path = HERE / "ai-role-decisions.psv"
    spot_audit_path = HERE / "source-page-spot-audit.psv"
    ai_decisions = read_decisions(ai_decisions_path, "publication_key")
    spot_audit = read_decisions(spot_audit_path, "publication_id")
    for item in read_csv(inventory_path):
        pid = item["publication_id"]
        year = int(item["year"])
        source = json.loads(item["source_memberships_json"])
        review_row = review.get(pid, {})
        full = review_row.get("source_access") == "FULL_TEXT"
        advance = full and review_row["decision"] == "ADVANCE"
        # Exclude all affected publications from Q3 extraction, including value-level
        # holds. Coverage flow still records full-text access and provisional decisions.
        safe = advance and pid not in blocked and item["doi_conflict"] == "0"
        date_key = str(year) if item["year_conflict"] == "0" else "year conflict"
        period_keys = [("annual", date_key)] + [
            ("era", label) for label, years in ERAS.items() if year in years and date_key == str(year)
        ]
        title = item["title"]
        reason = review_row.get("reason", "")
        task = review_row.get("medical_task", "") or ""
        design_fields = " | ".join(str(review_row[key]) for key in (
            "evidence_type", "evidence_design", "reported_evidence_design"
        ) if review_row.get(key))
        app = markers(APPLICATION, f"{title} | {task} | {reason}") if safe else set()
        structured_design_labels = markers(DESIGN, design_fields) if safe else set()
        design = markers(DESIGN, f"{title} | {design_fields} | {reason}") if safe else set()
        # Explicitly negated randomized statements in a reason must not create the marker.
        if safe and "randomized design" in design and "randomized design" not in markers(DESIGN, f"{title} | {design_fields}"):
            cleaned = re.sub(r"\b(?:no|not|without|future|planned) [^.;,]{0,80}?\brandomi[sz](?:ed|ation)\b", "", reason, flags=re.I)
            if not re.search(DESIGN["randomized design"], cleaned, re.I):
                design.discard("randomized design")
        # A protocol or review may mention randomized trials other than its own.
        if "randomized design" not in structured_design_labels and design.intersection(
            {"review or synthesis marker", "protocol marker"}
        ):
            title_without_context = re.sub(r"\b(?:review|protocol)\b.*", "", title, flags=re.I)
            if not re.search(DESIGN["randomized design"], title_without_context, re.I):
                design.discard("randomized design")
        tags = affiliations_by_id.get(pid, set())
        org = markers(AFFILIATION, " | ".join(tags)) if pid not in blocked and item["doi_conflict"] == "0" else set()
        text_ai = safe and bool(re.search(AI, f"{title} | {task} | {reason}", re.I))
        decision = ai_decisions.get(pid[1:], {})
        ai_role = decision.get("ai_role", "marker, role unresolved" if text_ai else "no marker, role unknown")
        if text_ai:
            ai_candidates.append({
                "publication_id": pid, "year": year, "receipt": review_row["receipt"],
                "source_url": (review_row["source_urls"] or [""])[0],
                "evidence_locator": review_row.get("evidence_locator", ""),
                "ai_role": ai_role,
                "basis": decision.get("basis", "Title or receipt indicates an AI term. Functional integration is unclear."),
                "primary_page_spot_checked": int(pid in spot_audit),
                "doi": item["doi"],
                "term_matches": " | ".join(sorted({m.group(0).lower() for m in re.finditer(AI, f"{title} | {task} | {reason}", re.I)})),
            })
        populations = {"frozen": True, "assessed": pid in review, "full_text": full,
                       "provisional_advance": advance, "advance_extractable": safe,
                       "affiliation_tags_available": bool(tags) and pid not in blocked and item["doi_conflict"] == "0",
                       "advance_affiliation_tags_available": safe and bool(tags)}
        fields = {
            "frozen": {"flow": [k for k in ("assessed", "full_text", "provisional_advance", "advance_extractable",
                                          "affiliation_tags_available") if populations[k]],
                       "metadata_design_marker": markers(DESIGN, title) if pid not in blocked and item["doi_conflict"] == "0" else set()},
            "assessed": {"access": {review_row.get("source_access", "")}, "route": {review_row.get("decision", "")}},
            "full_text": {"route": {review_row.get("decision", "")}},
            "provisional_advance": {"eligibility_for_extraction": {"extractable" if safe else "hold or DOI conflict"}},
            "advance_extractable": {"application_marker": app or {"unknown or no marker"},
                                    "design_marker": design or {"unknown or no marker"},
                                    "structured_design_marker": structured_design_labels or {"unknown or no marker"},
                                    "design_field_availability": {"field present" if design_fields else "field absent"},
                                    "AI_receipt_signal": {"AI marker" if text_ai else "unknown or no marker"},
                                    "AI_role_from_receipt": {ai_role},
                                    "affiliation_tag_availability": {"tag present" if tags else "tag absent"}},
            "affiliation_tags_available": {"affiliation_marker": org or {"other or unclassified"},
                                          "affiliation_combinations": {" + ".join(sorted(org)) if org else "other or unclassified"}},
            "advance_affiliation_tags_available": {"affiliation_marker": org or {"other or unclassified"},
                                                  "affiliation_combinations": {" + ".join(sorted(org)) if org else "other or unclassified"}},
        }
        for typ, period in period_keys:
            for s in ["ALL", *source]:
                for pop, yes in populations.items():
                    if yes:
                        counts = summary[(typ, period, s, pop)]
                        counts[("flow", "population")] += 1
                        for field, labels in fields[pop].items():
                            counts.update((field, label) for label in labels)
        ledger.append({
            "publication_id": pid, "year": year, "year_conflict": item["year_conflict"],
            "doi_conflict": item["doi_conflict"], "sources": " | ".join(source),
            "source_access": review_row.get("source_access", ""), "decision": review_row.get("decision", ""),
            "receipt": review_row.get("receipt", ""), "receipt_sha256": review_row.get("receipt_sha256", ""),
            "hold_in_latest_register": int(pid in holds), "hold_in_frozen_queue": int(pid in previous_holds),
            "advance_extractable": int(safe), "application_markers": " | ".join(sorted(app)),
            "design_markers": " | ".join(sorted(design)), "structured_design_markers": " | ".join(sorted(structured_design_labels)),
            "design_field_available": int(safe and bool(design_fields)), "AI_receipt_marker": int(text_ai),
            "AI_role_from_receipt": ai_role if safe else "",
            "affiliation_tags_available": int(populations["affiliation_tags_available"]),
            "affiliation_markers": " | ".join(sorted(org)),
        })
    require(len(ledger) == 18976, "Frozen count mismatch")
    require(sum(r["decision"] == "ADVANCE" for r in ledger) == 3460, "Unexpected advance total")
    require({r["publication_id"] for r in ledger} >= set(review), "Queue IDs missing from frozen inventory")
    characteristic_labels = defaultdict(set)
    for (*_, pop), counts in summary.items():
        characteristic_labels[pop].update(counts)
    tidy = []
    for (typ, period, source, denom), counts in sorted(summary.items()):
        N = counts[("flow", "population")]
        for characteristic, label in sorted(characteristic_labels[denom]):
            n = counts[(characteristic, label)]
            tidy.append(dict(period_type=typ, period=period, source=source, denominator=denom,
                             characteristic=characteristic, label=label, n=n, N=N, share=round(n/N, 8)))
    require(set(ai_decisions).issubset({row["publication_id"][1:] for row in ai_candidates}),
            "A coded AI decision lacks a matching lead")
    require(set(spot_audit).issubset({row["publication_id"] for row in ai_candidates}),
            "Source spot audit has an unmatched ID")
    write_csv("mix-summary.csv", tidy)
    write_csv("publication-audit.csv", ledger)
    write_csv("affiliation-source-audit.csv", source_audit)
    write_csv("ai-screening-leads.csv", ai_candidates)
    provenance = {
        "publication_ids": len(ledger), "assessed": len(review),
        "full_text": progress["full_text_read"], "full_text_advance": sum(r["decision"] == "ADVANCE" and r["source_access"] == "FULL_TEXT" for r in ledger),
        "provisional_advance_extractable": sum(r["advance_extractable"] for r in ledger),
        "latest_hold_register_rows": len(holds), "frozen_queue_hold_ids": len(previous_holds),
        "receipt_count": len(progress["wave_and_recovery_receipts_sha256"]),
        "affiliation_tags_available": sum(r["affiliation_tags_available"] for r in ledger),
        "AI_receipt_markers": len(ai_candidates),
        "input_sha256": {str(path.relative_to(ROOT)): sha(path) for path in (
            inventory_path, SNAP / "record_membership.csv", SNAP / "file_manifest.csv",
            WORK / "reading-progress.json", WORK / "assignment-manifest.json", HOLD,
            ai_decisions_path, spot_audit_path
        )},
        "historical_hold_input_sha256": manifest["hold_input_sha256"],
    }
    (HERE / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(provenance, indent=2))


if __name__ == "__main__":
    main()
