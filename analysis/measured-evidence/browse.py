"""Browse the public Medical XR measured-evidence database in a read-only desktop window."""

import argparse
from pathlib import Path
import re
import sqlite3
import sys
from urllib.parse import urlsplit
import webbrowser


DATABASE = Path(__file__).resolve().with_name("medical-xr-public.sqlite")
PAGE_SIZE = 75
MODELS = "Headset coverage"
EXTERNAL = "External measurements"
PAIRED = "Compared measurements"
HEALTH = "Healthcare measurements"
FAMILY = "Headset family context"
YEUNG = "Yeung bibliographic results"
FOLLOWUP = "Follow-up WoS indicators"
QUEST_PROGRESS = "Quest 2 outcome review"
BIBLIOGRAPHIC_SERIES = {YEUNG: "Yeung 1992–2020", FOLLOWUP: "Follow-up WoS"}
MODES = (MODELS, PAIRED, HEALTH, QUEST_PROGRESS, EXTERNAL, FAMILY, YEUNG, FOLLOWUP)
HEADERS = {
    MODELS: ("Headset model", "Medical reports", "External sources", "Measurements"),
    EXTERNAL: ("External source", "Device", "Measurement", "Value"),
    PAIRED: ("Headset", "Comparison type", "External measurement", "Medical measurement"),
    HEALTH: ("Publication", "Headset", "Healthcare measurement", "Value"),
    FAMILY: ("Medical family label", "Device tested externally", "External measurement", "Value"),
    YEUNG: ("Analysis", "Entity", "Indicator", "Value"),
    FOLLOWUP: ("Analysis", "Entity", "Indicator", "Value"),
    QUEST_PROGRESS: ("Publication", "Extraction stage", "Extracted values", "Article title"),
}


def connect(path):
    con = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA query_only=ON")
    return con


def terms(query):
    """Accept ordinary words and double-quoted phrases, including punctuation."""
    return [phrase or word for phrase, word in re.findall(r'"([^"]+)"|([^\s"]+)', query)]


def search(con, mode, query="", offset=0, exact_model=False):
    query = query.strip()
    args = []
    condition = ""
    order = ""

    def contains(columns):
        if not query:
            return ""
        tokens = terms(query)
        args.extend(tokens)
        text = " || ' ' || ".join(f"COALESCE({col}, '')" for col in columns)
        return " AND ".join(f"instr(lower({text}), lower(?))" for _ in tokens)

    if mode == MODELS:
        sql = """SELECT model, medical_publications, external_sources, external_observations
                 FROM model_evidence_coverage"""
        condition = contains(["model"])
        order = "medical_publications DESC, model"
    elif mode == PAIRED:
        sql = """SELECT model, comparison_kind,
                        external_metric || ' — ' || external_value || ' ' || external_unit AS external_measurement,
                        medical_metric || ' — ' || medical_value || ' ' || medical_unit AS medical_measurement,
                        comparison_id, interpretation, source_id, external_title, external_condition,
                        external_locator, external_url, external_caveat, publication_id, medical_title,
                        medical_statistic, medical_context, medical_locator, medical_url, medical_limitation,
                        human_verification, external_source_type, medical_id
                 FROM paired_measurements"""
        if query and exact_model:
            condition, args = "model = ?", [query]
        else:
            condition = contains(["model", "comparison_id", "comparison_kind", "source_id", "publication_id",
                                  "external_title", "medical_title", "external_metric", "medical_metric",
                                  "external_condition", "medical_context"])
        order = "model, comparison_id"
    elif mode == HEALTH:
        sql = """SELECT publication_id, model, medical_metric, medical_value || ' ' || medical_unit AS measurement,
                        medical_id, medical_title, domain, medical_statistic, medical_context, medical_locator,
                        medical_url, medical_limitation, human_verification FROM medical_measurements"""
        if query and exact_model:
            condition, args = "model = ?", [query]
        else:
            condition = contains(["publication_id", "medical_id", "model", "medical_title", "domain",
                                  "medical_metric", "medical_statistic", "medical_context"])
        order = "model, publication_id, medical_id"
    elif mode == FAMILY:
        sql = """SELECT medical_family_label, device, metric, value || ' ' || unit AS measurement,
                        source_id, condition, locator, url, scope, title, caveat FROM commercial_family_context"""
        condition = contains(["medical_family_label", "source_id", "title", "device", "metric", "condition"])
        order = "medical_family_label, source_id, device, metric, condition, value"
    elif mode in BIBLIOGRAPHIC_SERIES:
        sql = """SELECT analysis, entity, indicator,
                        coalesce(trim(CAST(value AS TEXT) || ' ' || coalesce(unit, '')), 'Unavailable') AS measurement,
                        series, denominator, scope, method, source_locator, source_url
                 FROM bibliographic_results"""
        condition, args = "series = ?", [BIBLIOGRAPHIC_SERIES[mode]]
        keywords = contains(["analysis", "entity", "indicator", "unit", "scope", "method"])
        if keywords:
            condition += " AND " + keywords
        order = "analysis, entity, indicator, scope, value, source_locator"
        if query:
            order = "CASE WHEN entity = ? COLLATE NOCASE THEN 0 ELSE 1 END, " + order
            args.append(query.strip('"'))
    elif mode == QUEST_PROGRESS:
        sql = """SELECT publication_id, stage, extracted_values, title, doi, deferral_reason,
                        indexed_body FROM quest2_outcome_progress"""
        condition = contains(["publication_id", "stage", "title", "doi", "deferral_reason"])
        order = """CASE stage WHEN 'Added this round' THEN 1 WHEN 'Extracted previously' THEN 2
                   WHEN 'Deferred after review' THEN 3 ELSE 4 END, publication_id"""
    elif mode == EXTERNAL:
        sql = """SELECT source_id, device, metric, CAST(value AS TEXT) || ' ' || unit AS measurement,
                        title, year, source_type, url, condition, locator, caveat, matched_model,
                        authors, organization, design, disclosure, human_verification, model_link_scope
                 FROM commercial_evidence"""
        if query and exact_model:
            condition = "matched_model = ?"
            args = [query]
        else:
            condition = contains(["source_id", "device", "metric", "title", "source_type",
                                  "condition", "matched_model"])
        order = "title, device, metric, condition, value"
    else:
        raise ValueError(mode)

    if condition:
        sql += " WHERE " + condition
    sql += " ORDER BY " + order + " LIMIT ? OFFSET ?"
    return con.execute(sql, [*args, PAGE_SIZE + 1, offset]).fetchall()


