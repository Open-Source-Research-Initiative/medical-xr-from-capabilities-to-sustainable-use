# Measured outcomes and bibliographic evidence

This December 2 supplement adds measurements to the December 1 Medical XR evidence map. It uses the same 18,976 publication groups, 7,873 assessments and 5,177 substantive full-text reads. Each medical value belongs to a named study, task and headset configuration. Multiple values can describe the same participants. [Revised manuscript](../../writing/manuscript.md)

## Explore the data

The CSV files open directly on GitHub. Start with [healthcare measurements](data/medical_measurements.csv), [arm, timing and comparator details](data/outcome_arm_details.csv), [external tests](data/commercial_evidence.csv), [cross-study comparisons](data/paired_measurements.csv), [Quest 2 extraction progress](data/quest2_outcome_progress.csv), or [historical and follow-up bibliographic results](data/bibliographic_results.csv). Join medical rows by `medical_id` and publications by `publication_id`. Each external test has a numerical `observation_id` and a `source_id` shared by tests from the same source.

To search on your own computer, download or clone the repository. In this directory run the following with Python 3.12 or later. The first command checks the files and creates `medical-xr-public.sqlite`. The second opens the searchable desktop interface with a Python installation that includes Tk. A SQLite client can also open the database and run the [example queries](queries.sql).

```sh
python database.py
python browse.py
```

## How the evidence changes the seven-question analysis

| Research question | What the supplement contributes |
| --- | --- |
| 1. Publication growth | The WoS source-year totals reproduce the previously reported increase from 1,488 groups in 2021 to 2,763 in 2025. The medical extraction added depth to existing reads. The observed growth still applies to the frozen export. |
| 2. Headset concentration | Quest 2 now has 157 measured outcomes across 89 of its 353 identified medical reports. The targeted extraction favors this device by design. The original manufacturer shares and concentration estimates use the broader register. |
| 3. Applications and designs | Source-located results distinguish reported usability, patient symptoms, objectively assessed task performance and changes in staffing. The selected outcomes illustrate what the earlier application labels meant in practice. Their frequency cannot estimate how often an application succeeds. |
| 4. Comparison with Yeung | All seven historical tables and the results text are now searchable. The later export supports publication, entity, country, source-title, citation and term analyses. Original database fields and precise citation windows limit comparisons between periods. |
| 5. Release to research use | Publication dates for the five selected devices still describe release to a verified journal report. A measured clinical result does not date the start of site adoption. |
| 6. Translation and continuation | The new rows provide numerical evidence for particular workflows and time points, including statistically inconclusive outcomes. The corpus still lacks comparable dates, denominators and follow-up across independent sites to estimate acceleration. |
| 7. Funding and investment | Equipment and workplace measurements provide operational context. They do not provide medical-XR spending exposures or comparison sites for estimating a funding effect. |

## Medical and external measurements

The database holds 215 selected healthcare values from 115 publications, 208 external observations from 42 sources and 41 cross-study comparisons. In the most recent round, subagents extracted 180 values from 99 previously assessed publications. The model counts were 146 values from 84 Quest 2 papers, 16 from seven HoloLens 2 papers, 14 from seven Vive Pro papers, and four from one Quest 3 paper. Of the 353 Quest 2 reports, 89 have numeric outcomes, 26 have a documented reason to defer extraction, and 238 await extraction. Eighty-seven of the 99 new publications had a locally indexed reading copy. The other 12 were checked in linked full reports.

