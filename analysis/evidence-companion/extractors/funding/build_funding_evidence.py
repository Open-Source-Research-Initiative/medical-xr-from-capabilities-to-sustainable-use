"""Rebuild the Q7 CSVs from verified primary-source transcriptions and frozen records."""
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SNAPSHOT = ROOT / "outputs/Medical-XR-Calibration-and-Full-Screening/shared/snapshot"
REVIEWS = ROOT / "work/full-text-review-20261130"
CHECKPOINT = ROOT / "work/osri-wave81-publication-20261201/data/runs/2026-12-01/full-text-checkpoint.json"

SEC = "https://www.sec.gov/Archives/edgar/data/1326801/"
EARLY = SEC + "000132680123000013/R91.htm"
LATE = SEC + "000162828026003942/meta-20251231.htm"
INTERIM = SEC + "000162828026066773/meta-20260930.htm"


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def write_csv(name, columns, rows):
    with (HERE / name).open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(columns.split(","))
        writer.writerows(rows)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def company_series():
    observations = [
        (2020, 1139, -6623, EARLY),
        (2021, 2274, -10193, EARLY),
        (2022, 2159, -13717, EARLY),
        (2023, 1896, -16120, LATE),
        (2024, 2146, -17729, LATE),
        (2025, 2207, -19193, LATE),
    ]
    write_csv(
        "company_year_series.csv",
        "company,segment,fiscal_year,revenue_usd_m,operating_income_loss_usd_m,source_url,source_locator",
        [("Meta Platforms", "Reality Labs", year, rev, loss, url,
          "Segment and Geographical Information, Reality Labs")
         for year, rev, loss, url in observations],
    )
    write_csv(
        "company_interim_comparison.csv",
        "company,segment,period_start,period_end,revenue_usd_m,operating_income_loss_usd_m,source_url",
        [("Meta Platforms", "Reality Labs", "2025-01-01", "2025-09-30", 1252, -13171, INTERIM),
         ("Meta Platforms", "Reality Labs", "2026-01-01", "2026-09-30", 1276, -12775, INTERIM)],
    )


def checkpoint_receipts():
    frozen = json.loads(CHECKPOINT.read_bytes())
    latest = json.loads((REVIEWS / "reading-progress.json").read_bytes())
    levels = {"UNAVAILABLE": 0, "ABSTRACT_ONLY": 1, "PARTIAL": 2, "FULL_TEXT": 3}
    manifest = latest["wave_and_recovery_receipts_sha256"]
    sealed = frozen["verified_receipts"]
    evidence = {}
    for kind, count in (("wave", sealed["waves"]), ("recovery", sealed["recoveries"])):
        for number in range(1, count + 1):
            relative = f"{kind}-{number:02d}/review-receipt.json"
            path = REVIEWS / relative
            assert digest(path) == manifest[relative], relative
            for row in json.loads(path.read_bytes())["results"]:
                pid = row["publication_id"]
                row = {**row, "receipt": relative}
                if kind == "wave":
                    assert pid not in evidence, pid
                    evidence[pid] = row
                    continue
                old = evidence[pid]["source_access"]
                if old != "FULL_TEXT" and levels[row["source_access"]] >= levels[old]:
                    evidence[pid] = row
    assert len(evidence) == frozen["assessed"]
    assert sum(r["source_access"] == "FULL_TEXT" for r in evidence.values()) == frozen["full_text_read"]
    assert Counter(r["decision"] for r in evidence.values()) == frozen["decision_counts"]
    return evidence