def outcome_details(con, medical_id):
    arm = con.execute("""SELECT arm, timepoint, n_analyzed, n_unit, comparator, comparator_value, comparator_n
                         FROM outcome_arm_details WHERE medical_id=?""", (medical_id,)).fetchone()
    if arm is None:
        return []
    n = " ".join(str(arm[k]) for k in ("n_analyzed", "n_unit") if arm[k] is not None)
    return [("Medical study arm", arm["arm"]), ("Medical time point", arm["timepoint"]),
            ("Analyzed sample", n), ("Medical comparator", arm["comparator"]),
            ("Comparator value", arm["comparator_value"]), ("Comparator sample size", arm["comparator_n"])]


def details(con, mode, row):
    if mode == MODELS:
        return list(zip(HEADERS[mode], row))
    if mode == PAIRED:
        pairs = [(label, row[key]) for key, label in (
            ("model", "Headset model"), ("comparison_kind", "Comparison type"),
            ("external_measurement", "External measurement"), ("medical_measurement", "Medical measurement"),
            ("medical_statistic", "Medical statistic"), ("interpretation", "Interpretation"),
            ("external_title", "External study"), ("source_id", "External source ID"), ("external_source_type", "External source type"),
            ("external_condition", "External test conditions"), ("external_locator", "External evidence locator"),
            ("external_caveat", "Limits of the external measurement"), ("external_url", "External study link"),
            ("medical_title", "Medical study"), ("publication_id", "Medical publication ID"),
            ("medical_context", "Medical study conditions"), ("medical_locator", "Medical evidence locator"),
            ("medical_limitation", "Limits of the medical measurement"), ("medical_url", "Medical study link"),
            ("human_verification", "Medical extraction human verification"),
            ("comparison_id", "Comparison ID"))]
        pairs[5:5] = outcome_details(con, row["medical_id"])
        return pairs
    if mode == FAMILY:
        return [(label, row[key]) for key, label in (
            ("medical_family_label", "Family label in medical reports"), ("device", "Device tested externally"),
            ("scope", "Scope of the family link"), ("metric", "External metric"),
            ("measurement", "External value"), ("condition", "External test conditions"),
            ("caveat", "Limits of the external measurement"), ("title", "External study"), ("source_id", "External source ID"),
            ("locator", "External evidence locator"), ("url", "External study link"))]
    if mode == HEALTH:
        pairs = [(label, row[key]) for key, label in (
            ("medical_metric", "Healthcare measurement"), ("measurement", "Value"), ("medical_statistic", "Statistic"),
            ("medical_title", "Medical study"), ("publication_id", "Medical publication ID"),
            ("model", "Headset"), ("domain", "Evidence domain"), ("medical_context", "Medical study conditions"),
            ("medical_locator", "Medical evidence locator"), ("medical_limitation", "Limits of the medical measurement"),
            ("human_verification", "Human verification"), ("medical_url", "Medical study link"),
            ("medical_id", "Medical measurement ID"))]
        pairs[3:3] = outcome_details(con, row["medical_id"])
        return pairs
    if mode in BIBLIOGRAPHIC_SERIES:
        return [(label, row[key]) for key, label in (
            ("series", "Evidence series"), ("analysis", "Analysis"), ("entity", "Entity"),
            ("indicator", "Indicator"), ("measurement", "Value"), ("denominator", "Denominator"),
            ("scope", "Scope"), ("method", "Method"), ("source_locator", "Source locator"),
            ("source_url", "Source URL"))]
    if mode == QUEST_PROGRESS:
        pairs = [(label, row[key]) for key, label in (
            ("title", "Medical study"), ("publication_id", "Medical publication ID"), ("stage", "Outcome extraction stage"),
            ("extracted_values", "Extracted values"), ("deferral_reason", "Reason for deferral"))]
        pairs.append(("Full article indexed in the research workspace", "Yes" if row["indexed_body"] else "No"))
        if row["doi"]:
            pairs.append(("DOI link", "https://doi.org/" + row["doi"]))
        return pairs
    if mode == EXTERNAL:
        pairs = [(label, row[col]) for col, label in (
            ("title", "Source"), ("source_id", "External source ID"), ("year", "Year"),
            ("source_type", "Source type"), ("device", "Device as reported"),
            ("metric", "Metric"), ("measurement", "Value"), ("condition", "Test conditions"),
            ("locator", "Source locator"), ("caveat", "Interpretation limits"),
            ("matched_model", "Linked medical model"), ("model_link_scope", "Model link scope"),
            ("design", "Study design"), ("authors", "Authors"), ("organization", "Organization"),
            ("disclosure", "Funding and interests"), ("human_verification", "Human verification"),
            ("url", "Source URL"))]
        return pairs
    raise ValueError(mode)


