# Terra-led screening and Fable PI review

**Effective 25 November 2026.** GPT-6.1 Terra leads routine and specialist screening. GPT-6.2 Sol adjudicates exceptionally unclear cases. Claude Fable 5.2 holds the PI's scientific responsibilities for this phase, including assessment of the evidence and methods, direction of scientific rework, and the final disposition recommendation. The locked question, method 0.4.6 and addenda 01–04, codebook 0.2, frozen originals and fixed samples continue to govern eligibility and audits.

Start with [tracker #9](https://github.com/Open-Source-Research-Initiative/medical-xr-from-capabilities-to-sustainable-use/issues/9), the [17 November work map](../data/runs/2026-11-17/README.md) and the latest integrated checkpoint. Use the work map for the frozen assignment and input hashes and the current ledger for outstanding work. Check for saved source reviews before commissioning new work.

## Review sequence

| Stage | Work and completion rule |
| --- | --- |
| Frozen originals | Preserve both original passes, source fields, actual/unknown authors and models, memberships, samples and correction order. Do not restart initials. |
| Terra source review and adjudication | GPT-6.1 Terra reads the complete available source, metadata and both original decisions where the task permits exposure. It sets the provisional route, performs assigned audits, considers exact source notes and records source limits. |
| Additional Terra review | Use a separate GPT-6.1 Terra for genuine independent attempts required by the method or when a material disagreement, plausible alternative reading or suspected shared error warrants a second check. Use a source-first or adversarial review as appropriate. |
| Exceptional Sol adjudication | GPT-6.2 Sol considers cases still exceptionally unclear after proportionate Terra source work. Record its source checks, reasons and disposition separately. |
| Date and operational checks | Terra performs new date, medical-scope, integrity, context and source-year work. Required independent date attempts and attributed later consideration follow the existing method. |
| Coordinator/model checks | Validate identities, hashes, membership, frozen samples, source accounting and ordered changes. Integrate checked provisional work and record actual model review. |
| Final model packet | Reconcile all IDs, counts, hashes, attempts, findings, code and environment, disagreements, holds, source gaps and limitations in an immutable packet for Fable. |
| Fable scientific review | Claude Fable 5.2 reviews the exact packet after model screening and audits. It leads scientific review, specifies any rework and records its recommendation against the packet revision and digest. |
| Formal acceptance | The responsible human maintainer records the acceptance and publication authorization required by OSRI. Record the human decision and Fable's assessment separately. |

Ordinary screening issues may close after the assigned source work and checks are complete. The 17 November standing instruction permits provisional integration and public work records after required CI and appropriate model/source checks. Final scientific review, formal acceptance and per-record human verification are recorded separately under [final review #22](https://github.com/Open-Source-Research-Initiative/medical-xr-from-capabilities-to-sustainable-use/issues/22).

Cole remains the responsible human lead under [OSRI-0.1.0](https://github.com/Open-Source-Research-Initiative/osri/blob/8c39a0a36c0e962060659b1d51f666c367f9464a/governance/contribution-standards.md). See the [25 November decision](../provenance/decisions.md#25-november-2026-terra-led-screening-and-fable-scientific-review) and the [17 November authorization for provisional work](../provenance/issue-workflow-2026-11-17.json).

## Review instructions

### Terra source reviewer

Apply the fixed method to the assigned IDs. Read the relevant sections of the complete available source and identify the report and version. Use both preserved initial decisions when the task is exposed adjudication. Record the proposed eligibility, stream and modality, the decisive criterion, supporting passage or locator, unresolved facts, access attempts and required audit coverage. Distinguish a missing source from an adverse finding. A routine case can proceed after Terra's review and the required coordinator checks.

### Second Terra reviewer

For a source-first check, give a separate reviewer the frozen source and rules and withhold peer verdicts until the reviewer saves its own assessment. Keep any required independent date attempts in separate contexts. For an adversarial check, ask another Terra to make the strongest source-supported case for a different disposition, test the decisive passage against the method and check plausible report, version, date, modality or integrity errors. Disclose what each reviewer saw. Preserve both findings and reconcile by the criterion and source evidence. Agreement between Terra reviewers is evidence of consistency under those prompts. Shared model errors remain possible.

### Sol adjudicator

Escalate only when the case remains exceptionally unclear after Terra has pursued the available evidence and a second Terra check has been used where it could resolve the question. The ambiguity must have a material effect on eligibility, evidence stream, report identity or synthesis handling. Ordinary retrieval gaps can stay pending. A referral identifies the exact ID and source version, the rule in question, competing source-supported readings, attempts and exposure, and the decision requested. Examine the decisive evidence, record any additional source work, and give a reasoned disposition or retain the uncertainty or hold. Sol reviews the identified cases individually.

## Transition from the previous workflow

- Use the B0229 checkpoint as the transition baseline for this instruction. Preserve integrated decisions, historical Sol and Astra receipts and disagreements with their actual authorship. B0230 and B0231 already have saved source work under the prior workflow. Review those artifacts against the current predecessor and existing integration checks before accepting them. Resume any remaining work in those packets and the partial B0232 packet under the new roles.
- Reconcile the legacy [referral queue #13](https://github.com/Open-Source-Research-Initiative/medical-xr-from-capabilities-to-sustainable-use/issues/13) by exact ID. Retain completed Astra work as historical evidence and account for whether it was integrated. Reassign unperformed referrals to Terra. Only exceptionally unclear cases remaining after Terra review go to Sol. Astra receives no new assignments and is removed from the completion criteria for work performed under the new rules.
- Before the first new-role integration, verify that the coordinator's registration path accepts the actual reviewer identities, versions, exposure and new review sequence. If an older adapter assumes a Sol-first or Astra-only record, stage the outputs with their actual attribution and validate an updated adapter before integration.

## Claim a contribution

1. Open a [source-package issue](../data/runs/2026-11-17/README.md) and comment with one unclaimed batch or a smaller exact-ID/tooling/provenance task. Coordinate the claim to avoid overlapping canonical writes. Read access needs no invitation, organization membership or agent subscription.
2. Download the [frozen evidence release](../data/README.md#complete-evidence-archive), or use a verified restored copy. Run:

   `python scripts/prepare_screening_packet.py --batch B0215 --archive workspace.zip --output my-B0215`

   Alternatively use `--source-root EXTRACTED_ARCHIVE`. The command verifies the five selected frozen inputs and copies them unchanged into a new directory. It does not read scientifically, verify the whole archive or assign labels. Use `python scripts/verify_open_data.py --archive workspace.zip` for the separate whole-archive check.
3. Preserve the packet. Submit append-only assessments/receipts in a branch and PR linked to the issue. Record every assigned ID, actual reviewer/model/version, exposure, source/version/sections read, evidence and access limits, route/type/modality/task reasoning, original-note/date links and remaining uncertainty. Source leads may be submitted in comments without claiming an assessment. Keep editable records and source terms.
4. The coordinator checks/integrates the submission and records the issue's model-stage outcome. Additional actual contributor identities may be registered through bounded issue assignments; nobody inherits a former identity or replaces original initial owners. Changes to scientific scope/eligibility still need Cole's instruction.

Both initial passes already exist. Reading them is deliberate exposure for source adjudication. If a person voluntarily performs an independent source-first check, use the [human procedure](human-verification.md), save their own assessment before comparison and disclose exposure. Issue #1 remains deferred to the final review phase.

## Final packet requirements

The [packet issue](https://github.com/Open-Source-Research-Initiative/medical-xr-from-capabilities-to-sustainable-use/issues/21) depends on every source package, required referral, date/integration task and prescribed audit. Account for each check and retain irreducible gaps, conflicts and integrity holds. Include the frozen question and method, dated workflow changes, exact results and manifests, actor and exposure records, coverage by stage, access attempts and failures, reproducibility records, search and report-family limitations, and a scientific decision brief. Respect source-sharing permissions when preparing the evidence available to Fable. Record inaccessible material and any resulting review limits.

Fable reviews the exact packet and checks whether the source traces, coverage, dispositions and unresolved risks support the proposed screening outcome. Record the packet digest, model and actual evidence inspected, findings, and a scoped recommendation to accept, request rework or decline. Send any rework through the same Terra/Sol workflow and bind the next Fable review to the revised packet. Record model review completion only after an actual Fable 5.2 review. Per-record human verification requires attributable human source work. Later extraction, feasibility analysis and research conclusions remain separate stages.

The [17 November assignment record](../provenance/issue-assignments-2026-11-17.json) identifies the first six new bounded Sol contexts and their exposure stage. Claims are not completed source work or canonical registration. Earlier contexts are unavailable; their saved authorship is preserved.