def project_links(inventory, evidence):
    # Empty numeric fields mean no project-specific amount was verified.
    cordis = "https://cordis.europa.eu/project/id/951930"
    game_award = "https://www.oxfordhealth.nhs.uk/wp-content/uploads/2021/01/24_BOD_RD-Board-Report-March-2021-V13-JG-MH-approved-070421.pdf#page=33"
    game = ("II-C7-0117-20001", "gameChange", "public_grant",
            "NIHR Invention for Innovation (i4i)", "Oxford Health NHS Foundation Trust and University of Oxford project team",
            "", "", "GBP", "", 4000000, "Approximate award, reported by University of Oxford for 2018",
            "Oxford VR", "Clinical VR software development collaborator and commercial licensee",
            game_award, "https://www.psych.ox.ac.uk/files/about/annual-report-2019-2020/view#page=5")
    ease = ("NCT04415177", "EaseVRx chronic low-back pain trial", "vendor_funded_trial",
            "AppliedVR, Inc.", "AppliedVR and collaborating investigators",
            "", "", "", "", "", "Trial costs and committed amounts unverified",
            "AppliedVR", "Sponsor, device and software developer, investigator affiliation and follow-up funder",
            "https://clinicaltrials.gov/study/NCT04415177",
            "https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfpmn/denovo.cfm?ID=DEN210014")
    rows = [
        (("951930", "SOCRATES", "public_grant", "European Commission Horizon 2020",
          "Virtual Bodyworks SL (coordinator); Reichman University; Vall d'Hebron Research Institute; Maastricht University",
          "2020-09-01", "2023-08-31", "EUR", 1985395, 1748207.50,
          "EU contribution is project-wide; coordinator net EU contribution EUR 553437.50",
          "Virtual Bodyworks SL; Meta", "Virtual Bodyworks coordinated the public grant; Meta Quest 2 was used",
          cordis, "https://about.fb.com/news/2020/09/introducing-oculus-quest-2-the-next-generation-of-all-in-one-vr/amp/"),
         "10.2196/51558", "2024-04-05", "https://www.jmir.org/2024/1/e51558/",
         "Acknowledgments identify award 951930. Methods name the Quest 2."),
        (game, "10.1080/24735132.2021.1885889", "2021-02-26",
         "https://doi.org/10.1080/24735132.2021.1885889",
         "Funding names II-C7-0117-20001; Acknowledgments list Oxford VR as project partner."),
        (game, "10.2196/34225", "2022-04-12", "https://formative.jmir.org/2022/4/e34225/",
         "Acknowledgments name II-C7-0117-20001; inpatient implementation study of gameChange."),
        (ease, "10.2196/26292", "2021-02-22", "https://www.jmir.org/2021/2/e26292/",
         "Trial registration names NCT04415177. Author affiliations and competing interests name AppliedVR."),
        (ease, "10.1136/rapm-2022-104093", "2022-11-25", "https://pmc.ncbi.nlm.nih.gov/articles/PMC11103290/",
         "Funding statement names AppliedVR. Methods cite the 8-week randomized trial as its parent cohort. Same trial, 18-month follow-up."),
        (("2022 AR/VR Policy Research RFP (APAC)", "Tribal Warrior VR wellbeing protocol", "vendor_cash_gift",
          "Meta Australia", "Jasper Garay, University of Sydney research team; Tribal Warrior led project governance",
          "", "", "", "", "", "2022 RFP; exact amount, formal payee and award period unverified",
          "Meta Australia; Phoria; Studio Gilay", "Meta made an unrestricted gift; Phoria and Studio Gilay co-developed the application",
          "https://www.aph.gov.au/DocumentStore.ashx?id=f83ad241-744f-40cc-85fc-8e673624e2a9&subId=741517#page=8",
          "https://lead.hku.hk/en/article/2022/06/hku-meta-announce-request-for-proposals-for-arvr-policy-research-in-the-asia-pacific-region/"),
         "10.2196/88001", "2026-06-15", "https://www.researchprotocols.org/2026/1/e88001",
         "Funding and conflicts disclosures describe an unrestricted gift and state Meta had no role in study design, collection, analysis, interpretation, or writing. Meta's Parliament submission corroborates its 2022 commission of Garay in the same research area."),
        (("Digital Twin Universities Program 2022–2023", "Michigan State VR dissection preparation", "vendor_linked_in_kind",
          "Michigan State University Office of the Provost and Department of Physiology (study funding)",
          "Michigan State University", "", "", "", "", "", "No cash or donated equipment value verified",
          "VictoryXR; Meta", "VictoryXR donated some headsets through its program with Meta",
          "", "https://about.fb.com/news/2023/09/metaverse-technologies-education-opportunities/amp/"),
         "10.1152/advan.00170.2024", "2025-05-16", "https://journals.physiology.org/doi/full/10.1152/advan.00170.2024",
         "Publisher Grants statement distinguishes the institution's financial support from partner headset donations. Undergraduate physiology study."),
    ]
    by_doi = defaultdict(set)
    for row in inventory:
        for doi in json.loads(row["dois_json"]):
            by_doi[doi.casefold()].add(row["publication_id"])
    output = []
    for project, doi, date, url, support in rows:
        matched = by_doi[doi.casefold()]
        assert len(matched) == 1, (doi, matched)
        pid, = matched
        status = evidence.get(pid, {})
        output.append((*project, pid, doi, date, url, support, status.get("decision", "NOT_QUEUED"),
                       status.get("source_access", ""), status.get("receipt", "")))
    write_csv(
        "project_publication_links.csv",
        "award_id,project,support_type,funder,recipient,project_start,project_end,currency,total_cost,public_contribution,amount_basis,vendor,vendor_role,award_url,context_url,paper_id,doi,published,paper_url,evidence,checkpoint_decision,checkpoint_source_access,checkpoint_receipt",
        output,
    )


