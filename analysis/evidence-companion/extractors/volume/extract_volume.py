"""Recreate the frozen inventory counts and bounded WoS comparisons (stdlib only)."""
import csv
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path
from unicodedata import normalize

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
SNAP = ROOT / "outputs/Medical-XR-Calibration-and-Full-Screening/shared/snapshot"
REVIEW = ROOT / "work/full-text-review-20261130"
TECH = re.compile(r"\b(?:virtual reality\w*|augmented reality\w*|mixed reality\w*|computer[- ]mediated reality\w*)", re.I)
MED = re.compile(r"\b(?:medic|illness|disease|health|pharma)\w*", re.I)
CITED = re.compile(r"Times Cited in Web of Science Core Collection:\s*(\d+)")
ACCESS = {"UNAVAILABLE": 0, "ABSTRACT_ONLY": 1, "PARTIAL": 2, "FULL_TEXT": 3}
TERMS = {
    "laparoscopic skill": (95, r"laparoscopic skills?"),
    "surgical skill": (190, r"surgical skills?"),
    "surgical training": (195, r"surgical training"),
    "surgical simulation": (103, r"surgical simulations?"),
    "pain": (364, r"pain"),
    "stroke": (319, r"strokes?"),
    "anxiety": (316, r"anxiety"),
    "Parkinson": (258, r"parkinson(?:['’]s)?"),
    "depression": (148, r"depression"),
    "fear": (143, r"fear"),
    "cancer": (117, r"cancers?"),
    "Alzheimer": (113, r"alzheimer(?:['’]s)?"),
    "dementia": (113, r"dementia"),
    "PTSD": (94, r"ptsd|post[- ]?traumatic stress disorder"),
    "mild cognitive impairment": (90, r"mild cognitive impairment"),
    "cerebral palsy": (73, r"cerebral palsy"),
    "traumatic brain injury": (67, r"traumatic brain injur(?:y|ies)"),
    "multiple sclerosis": (54, r"multiple sclerosis"),
    "psychosis": (47, r"psychosis"),
    "obesity": (46, r"obesity"),
}
KEYWORDS = {
    "simulation": 399, "rehabilitation": 357, "education": 263, "training": 259,
    "stroke": 211, "medical education": 209, "laparoscopy": 145,
    "parkinson's disease": 126, "technology": 109, "surgery": 104
}


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        yield from csv.DictReader(handle)


def write_csv(name, rows):
    with (OUT / name).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerows(rows)


