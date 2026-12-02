<img src="docs/assets/osri-prism.svg" alt="OSRI Prism symbol" width="80">

# Medical XR: from capabilities to sustainable use

Extended reality (XR) includes virtual, augmented and mixed reality. This project asks how those capabilities—and related interactive or patient-specific 3D and AI—become useful, sustainable medical applications.

The intended contribution is a traceable map connecting technologies, medical tasks, outcomes and the staffing, financial and organizational conditions behind adoption. It is for researchers, clinicians, engineers and health-system teams assessing what works, for whom and under what conditions.

> Since 2020, has progress from commercial XR and AI capabilities to useful, sustainable medical applications accelerated—and what technical, staffing, financial and organizational conditions enable or constrain further acceleration?

This question is locked. The work synthesizes published evidence and technology histories; it recruits no patients and delivers no care.

**December 1 coauthor review draft.** The seven-question evidence map covers 18,976 provisional publication groups, 7,873 assigned reports and 5,177 substantive full-text reads. Publication volume grew in every complete year studied. Identifiable headset use became more concentrated. The eligible clinical reports document repeat use at specific sites, with insufficient comparable outcomes to estimate acceleration. We welcome independent human review of the search, device coding and clinical histories. [Read the manuscript](writing/manuscript.md) · [Reproduce the MATLAB analysis](analysis/seven-question-analysis/README.md) · [Next steps for collaborators](docs/coauthor-next-steps.md)

## Start here

**December 2 measured evidence.** The [updated manuscript](writing/manuscript.md) and [queryable data supplement](analysis/measured-evidence/README.md) add patient, training and workflow measurements to the existing device register. Explore 215 medical measurements from 115 publications, 208 external observations from 42 sources and 41 cross-study comparisons. The same supplement gives Yeung’s published results alongside the follow-up Web of Science indicators.

**New to the project?** Follow the [five-minute guide](docs/quickstart.md) for browser reading, local setup and your first contribution.

**Contributing?** We welcome clinical and XR engineering review, evidence synthesis, device-history work and prospective coauthors. [Call for collaborators](https://github.com/Open-Source-Research-Initiative/medical-xr-from-capabilities-to-sustainable-use/issues/66) · [Exact-source and human review work](https://github.com/Open-Source-Research-Initiative/medical-xr-from-capabilities-to-sustainable-use/issues/65)

This is the research repository for **Medical XR: from capabilities to sustainable use**. The files below hold the research record. Use [Issues](https://github.com/Open-Source-Research-Initiative/medical-xr-from-capabilities-to-sustainable-use/issues) for tasks and [Pull requests](https://github.com/Open-Source-Research-Initiative/medical-xr-from-capabilities-to-sustainable-use/pulls) to propose changes. Browse other studies in the [OSRI research directory](https://github.com/Open-Source-Research-Initiative/osri/blob/main/projects/README.md).

| I want to… | Start with |
| --- | --- |
| Read the results or use the data | [IMRAD manuscript](writing/manuscript.md), [MATLAB code, inputs and results](analysis/seven-question-analysis/README.md) and [review checkpoint](docs/full-text-review.md) |
| Understand the question and method | [Methods and dictionary](methods/README.md), [search-history gaps](methods/search-provenance.md) and [screening history](docs/active-screening.md) |
| Explore or reuse data | [Data walkthrough](docs/data-walkthrough.md), [43 CSV tables](data/open/README.md), [full evidence archive](data/README.md#complete-evidence-archive) and [licenses](LICENSE.md) |
| Inspect an existing AI trace | [Worked example](examples/README.md); after local setup, run `python scripts/show_example.py` |
| Offer help or propose a change | [Join the project](docs/join-the-project.md), [contribution steps](CONTRIBUTING.md) and [new issue](https://github.com/Open-Source-Research-Initiative/medical-xr-from-capabilities-to-sustainable-use/issues/new/choose) |

Human lead: **Cole / @ajhcs**. OSRI areas: Healthcare, Engineering, Informatics and Economics. Registered project ID: **[OSRI-0001](https://github.com/Open-Source-Research-Initiative/osri/blob/8631564e6b6604fdcc1f9b8a57595c2fd8b0f66b/projects/projects.csv)**. Human-driven Agentic-Powered-Research.

## Evidence and limits

The corpus groups reports provisionally; it is not 18,976 independent studies. It includes broad medical tasks, technical and implementation observations, and separate context streams. INCLUDE means advance for later full-text assessment.

The November 11 search log preserves queries and counts before the export filters changed. The exact final search settings and their links to the delivered files remain unresolved. Sources differ in full-text access, and linked reports can share patients or sites. Human scientific verification is pending. [Search provenance](methods/search-provenance.md) · [Headset and clinical limitations](writing/manuscript.md#discussion)

The complete original workspace is available as a [versioned evidence release](data/README.md#complete-evidence-archive), with a [complete file manifest](provenance/legacy-file-manifest.csv) and [publication/rights record](provenance/open-data-publication.json). Original Git history remains preserved through the [hash-linked history map](provenance/history-map.json); two historical draft commits remain unchanged outside public Git history. The public tree contains 51 unchanged historical Python copies. The archive includes source records cleared by Cole on 15 November 2026; unrelated private context and original controlled Git bundles are outside this release.

Repository administration follows [OSRI-0.1.0 at its recorded revision](https://github.com/Open-Source-Research-Initiative/osri/blob/8c39a0a36c0e962060659b1d51f666c367f9464a/governance/contribution-standards.md). [Assistance and credit](contributions.md), [authorization chronology](provenance/decisions.md) and [review state](docs/review-state.md) distinguish repository acceptance, human scientific verification and external peer review.