def coverage(inventory, evidence):
    files = read_csv(SNAPSHOT / "file_manifest.csv")
    members = read_csv(SNAPSHOT / "record_membership.csv")
    id_by_record = {row["record_id"]: row["publication_id"] for row in members}
    assert len(id_by_record) == len(members) == sum(int(row["records"]) for row in files)
    tags = {"FU", "FX"}
    found = defaultdict(set)
    report = []
    for row in files:
        path = ROOT / "Meta Analysis Exports" / row["filename"]
        raw = path.read_bytes()
        assert hashlib.sha256(raw).hexdigest() == row["sha256"], path
        ordinal = 0
        per_file = Counter()
        in_record = False
        for line in raw.decode(row["encoding"]).splitlines():
            match = re.match(r"^([A-Z0-9]{2})\s{2}-\s?(.*)$", line)
            if not match:
                continue
            tag, value = match.groups()
            if tag == "TY":
                in_record = True
                ordinal += 1
                record_tags = set()
            if tag in tags and in_record and value.strip():
                record_tags.add(tag)
            if tag == "ER" and in_record:
                per_file.update(record_tags)
                if record_tags:
                    record = f"{row['file_id']}-R{ordinal:06d}"
                    for key in (*record_tags, "FU or FX"):
                        found[key].add(record)
                in_record = False
        assert ordinal == int(row["records"]), (path, ordinal)
        manifest_tags = json.loads(row["records_with_each_nonempty_tag"])
        for tag in sorted(tags):
            assert manifest_tags.get(tag, 0) == per_file[tag], (path, tag, per_file[tag])
        report.append(("RIS export", row["filename"], "record", ordinal, per_file["FU"], per_file["FX"],
                       sum(record.startswith(row["file_id"] + "-") for record in found["FU or FX"])))

    publication_tags = {key: {id_by_record[record] for record in ids} for key, ids in found.items()}
    inventory_ids = {row["publication_id"] for row in inventory}
    scopes = {
        "Frozen inventory": inventory_ids,
        "Sealed reading queue": set(evidence),
        "Sealed FULL_TEXT subset": {pid for pid, row in evidence.items() if row["source_access"] == "FULL_TEXT"},
        "Sealed ADVANCE subset": {pid for pid, row in evidence.items() if row["decision"] == "ADVANCE"},
    }
    for scope, ids in scopes.items():
        report.append((scope, "linked to source-record RIS tags", "publication ID", len(ids),
                       *(len(publication_tags[key] & ids) for key in ("FU", "FX", "FU or FX"))))
    report.append(("All frozen RIS exports", "all source files", "record", len(members),
                   *(len(found[key]) for key in ("FU", "FX", "FU or FX"))))
    write_csv("funding_metadata_coverage.csv", "scope,source,unit,denominator,FU_nonempty,FX_nonempty,FU_or_FX_nonempty", report)

    fields = Counter(key for row in evidence.values() for key in row)
    funding_key = re.compile(r"fund|grant|sponsor|acknowledg|donat|in_kind", re.I)
    schemas = [(key, len(evidence), count, int(bool(funding_key.search(key)))) for key, count in sorted(fields.items())]
    write_csv("receipt_field_coverage.csv", "field,receipt_rows,key_present,funding_related_name", schemas)


def main():
    inventory_path = SNAPSHOT / "provisional_publications.csv"
    assert digest(inventory_path) == "2b4eb990d6d03a6682e8133f19f0b39e144af887fba7a745a8c8040306c28d13"
    inventory = read_csv(inventory_path)
    evidence = checkpoint_receipts()
    company_series()
    project_links(inventory, evidence)
    coverage(inventory, evidence)


if __name__ == "__main__":
    main()
