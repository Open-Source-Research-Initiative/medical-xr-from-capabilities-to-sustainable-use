"""Export the inspected research relations from the project database as portable CSV."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import sqlite3

HERE = Path(__file__).resolve().parent
NULL = r"\N"


def term_key(kind, label):
    return kind + "#" + hashlib.sha256(label.encode("utf-8")).hexdigest()


def public_vocabulary(con):
    # Sub-threshold RIS labels and malformed abstract tokens can contain long source fragments.
    # A stable key preserves every membership, ranking and frequency across related tables.
    keywords = {r[0] for r in con.execute("SELECT keyword FROM biblio_keyword_stats WHERE publications>=11")
                if len(r[0]) <= 80 and not re.search(r"@|https?[:/]|www\.", r[0], re.I)}
    phrases = {r[0] for r in con.execute("SELECT term FROM biblio_vos_terms")}
    trend_labels = {r[0] for r in con.execute(
        "SELECT entity FROM bibliographic_results WHERE analysis='Abstract trend topics'")}
    words = {w.casefold() for phrase in phrases | keywords for w in phrase.split()
             if re.fullmatch(r"[A-Za-z][A-Za-z-]{0,29}", w)}
    return {"word": words | trend_labels, "keyword": keywords}


def export(source, destination):
    statements = json.loads((HERE / "projections.json").read_text(encoding="utf-8"))
    destination.mkdir(parents=True, exist_ok=True)
    catalog = {}
    con = sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        vocabulary = public_vocabulary(con)
        for name, select in statements.items():
            header = [col[0] for col in con.execute(select + " LIMIT 0").description]
            # Sort on the complete selected row to make the snapshot independent of query plans.
            order = ",".join(str(i + 1) for i in range(len(header)))
            rows = con.execute(select + " ORDER BY " + order)
            path = destination / (name + ".csv")
            kinds = [set() for _ in header]
            count = 0
            with path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream, lineterminator="\n")
                writer.writerow(header)
                for row in rows:
                    values = []
                    for column, types, value in zip(header, kinds, row):
                        if value is None:
                            values.append(NULL)
                        else:
                            types.add(type(value))
                            if isinstance(value, str):
                                if name in {"biblio_abstract_words", "biblio_abstract_trends"} and column == "word":
                                    if value not in vocabulary["word"]:
                                        value = term_key("word", value)
                                if name in {"biblio_ris_keywords", "biblio_keyword_stats", "biblio_keyword_ranks",
                                            "biblio_keyword_edges"} and column in {"keyword", "keyword_1", "keyword_2"}:
                                    if value not in vocabulary["keyword"]:
                                        value = term_key("keyword", value)
                                value = value.replace("\r\n", "\n").replace("\r", "\n")
                                if value == NULL or "\0" in value:
                                    raise ValueError(f"Reserved text in {name}")
                            values.append(value)
                    writer.writerow(values)
                    count += 1
            types = []
            for col, distinct in zip(header, kinds):
                if distinct <= {int, float} and distinct:
                    types.append("REAL" if float in distinct else "INTEGER")
                elif not distinct or distinct == {str}:
                    types.append("TEXT")
                else:
                    raise ValueError(f"Mixed storage classes in {name}.{col}: {distinct}")
            catalog[name] = dict(columns=dict(zip(header, types)), rows=count,
                                 sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    finally:
        con.close()
    (destination / "manifest.json").write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8",
                                              newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    export(args.source, args.destination)
