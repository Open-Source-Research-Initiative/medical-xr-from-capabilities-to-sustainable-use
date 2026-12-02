# Full-text review methods and 1 December checkpoint

We are studying whether progress from commercially available XR and AI capabilities to useful, sustained medical applications has accelerated since 2020 and which conditions explain that progress. The initial map describes the inherited literature export at title and abstract level. It retains publication groups as the unit and shows provisional includes and uncertain records separately. Multiple publications can describe one study or deployment.

## Screening and selection for full text

The inherited export contained 26,142 records from 16 files. The project grouped them into 18,976 provisional publications. Two original model assessments and later provisional adjudication yielded 4,038 include, 8,244 exclude and 6,694 uncertain dispositions. Later adjudicators could see the original assessments. Scopus had no recovered export, the Web of Science export represents less than half the logged result count, and the final filters could not be reconstructed. Roughly 1,540 groups had only a title, and display modality remained unresolved for about 73 percent. The map describes the acquired export. The available evidence cannot establish field-wide volume, a trend in acceleration or independent study counts.

In a separate diagnostic, ten GPT-6.1 Terra contexts assessed 400 stratified title-and-abstract records with their historical decisions and adjudicator identities withheld. The coordinator locked the reviews before joining the historical key. The historical inclusion gap of 22.4 percentage points narrowed to 13.5 points under the common review procedure. Cohort makeup and historical source access differed, so the comparison cannot identify a model effect. We have no human reference assessment or accuracy estimate.

For the full-text phase, GPT-6.2 Sol received all 4,038 provisional includes. GPT-6.1 Terra received 3,835 uncertain records provisionally classified as empirical. Another 2,859 uncertain records sit outside this queue and retain their previous labels. Three provisionally linked report units cross the two queues under different original IDs. The checkpoint counts those IDs separately. Report families require reconciliation before synthesis.

## Review and source access

Reviewers seek the exact report in publisher, institutional, or public archives. They check title, authors, identifier and version, then read the substantive Methods and Results and the tables, figures or supplements needed to resolve eligibility. They record source locators, sections inspected, access limits and the scope of the evidence. An open-copy locator or downloaded file alone receives no reading credit. Partial, abstract-only and unavailable reports remain unresolved. Reviewers use the earlier route to target the uncertainty and preserve all applicable holds. The separate 400-record diagnostic used blinding.

The coordinator checks packet membership, author attribution, required fields and hashes before sealing a wave. Later source recoveries link to an earlier assessment and receive their own receipt. Reviewers reported several incidental displays of unassigned metadata during later staging. The coordinator recorded those incidents and verified packet-specific source lists against assigned IDs. Separately retrieved figures require a caption or content match to the needed figure in addition to a checksum match to the archive asset.

## Evidence-packet trial

We tested deterministic passage selection as a way to reduce reading time. In an initial paired audit of 16 reports, focused packets left 14 unresolved. Full-text reviewers resolved ten of those 14. Tuning improved agreement on calibration cases. In a 24-report holdout, the tuned and Astra selectors recovered none of the 16 decisive full-text model reference decisions. The analysis identified omitted implementation details, missing links between the intervention and observed results, access gaps, and source integrity questions.

A blinded comparison on 16 fresh reports gave both automatic and Terra-selected packets a 95-word ceiling. At first review, Terra-selected packets matched seven of 12 decisive full-text model references. Automatic packets matched zero. With follow-up, the automatic and Terra-selected arms matched 11 and ten, respectively. Gross runtime tokens, including selection and follow-up, were 6,279,289 for the automatic arm and 9,687,617 for the Terra-selected arm. The small audit used model reference decisions and has no human accuracy estimate. We recorded the trial and returned to the original exact-source procedure.

## Handoff

| Status through Wave 81, 1 December 2026 | Publication IDs |
| --- | ---: |
| Active full-text queue | 7,873 |
| First assessment sealed | 7,873 |
| Substantive full text read | 5,177 |
| Assessed with incomplete access | 2,696 |
| Full text read, eligibility still unresolved | 1,039 |
| Awaiting first assessment | 0 |
| Provisional advance | 3,460 |
| Provisional exclude | 678 |
| Unresolved overall | 3,735 |
| Human verified | 0 |

Incomplete access covers 2,340 abstract-only, 330 partial and 26 unavailable reports. Ten Sol reviewers at a time worked across the final waves, where the remaining assignments were in the Sol queue. They completed 538 first assessments across Waves 71–81, including 364 substantive reads. Terra reviewers also completed two separately recorded exact-source recoveries during that final stage.

The coordinator matched all first-review IDs to the frozen queue, with each present once, and verified hashes for 81 wave receipts and 52 recovery receipts. After a reviewer made two wording edits following the Wave 75 seal, the coordinator restored the checksum-matching result and saved the edited version separately. The decision and source-access fields matched. Later seals followed reviewers’ final confirmations. Source papers, record-level assessments and experimental packets remain in the research workspace. The public checkpoint contains aggregate counts. Source access and independent verification remain open. [1 December aggregate receipt](../data/runs/2026-12-01/full-text-checkpoint.json) · [30 November checkpoint](../data/runs/2026-11-30/full-text-checkpoint.json) · [Exact-source and human verification work](https://github.com/Open-Source-Research-Initiative/medical-xr-from-capabilities-to-sustainable-use/issues/65) · [Reproducibility issue](https://github.com/Open-Source-Research-Initiative/medical-xr-from-capabilities-to-sustainable-use/issues/20)

The initial feasibility candidate is head-mounted AR navigation for pedicle screw placement. The proposed comparison would trace dated availability, actual implementation, comparable accuracy outcomes and continued use. The project has yet to establish comparability, feasibility or acceleration. Formal scientific acceptance remains with the maintainer after review of the exact packet. [Scientific review and sign-off](https://github.com/Open-Source-Research-Initiative/medical-xr-from-capabilities-to-sustainable-use/issues/22)
