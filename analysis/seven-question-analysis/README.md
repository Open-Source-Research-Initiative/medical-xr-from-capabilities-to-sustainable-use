# Medical XR MATLAB analysis

This package reproduces the MATLAB tables and figure for the December 1, 2026 seven-question analysis of OSRI-0001. It uses aggregate counts, dated events linked to public sources, and public financial disclosures. The checkpoint reflects provisional AI-assisted full-text work. Scientific human verification was pending.

## Run the analysis

Open this directory as the current folder in MATLAB and run:

```matlab
run_analysis
```

The original analysis used MATLAB R2026b Update 1 with Statistics and Machine Learning Toolbox available. Run from this directory without adding its subfolders recursively to the MATLAB path. The runnable functions are here at the package root. The run writes 17 historical CSV tables, one additional bootstrap sensitivity table and a PNG figure to `matlab-results/`. It does not need an account, access to the review workspace, an archive, or an internet connection.

From this directory, run `python verify_results.py` with Python 3.11 or later to check the six original source hashes and compare each generated table to its frozen, projected reference in `reference-results/`. The check compares numerical values at floating-point tolerance including the historical bootstrap percentiles. It also checks the separate count-only sensitivity.

## Inputs and provenance

The [evidence companion](../evidence-companion/README.md) provides a source-linked case register, additional coverage tables and extraction code. Its [file manifest](../evidence-companion/manifest.csv) traces each of the 91 files used to prepare the original analysis.

| Analysis | Public input | Derivation |
| --- | --- | --- |
| Publication volume and full-text access | `volume/inventory-counts.csv`, `volume/annual_counts.csv`, `quality/coverage-by-year-and-source.csv` | Frozen publication groups counted by assigned year and exact database membership. Coverage includes the frozen selection and reading totals by year and membership. The figure uses the independent Web of Science source-year counts as labeled. |
| Headset vendors and models | `headsets/vendor-pattern-counts.csv`, `headsets/specific-model-counts.csv`, `headsets/specific-model-denominators.csv` | Publication counts by era, exact database membership and unordered set of named vendors. Era 1 is 2021–22, era 2 is 2024–25, and era 0 holds the remaining eligible records. `(none)` identifies missing vendor detection. Specific-model inputs hold publication–model pair counts and the separate report denominators. The archival bootstrap projection holds aggregate counts from each of the frozen draws. |
| Research mix | `research-mix/markers.csv`, `research-mix/stratum-counts.csv` | Marker counts and eligible denominators by era and joint database/review-route cell. `include_assigned_conflicts` is 0 for the primary comparison and 1 for the sensitivity comparison using assigned years. Standardization pools denominators over strata present in both eras. |
| Yeung baseline comparison | `volume/yeung_term_comparison.csv` | Saved Web of Science phrase counts, applicable field denominators and Yeung baseline counts. Supplementary coverage tables in `volume/` give citation, field and document-type coverage. |
| Headset release chronology | `release-lags/events.csv` | Saved event dates and publication or release source links. Day-precision records are used for release-day interval calculations. |
| Clinical translation | `clinical/comparability-counts.csv`, `clinical/landmark-dates.csv` | Aggregate evidence counts and dated public landmarks. The code computes earliest and latest plausible intervals from the recorded source-date bounds. |
| Investment and funding | `funding/company_year_series.csv`, `funding/link-counts.csv` | Reality Labs annual segment values in USD millions and aggregate counts of linked reports/projects. Matching interim periods and funding field-coverage tables are also included. |

Supplementary aggregate data include review milestone counts, the hardware matcher audit margins, vendor-detection sensitivity counts, descriptive research-mix summaries and the workflow case classification margins. These files describe the frozen analysis and do not serve as individual case evidence.

[The frozen-source manifest](frozen-source-sha256.json) gives the December 1 checkpoint digest, the original analysis bundle checksum-list digest, and SHA-256 of all six original MATLAB files. The source snapshot preserves bytes of the five files adapted for aggregate inputs. The root `plot_findings.m` is also the unchanged frozen original. Snapshot scripts document the original entry points and input schemas and require the original source data to run.

## What the public inputs can reproduce

The aggregate cells support the original point estimates, denominators, cross-database standardization, model concentration, missingness bounds, lag calculations, and plotted numeric series. Clinical eligibility and funding link counts are already aggregated. Reproducing the individual source checks or funding matches requires the underlying evidence and review records.

The headset bootstrap originally resampled 5,000 draws of whole named publications within each source/era stratum, with the Mersenne Twister seed 20261201. The public `headsets/bootstrap-draw-counts.csv` preserves that sequence of aggregate draws. Each `replicate`/era row provides total counts by vendor plus counts of all pairs and Meta pairs within each source stratum. The numbered columns use the sorted vendor and source names from the vendor-pattern count cells. The public MATLAB code recalculates raw and standardized Meta shares and vendor HHI on these counts, then computes percentile endpoints across paired-era differences. It reproduces the frozen endpoints without retaining which publications were drawn or their input order.

The independently seeded sensitivity expands the unordered vendor-pattern count cells into exchangeable anonymous rows and reruns the same resampling design. It preserves stratum sizes and multi-vendor co-occurrence. The same indices can draw different vendor patterns in this expansion, so these endpoints differ from the historical realization. They are written to `headset-concentration-count-only.csv`. Both sets of endpoints estimate conditional stability within the observed collection.

Project publication identifiers, report-level screening outcomes, article prose, evidence locators and review receipts are omitted. The references retain public DOI and source URLs where they support dated events or financial disclosures. The November 13 repository snapshot remains its own release.

Cite Cole / Medical XR project, OSRI-0001, the December 1, 2026 analysis checkpoint, and the repository revision used. Original project code is MIT and original project data are CC BY 4.0 under the repository license. Third-party source notices and terms apply to the linked materials.
