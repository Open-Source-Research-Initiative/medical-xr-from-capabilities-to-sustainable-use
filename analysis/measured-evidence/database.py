"""Build and verify the portable Medical XR evidence database using Python 3.12+."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
NULL = r"\N"


def verify(con):
    checks = {
        "SELECT COUNT(*), COUNT(DISTINCT medical_id), COUNT(DISTINCT publication_id) FROM medical_measurements": (215, 215, 115),
        "SELECT COUNT(*), COUNT(DISTINCT m.publication_id) FROM outcome_arm_details d JOIN medical_measurements m USING(medical_id)": (180, 99),
        "SELECT COUNT(*), COUNT(DISTINCT publication_id) FROM medical_measurements WHERE model='Meta Quest 2'": (157, 89),
        "SELECT COUNT(*), COUNT(DISTINCT publication_id) FROM quest2_outcome_progress": (353, 353),
        "SELECT COUNT(*), COUNT(DISTINCT observation_id), COUNT(DISTINCT source_id) FROM commercial_evidence": (208, 208, 42),
        "SELECT COUNT(*), COUNT(DISTINCT e.comparison_id) FROM endpoint_comparisons e JOIN medical_measurements m USING(medical_id) JOIN commercial_evidence b USING(observation_id) WHERE b.matched_model=m.model": (41, 41),
        "SELECT COUNT(*) FROM paired_measurements": (41,),
        "SELECT COUNT(*), COUNT(value) FROM bibliographic_results WHERE series='Yeung 1992–2020'": (373, 370),
        "SELECT COUNT(*) FROM bibliographic_results WHERE series='Follow-up WoS'": (523,),
        "SELECT COUNT(*), COUNT(export_citations) FROM biblio_wos_cohort WHERE primary_window=1": (10277, 8650),
        "SELECT COUNT(*) FROM biblio_vos_terms": (1064,),
        "SELECT COUNT(*) FROM biblio_vos_edges e JOIN biblio_vos_terms a ON a.term_id=e.term_a JOIN biblio_vos_terms b ON b.term_id=e.term_b": (470070,),
        "PRAGMA integrity_check": ("ok",),
    }
    for query, expected in checks.items():
        actual = con.execute(query).fetchone()
        if actual != expected:
            raise ValueError(f"Expected {expected}, found {actual}: {query}")


def load(con):
    manifest = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))
    projections = json.loads((HERE / "projections.json").read_text(encoding="utf-8"))
    if set(manifest) != set(projections):
        raise ValueError("Snapshot and projection inventory differ")
    for name, meta in manifest.items():
        columns = meta["columns"]
        if (not all(re.fullmatch(r"[a-zA-Z_][a-zA-Z_0-9]*", label) for label in [name, *columns])
                or not set(columns.values()) <= {"INTEGER", "REAL", "TEXT"}):
            raise ValueError(f"Invalid schema for {name}")
        path = DATA / (name + ".csv")
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != meta["sha256"]:
                raise ValueError(f"Checksum mismatch for {path.name}")
        fields = ", ".join(f'"{key}" {kind}' for key, kind in columns.items())
        con.execute(f'CREATE TABLE "{name}" ({fields})')
        with path.open(encoding="utf-8", newline="") as stream:
            reader = csv.reader(stream, strict=True)
            if next(reader) != list(columns):
                raise ValueError(f"Header mismatch for {name}")
            rows = ([None if item == NULL else item for item in row] for row in reader)
            placeholders = ",".join("?" for _ in columns)
            con.executemany(f'INSERT INTO "{name}" VALUES ({placeholders})', rows)
        if con.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0] != meta["rows"]:
            raise ValueError(f"Row count mismatch for {name}")
    for table, fields in (("medical_measurements", "medical_id"), ("outcome_arm_details", "medical_id"),
                          ("commercial_evidence", "observation_id"), ("biblio_wos_cohort", "publication_id"),
                          ("biblio_vos_terms", "term_id"), ("quest2_outcome_progress", "publication_id"),
                          ("paired_measurements", "comparison_id")):
        con.execute(f"CREATE UNIQUE INDEX ix_{table} ON {table}({fields})")
    con.execute("CREATE INDEX ix_entity_members ON biblio_entity_members(publication_id,kind)")
    con.commit()
    verify(con)
    print(f"Verified {len(manifest)} tables, {sum(m['rows'] for m in manifest.values()):,} rows")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Rebuild and verify in memory")
    parser.add_argument("--output", type=Path, default=HERE / "medical-xr-public.sqlite")
    args = parser.parse_args()
    if args.check:
        con = sqlite3.connect(":memory:")
        try:
            load(con)
        finally:
            con.close()
        return
    dest = args.output.resolve()
    if dest.exists():
        parser.error(f"Output already exists: {dest}. Choose an unused path with --output.")
    fd, name = tempfile.mkstemp(dir=dest.parent, prefix=".medical-xr-", suffix=".building")
    os.close(fd)
    temporary = Path(name)
    try:
        con = sqlite3.connect(temporary)
        try:
            load(con)
        finally:
            con.close()
        # Reserve the new name exclusively before atomically installing the checked copy.
        with dest.open("xb"):
            pass
        try:
            os.replace(temporary, dest)
        except OSError:
            dest.unlink(missing_ok=True)
            raise
        print(dest)
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
