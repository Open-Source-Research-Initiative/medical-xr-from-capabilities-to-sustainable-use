# Controlled-input extractors

The Python files retain the analytical rules used to create the seven-question analysis. They use Python 3 standard-library modules. Use the original controlled workspace and the sealed December 1 checkpoint for replay. Python 3.12 or newer is suitable. These programs can produce controlled result files containing identifiers, review text or locators, and access notes. Run them in a working copy of the original project and keep those outputs subject to the original data restrictions.

Except for the headset builder, the scripts resolve the original workspace from their own position under `outputs/seven-question-analysis/<domain>/` and write to their script directories. Place each script at the corresponding relative location in a controlled working copy. Preserve the existing companion imports and inputs. Run these commands from that workspace root.

| Script | Command and input requirements |
| --- | --- |
| `volume/extract_volume.py` | `python outputs/seven-question-analysis/volume/extract_volume.py` uses the frozen RIS exports, record crosswalk, assignment files, and sealed wave/recovery receipts. |
| `headsets/build_headsets.py` | `python outputs/seven-question-analysis/headsets/build_headsets.py .` uses the frozen publication inventory, queue, holds and receipt ledger. The adjacent device dictionary is an import. `--out` selects the output directory. |
| `research-mix/build_mix.py` | `python outputs/seven-question-analysis/research-mix/build_mix.py` also requires the original adjacent AI role decisions and source audit for its hand-coded inputs. |
| `release-lags/scan_candidates.py` | `python outputs/seven-question-analysis/release-lags/scan_candidates.py` uses receipt, metadata, and available cached article material. Computing lead matches leaves source adjudication as separate work. |
| `clinical/audit_clinical.py` | `python outputs/seven-question-analysis/clinical/audit_clinical.py` uses the original clinical display checks, canonical assessments, sealed review inputs and original adjacent adjudicated observations and landmarks. |
| `funding/build_funding_evidence.py` | `python outputs/seven-question-analysis/funding/build_funding_evidence.py` uses the frozen source membership and receipts, checkpoint, and embedded primary-source funding facts. |
| `quality/reconcile.py` | `python outputs/seven-question-analysis/quality/reconcile.py` replays the frozen assignments, receipts, recoveries and holds. It writes aggregate and row-level audit products in its directory. |
| `quality/draw_hardware_sample.py` | `python outputs/seven-question-analysis/quality/draw_hardware_sample.py` imports the adjacent reconciler and requires the original headset outputs and source judgments. |

The copy of the headset dictionary omits a private chat identifier from its docstring. Device rules and matching logic are unchanged. The aggregate MATLAB package has a separate reproduction path that does not require the controlled inputs.