def run_window(path):
    import tkinter as tk
    from tkinter import messagebox, ttk
    from tkinter.scrolledtext import ScrolledText

    window = tk.Tk()
    window.title("Medical XR Measured Evidence")
    try:
        con = connect(path)
        con.execute("SELECT model FROM model_evidence_coverage LIMIT 1").fetchone()
    except sqlite3.Error as error:
        window.withdraw()
        messagebox.showerror("Medical XR Measured Evidence", f"Could not open the public evidence database.\n\n{path}\n\n{error}")
        window.destroy()
        return 1

    window.geometry("1100x760")
    window.minsize(720, 500)
    frame = ttk.Frame(window, padding=14)
    frame.pack(fill="both", expand=True)
    frame.columnconfigure(0, weight=1)
    frame.rowconfigure(2, weight=1)

    mode = tk.StringVar(value=MODELS)
    query = tk.StringVar()
    status = tk.StringVar()
    controls = ttk.Frame(frame)
    controls.grid(row=0, column=0, sticky="ew", pady=(0, 8))
    controls.columnconfigure(1, weight=1)
    ttk.Label(controls, text="Search in").grid(row=0, column=0, sticky="w")
    ttk.Label(controls, text="Search terms, phrase in quotes, or publication ID").grid(row=0, column=1, sticky="w", padx=8)
    mode_box = ttk.Combobox(controls, textvariable=mode, values=MODES, state="readonly", width=31)
    mode_box.grid(row=1, column=0, sticky="w")
    entry = ttk.Entry(controls, textvariable=query)
    entry.grid(row=1, column=1, sticky="ew", padx=8)
    ttk.Button(controls, text="Search", command=lambda: run_search()).grid(row=1, column=2)

    nav = ttk.Frame(frame)
    nav.grid(row=1, column=0, sticky="ew", pady=(0, 4))
    nav.columnconfigure(0, weight=1)
    ttk.Label(nav, textvariable=status).grid(row=0, column=0, sticky="w")
    prev = ttk.Button(nav, text="Previous", command=lambda: turn_page(-1))
    prev.grid(row=0, column=1)
    nxt = ttk.Button(nav, text="Next", command=lambda: turn_page(1))
    nxt.grid(row=0, column=2, padx=(5, 0))

    panes = ttk.Panedwindow(frame, orient="vertical")
    panes.grid(row=2, column=0, sticky="nsew")
    table_frame = ttk.Frame(panes)
    panes.add(table_frame, weight=3)
    tree = ttk.Treeview(table_frame, show="headings", selectmode="browse", height=12)
    scroll = ttk.Scrollbar(table_frame, command=tree.yview)
    scroll.pack(side="right", fill="y")
    tree.configure(yscrollcommand=scroll.set)
    tree.pack(fill="both", expand=True)
    lower = ttk.Frame(panes, padding=(0, 6, 0, 0))
    panes.add(lower, weight=2)
    actions = ttk.Frame(lower)
    actions.pack(fill="x", pady=(0, 4))
    ttk.Label(actions, text="Selected record").pack(side="left")
    model_actions = []
    for target in (HEALTH, EXTERNAL, PAIRED):
        btn = ttk.Button(actions, text=target, command=lambda view=target: drill(view))
        btn.pack(side="right", padx=(4, 0))
        model_actions.append(btn)
    info = ScrolledText(lower, height=8, wrap="word", font="TkTextFont", padx=8, pady=8, state="disabled")
    info.pack(fill="both", expand=True)
    offset = 0
    result = []
    active_query = ""
    active_exact = False

    def selected():
        chosen = tree.selection()
        return result[int(chosen[0])] if chosen else None

    def show_details(event=None):
        row = selected()
        try:
            pairs = details(con, mode.get(), row) if row is not None else []
        except sqlite3.Error as error:
            pairs = [("Query error", str(error))]
        info.configure(state="normal")
        info.delete("1.0", "end")
        for tag in info.tag_names():
            if tag.startswith("source-"):
                info.tag_delete(tag)
        for i, (label, value) in enumerate(pairs):
            if value is not None and value != "":
                info.insert("end", label + "\n", "field")
                tag = f"source-{i}"
                target = str(value)
                action = None
                if label in {"Source URL", "DOI link", "External study link", "Medical study link"}:
                    if urlsplit(target).scheme in {"http", "https"}:
                        action = lambda event, url=target: webbrowser.open(url)
                if action:
                    info.tag_configure(tag, foreground="#145783", underline=True)
                    info.tag_bind(tag, "<Button-1>", action)
                    info.tag_bind(tag, "<Enter>", lambda event: info.configure(cursor="hand2"))
                    info.tag_bind(tag, "<Leave>", lambda event: info.configure(cursor="xterm"))
                info.insert("end", target, tag if action else ())
                info.insert("end", "\n\n")
        info.tag_configure("field", font="TkHeadingFont")
        info.configure(state="disabled")
        for btn in model_actions:
            btn.state(["!disabled" if row is not None and mode.get() == MODELS else "disabled"])

    def refresh():
        nonlocal result
        tree.delete(*tree.get_children())
        headers = HEADERS[mode.get()]
        cols = tuple(str(i) for i in range(4))
        tree.configure(columns=cols)
        widths = (300, 130, 130, 130) if mode.get() == MODELS else (140, 110, 240, 460)
        if mode.get() in {EXTERNAL, HEALTH}:
            widths = (170, 210, 390, 130)
        elif mode.get() == PAIRED:
            widths = (160, 180, 360, 360)
        elif mode.get() == FAMILY:
            widths = (220, 220, 360, 150)
        elif mode.get() in BIBLIOGRAPHIC_SERIES:
            widths = (220, 255, 325, 150)
        elif mode.get() == QUEST_PROGRESS:
            widths = (130, 200, 115, 495)
        for col, header, width in zip(cols, headers, widths):
            tree.heading(col, text=header)
            tree.column(col, width=width, minwidth=45, stretch=True)
        try:
            page = search(con, mode.get(), active_query, offset, active_exact)
        except sqlite3.Error as error:
            result = []
            status.set(f"Search failed. {error}")
            prev.state(["disabled"])
            nxt.state(["disabled"])
            show_details()
            return
        result = page[:PAGE_SIZE]
        for i, row in enumerate(result):
            values = list(row[:4])
            tree.insert("", "end", str(i), values=values)
        if result:
            tree.selection_set("0")
            status.set(f"Showing {offset + 1:,}–{offset + len(result):,}")
        elif mode.get() == PAIRED and active_exact:
            status.set(f"No paired measurements have been recorded for {active_query}.")
        else:
            status.set("No matches.")
        prev.state(["!disabled" if offset else "disabled"])
        nxt.state(["!disabled" if len(page) > PAGE_SIZE else "disabled"])
        show_details()

    def run_search(exact=False):
        nonlocal active_query, active_exact, offset
        active_query = query.get().strip()
        active_exact = exact
        offset = 0
        refresh()

    def turn_page(direction):
        nonlocal offset
        offset = max(0, offset + direction * PAGE_SIZE)
        refresh()

    def switch_mode(event):
        query.set("")
        run_search()
        entry.focus_set()

    def drill(view):
        row = selected()
        if row is not None and mode.get() == MODELS:
            query.set(row["model"])
            mode.set(view)
            run_search(exact=True)

    mode_box.bind("<<ComboboxSelected>>", switch_mode)
    tree.bind("<<TreeviewSelect>>", show_details)
    entry.bind("<Return>", lambda event: run_search())
    entry.focus_set()
    refresh()
    window.mainloop()
    con.close()
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DATABASE)
    return run_window(parser.parse_args().database)


if __name__ == "__main__":
    sys.exit(main())