The 18 shared-instrument comparisons identify the same named scale. For example, one nursing simulation reported mean System Usability Scale scores of 70.67/100 for headset users and 66.43/100 for laptop users (15 and 14 students, p=.41). A separate forestry simulator reported 76.63/100. Each score describes its own users, task and exposure. Twelve other links relate distinct measurements, and 11 provide technical context. A benchmark may help explain which hardware properties matter to a task. Its value alone cannot establish clinical benefit. [Nursing simulation](https://www.sciencedirect.com/science/article/pii/S1876139923000166) · [Forestry simulator](https://doi.org/10.3390/mti10020015)

The 180 later observations have structured arm and time fields. For the 35 earlier measurements, consult their statistic and context fields. Missing endpoint denominators remain unknown. When several timing records refer to the same patients, use the comparator and its denominator on that row. The commercial search includes independent academic tests of marketed headsets, enterprise field studies, manufacturer measurements and market research. Each observation records its origin and limitations. The [search methods](data/benchmark_searches.csv) and [medical packet provenance](data/source_packet_provenance.csv) document source selection.

## Bibliographic reconstruction

Yeung et al. reported 8,399 WoS publications through September 16, 2020. We transcribed 373 entries, including 370 numerical values and three unavailable impact factors. The original study provides 802 as the partial-2020 publication count. Its plotted annual series lacks exact numerical point labels. The original record-level export was unavailable. [Yeung et al.](https://www.jmir.org/2021/2/e25499/) · [Original results](data/biblio_yeung_original.csv) · [Methods and figure notes](data/biblio_yeung_documentation.csv)

The primary follow-up uses 10,277 distinct WoS source-year groups in 2021–2025. Of these, 8,650 have a recorded citation count, 9,937 have an abstract and 8,328 have RIS keywords. Each analysis retains its available denominator. The 523 displayed follow-up indicators include scope, units, method and location. The CSV tables also include full entity rankings, membership links, keywords, yearly word frequencies, and weighted term and keyword networks. The title/abstract map used VOSviewer 1.6.21, one count per group and a 52-group threshold, yielding 1,064 terms and 470,070 co-occurring pairs. Yeung used version 1.6.15. [Methods crosswalk](data/biblio_method_crosswalk.csv) · [Term methods](data/biblio_term_methods.csv) · [Source-field coverage](data/biblio_profile_fields.csv)

Authorship uses exported labels, which can merge people with the same initials. Country counts include all observed affiliations, while Yeung assigned single- and multiple-country papers to the corresponding author. RIS keywords combine keyword sources. Missing WoS research areas and native document-type flags prevent an exact repetition of the area comparison and the article-versus-review test. Citation averages use observed counts, preserve zeros and reflect different exposure times. The final export filter settings and completeness remain unresolved. [Search provenance](../../methods/search-provenance.md)

## Reproduction and review

Rare source-export keywords and malformed tokens can contain fragments of source prose. The public word tables retain readable labels for displayed trend topics and words in the recurring keyword or VOS phrase vocabulary. Other abstract-word labels use `word#` followed by the SHA-256 of the exact normalized token in UTF-8. RIS terms below the 11-group threshold use the analogous `keyword#` key. The same key appears across the frequency and membership tables. Every frequency, year, rank and link is retained. To look up a known normalized token from this directory, use `python -c "from export_snapshot import term_key; print(term_key('word', 'yourterm'))"`.

`python database.py --check` reconstructs the 58 public tables in memory, verifies their SHA-256 hashes and row counts, tests key joins and coverage, and checks SQLite integrity. The [manifest](data/manifest.json) records column types, counts and hashes. The CSV token `\N` represents SQL NULL. Open data as UTF-8. To repeat the projection from the complete local research database, run `python export_snapshot.py PATH_TO_LOCAL_DATABASE NEW_DATA_DIRECTORY`. The exact selected fields are recorded in [projections.json](projections.json).

The public database contains source-linked results, project-derived classifications and aggregate networks. Full reading copies, abstracts, verbatim RIS records, unprocessed address fields, and internal review receipts remain in their respective source collections. Article titles and DOIs identify the works and links retain attribution. Source-specific rights apply. The [preceding release](../../provenance/analysis-release-2026-12-01.md) provides the earlier analyses. Subagents performed source extractions and sampled independent checks. Human scientific verification remains pending. [Licenses and notices](../../LICENSE.md)