def read_json(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_ris(path):
    tags, last = defaultdict(list), None
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        match = re.match(r"^([A-Z0-9]{2})  -\s*(.*)$", line)
        if not match:
            if line.strip() and last and tags[last]:
                tags[last][-1] += " " + line.strip()
            continue
        last, value = match.groups()
        if last == "ER":
            yield tags
            tags, last = defaultdict(list), None
        else:
            tags[last].append(value)
    assert not tags, f"Unclosed RIS record in {path}"


def receipts():
    checkpoint = read_json(REVIEW / "reading-progress.json")
    ordered = sorted(checkpoint["wave_and_recovery_receipts_sha256"].items(),
                     key=lambda item: (item[0].startswith("recovery"), item[0]))
    assignment_path = REVIEW / "assignment-manifest.json"
    assignment = read_json(assignment_path)
    lane_for_id = {}
    for lane in ("sol", "terra"):
        queue_path = REVIEW / f"{lane}-queue.csv"
        assert sha(queue_path) == assignment["files_sha256"][queue_path.name]
        for row in read_csv(queue_path):
            pid = row["publication_id"]
            assert pid not in lane_for_id
            lane_for_id[pid] = lane
    states, first_full, checkpoints = {}, {}, []
    for rel, digest in ordered:
        path = REVIEW / rel
        assert sha(path) == digest, path
        receipt = read_json(path)
        is_wave = rel.startswith("wave")
        assert not is_wave or sha(assignment_path) == receipt["assignment_manifest_sha256"]
        for item in receipt["results"]:
            pid, access = item["publication_id"], item["source_access"]
            assert pid in lane_for_id
            assert (pid not in states) == is_wave
            previous = states[pid]["source_access"] if not is_wave else "UNAVAILABLE"
            if previous != "FULL_TEXT" and ACCESS[access] >= ACCESS[previous]:
                states[pid] = item
                if access == "FULL_TEXT":
                    first_full[pid] = rel
        checkpoints.append([rel, len(states), len(first_full)])
    assert set(lane_for_id) == set(states)
    assert len(states) == checkpoint["assessed"] == checkpoint["total_queued"] == 7873
    assert len(first_full) == checkpoint["full_text_read"] == 5177
    assert Counter(item["decision"] for item in states.values()) == checkpoint["decision_counts"]
    earlier = {pid for pid, path in first_full.items()
               if (path.startswith("wave") and int(path.split("/")[0][-2:]) <= 76)
               or (path.startswith("recovery") and int(path.split("/")[0][-2:]) <= 50)}
    assert len(earlier) == 5003
    write_csv("reading_checkpoints.csv", [["receipt", "assessed", "full_text_read"], *checkpoints])
    return states, first_full, checkpoints, earlier


def main():
    inventory_path = SNAP / "provisional_publications.csv"
    assert sha(inventory_path) == "2b4eb990d6d03a6682e8133f19f0b39e144af887fba7a745a8c8040306c28d13"
    inventory = {row["publication_id"]: row for row in read_csv(inventory_path)}
    assert len(inventory) == 18976
    states, first_full, checkpoints, earlier = receipts()
    by_file = defaultdict(dict)
    memberships = defaultdict(list)
    for row in read_csv(SNAP / "record_membership.csv"):
        memberships[row["publication_id"]].append(row)
        if row["source"] == "Web of Science":
            by_file[row["source_filename"]][int(row["source_ordinal"])] = row

    wos = defaultdict(list)
    field_audit, ris_tags = [], Counter()
    for item in read_csv(SNAP / "file_manifest.csv"):
        filename = item["filename"]
        if filename not in by_file:
            continue
        path = ROOT / "Meta Analysis Exports" / filename
        assert sha(path) == item["sha256"], path
        rows = list(read_ris(path))
        assert len(rows) == int(item["records"]) == len(by_file[filename])
        field_counts = Counter()
        for ordinal, tags in enumerate(rows, 1):
            member = by_file[filename][ordinal]
            accessions = json.loads(member["accessions_json"])
            assert len(tags["AN"]) == 1 and tags["AN"][0].casefold() in accessions, (filename, ordinal, accessions)
            assert tags["PY"] == [member["year"]]
            title = " ".join(tags["TI"])
            abstract = " ".join(tags["AB"])
            keywords = tags["KW"]
            citation = next((int(match[1]) for note in tags["N1"] if (match := CITED.match(note))), None)
            ris_tags.update(tag for tag, values in tags.items() if any(values))
            field_counts.update(tag for tag, value in [("title", title), ("abstract", abstract),
                                ("keywords", keywords), ("document_type", tags["TY"])] if value)
            field_counts["citations"] += citation is not None
            wos[member["publication_id"]].append({
                "record_id": member["record_id"], "year": int(member["year"]), "abstract": abstract,
                "title": title, "keywords": keywords, "citation": citation,
                "ty": tags["TY"], "accession": tags["AN"][0]
            })
        field_audit.append([filename, len(rows), *(field_counts[x] for x in
                            ("title", "abstract", "keywords", "document_type", "citations"))])
    write_csv("wos_field_coverage.csv", [["filename", "records", "title", "abstract", "ris_kw", "ris_ty", "wos_citations"], *field_audit])
    write_csv("wos_ris_tags.csv", [["tag", "records_with_nonempty_tag"], *sorted(ris_tags.items())])

    annual, per_pub, doc_counts, term_counts = Counter(), [], Counter(), Counter()
    year_conflicts, citation_conflicts = 0, 0
    missing_by_source, intersections = Counter(), Counter()
    citation_years = defaultdict(list)
    for pid, row in inventory.items():
        group_year = int(row["year"]) if row["year"] else 0
        sources = set(json.loads(row["source_memberships_json"]))
        assert sources == {r["source"] for r in memberships[pid]}
        assert (pid in wos) == ("Web of Science" in sources)
        intersections[" + ".join(sorted(sources))] += 1
        strata = ["inventory", *sorted(sources)]
        if pid in states:
            strata.append("queue")
            strata.append("queue_" + states[pid]["decision"].lower())
        if pid in earlier:
            strata.append("full_text_read_earlier")
        if pid in first_full:
            strata.append("full_text_read")
        if row["year_conflict"] in ("1", "true", "True"):
            strata.append("group_year_conflict")
        for source in sources:
            source_years = sorted({int(r["year"]) for r in memberships[pid] if r["source"] == source and r["year"]})
            source_year = source_years[0] if len(source_years) == 1 else 0
            annual[source_year, source + "_source_year"] += 1
            if len(source_years) > 1:
                missing_by_source[source + "_conflicting_years"] += 1
        for stratum in strata:
            annual[group_year, stratum] += 1
        if pid not in wos:
            continue
        records = wos[pid]
        years = {r["year"] for r in records}
        year_conflicts += len(years) > 1
        source_year = next(iter(years)) if len(years) == 1 else 0
        # A single record must have both concepts. Do not combine different source records.
        texts = [" ".join((r["title"], r["abstract"])) for r in records]
        kw_texts = [" ".join((text, *r["keywords"])) for text, r in zip(texts, records)]
        lexical_ta = any(TECH.search(text) and MED.search(text) for text in texts)
        lexical_tak = any(TECH.search(text) and MED.search(text) for text in kw_texts)
        assert not lexical_ta or lexical_tak
        annual[source_year, "WoS_title_abstract"] += lexical_ta
        annual[source_year, "WoS_title_abstract_RIS_KW"] += lexical_tak
        types = {tag for r in records for tag in r["ty"]}
        doc_counts.update(types)
        cites = {r["citation"] for r in records if r["citation"] is not None}
        citation_conflicts += len(cites) > 1
        if len(cites) == 1:
            citation_years[source_year].append(next(iter(cites)))
        per_pub.append([pid, group_year, source_year, len(records), len({r["accession"] for r in records}),
                        int(lexical_ta), int(lexical_tak), int(any(r["abstract"] for r in records)),
                        int(any(r["keywords"] for r in records)), "|".join(sorted(types)),
                        next(iter(cites)) if len(cites) == 1 else "", int(len(cites) > 1)])
        normalized_keywords = {normalize("NFKC", kw).casefold().strip().replace("’", "'")
                               for r in records for kw in r["keywords"]}
        subsets = ["all_WoS"] + (["2021_2025_WoS"] if 2021 <= source_year <= 2025 else [])
        for subset in subsets:
            term_counts[subset, "denominator", "all"] += 1
            term_counts[subset, "denominator", "abstract_present"] += any(r["abstract"] for r in records)
            term_counts[subset, "denominator", "keyword_present"] += bool(normalized_keywords)
            term_counts[subset, "denominator", "citation_present_unambiguous"] += len(cites) == 1
            for term, (_, pattern) in TERMS.items():
                term_counts[subset, "title_abstract", term] += any(
                    re.search(r"\b(?:" + pattern + r")\b", text, re.I) is not None for text in texts)
            for term in KEYWORDS:
                term_counts[subset, "RIS_KW", term] += term in normalized_keywords

    all_strata = sorted({stratum for _, stratum in annual})
    annual_rows = []
    for year in sorted({year for year, _ in annual}):
        name = ("unknown_or_source_year_conflict" if year == 0 else
                "calendar_2021_2025" if 2021 <= year <= 2025 else "edge")
        annual_rows.extend([year, name, stratum, annual[year, stratum]] for stratum in all_strata)
    write_csv("annual_counts.csv", [["year", "bin", "stratum", "publications"], *annual_rows])
    write_csv("wos_publications.csv", [["publication_id", "inventory_year", "wos_year", "wos_ris_records",
              "wos_accessions", "literal_title_abstract", "literal_title_abstract_ris_kw", "abstract_present",
              "ris_kw_present", "ris_types", "wos_citation_count", "wos_citation_conflict"], *per_pub])
    write_csv("wos_document_types.csv", [["ris_ty", "publications_with_tag", "denominator"],
                                       *[[ty, count, len(wos)] for ty, count in doc_counts.most_common()]])
    write_csv("wos_citations_by_year.csv", [["wos_year", "groups", "groups_with_citations",
              "groups_without_citations", "zero_citation_groups", "total_citations_observed", "mean_citations_observed"],
              *[[year, annual[year, "Web of Science_source_year"], len(values),
                 annual[year, "Web of Science_source_year"] - len(values), values.count(0), sum(values),
                 sum(values) / len(values)] for year, values in sorted(citation_years.items())]])
    results = []
    for subset in ("all_WoS", "2021_2025_WoS"):
        n = term_counts[subset, "denominator", "all"]
        for field, terms, threshold in [("title_abstract", TERMS, .005), ("RIS_KW", KEYWORDS, .001)]:
            cutoff = math.ceil(threshold * n)
            coverage = term_counts[subset, "denominator", "abstract_present" if field == "title_abstract" else "keyword_present"]
            for term, value in terms.items():
                yeung = value[0] if isinstance(value, tuple) else value
                count = term_counts[subset, field, term]
                results.append([subset, field, term, count, n, coverage, count / n, cutoff, int(count >= cutoff),
                                yeung, 8399, yeung / 8399])
    write_csv("yeung_term_comparison.csv", [["subset", "field", "term", "publications", "denominator",
              "publications_with_field", "share", "threshold_n", "meets_threshold",
              "yeung_publications", "yeung_denominator", "yeung_share"], *results])
    write_csv("source_intersections.csv", [["memberships", "publications"], *intersections.most_common()])
    summary = {
        "inventory": len(inventory), "records": sum(map(len, memberships.values())),
        "wos_records": sum(map(len, wos.values())), "wos_groups": len(wos),
        "wos_year_conflicts": year_conflicts, "wos_citation_conflicts": citation_conflicts,
        "source_year_conflicts": dict(missing_by_source),
        "reading_checkpoints_near_5003": [row for row in checkpoints if 4950 <= row[2] <= 5050],
        "reading_checkpoint_waves_01_76_recoveries_01_50": len(earlier),
        "additional_full_text_read": len(first_full.keys() - earlier),
        "reading_checkpoint_latest": checkpoints[-1],
        "term_denominators": {f"{s}_{term}": n for (s, field, term), n in term_counts.items() if field == "denominator"},
    }
    (OUT / "validation.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
