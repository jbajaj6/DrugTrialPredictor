# Completion and progression: research-driven experiment priorities

2026-11-27. This implements the user's changed research priority; it is not a
claim that 0.80 AUC is achieved. Existing historical source/cleaning stays
intact. Trial completion can be modeled without a fully linked drug program.
Significance/efficacy labels and FDA approval are deferred, distinct outcomes.

## What we learn from Jai

[Jai's feature pipeline](../src/dtp/features.py),
[sponsor SQL](../sql/sponsor_history.sql) and
[models](../src/dtp/models.py) offer a practical pattern: aggregate children
before joining to one NCT row; compare feature groups on matched observations;
build sponsor experience; fit imputers/encoders inside the model pipeline;
compare logistic, forest and gradient boosting with more than accuracy.
We reuse that pattern, not the snapshot's retrospective values. His site-count
ablation is explicitly marked leaky for current-record forecasting. Our
historical first-public versions may support genuine at-checkpoint planned
locations/enrollment. Counts can be zero because data were not recorded, so
missingness and provenance matter. His class-weighted outputs are not
automatically calibrated probabilities; new primary comparisons use unweighted
probabilities and report calibration.

Jai's [text implementation](../src/dtp/ingest/science.py) concatenates title
and summary (up to 2,000 characters), encodes batches with
`pritamdeka/S-PubMedBert-MS-MARCO` at 128 tokens, caches 5,000-document chunks,
and fits PCA on the designated training IDs before transforming all rows.
That is a useful batch/cache and train-only-reduction pattern. We must replace
current-record text with exact historical checkpoint text and cannot treat a
modern pretrained model as strictly contemporaneous. TF-IDF is a cheaper
first comparison without a pretrained-corpus timing claim; it is not a
semantic embedding or clinical interpretation of outcomes.

## Prioritized predictors

These priorities combine published evidence with our engineering judgment.
An association in a study is not proof of causal effect or portable predictive
improvement in our temporal validation. Coverage estimates below are expected
source scope, not measured completeness unless an executed experiment says so.

| Priority / factor | Hypothesis and evidence | Source / linkage | Availability, coverage, cost and next check |
| --- | --- | --- | --- |
| 1. Sponsor experience and workload | A sponsor's past delivery and simultaneous commitments may capture organizational capacity. This is a project hypothesis and Jai's practical feature group, not a causal claim. | First-public sponsor name plus public status-event history; B33. | Broad registry coverage, exact historical name only; subsidiaries/reorganizations remain unresolved. Low acquisition cost (already local), moderate event aggregation; strict-before/self/reversal tests. |
| 2. Recruitment burden and design complexity | Restrictive eligibility, comparator and site structure may affect accrual; see [Carlisle et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC4516407/). | Exact first-public core eligibility and location/arm children. | Planned—not achieved—enrollment/sites only. Broad but changing reporting completeness. Local counts inexpensive; test age/sex, criteria length/counts, planned countries/sites, duration and burden interactions. |
| 3. Disease/eligibility text | Registry text can add predictive information beyond basic structured fields; [2021 termination modeling study](https://www.nature.com/articles/s41598-021-82840-x) and [2023 design study](https://www.nature.com/articles/s41598-023-27416-7). | Historical title, summary, eligibility and conditions at exact NCT/version. | Start TF-IDF, fit vocabulary/reduction on training only; CPU and capped vocabulary. No reasoning-model document calls. Published results do not establish strict historical validity for our task. |
| 4. Observed development history | Prior phases, trial multiplicity and time since first observed development may distinguish continued development. [Wong et al.](https://pubmed.ncbi.nlm.nih.gov/29394327/) studied compound paths and phase transition variation. | B26 names/arms/phases, later verified ingredient/program mappings; B34 starts a name-only surrogate. | Name/alias/comparator ambiguity; registry onset is not necessarily true clinical onset. Keep uncertain and censored states. Never use eventual maximum phase or later fanout as early predictors. |
| 5. Financial resources × commitments | Cash, burn, financing and R&D commitments may constrain continued work; this is a plausible project hypothesis, not yet verified incremental prediction. | [SEC EDGAR APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces), sponsor→historical legal filer/CIK crosswalk. | Free/no key; partial public-company coverage and XBRL-era limitations. Small issuer pilot before bulk. Use filing availability, accession, units and correct durations; no restated figure filed after checkpoint. Do not map an old subsidiary to today's parent automatically. |
| 6. Public research funding | Award support may proxy resources for nonpublic/academic sponsors. | [NIH RePORTER API](https://api.reporter.nih.gov/), project identifiers or reviewed organization linkage. | Free API, incomplete non-NIH coverage; award-notice date is relevant, not fiscal year alone. Current corrections and public-release provenance need review; institution-wide funding is not a trial-specific budget. |
| 7. Competition and geography | Many simultaneous trials seeking similar participants may increase recruitment pressure. This is a new hypothesis, not a measured effect. | Historical condition/location records and strictly earlier public trial registrations. | Disease/site linkage approximate; avoid using later actual recruitment or sites. Moderate local aggregation cost; compare against simple time/area baselines. |
| 8. Macro financing conditions | Industry funding cycles may interact with small-sponsor workload and cash constraints. | Official dated interest-rate series and financing data with historical releases. | Low-dimensional, but few independent calendar periods; revisions and year confounding can dominate. Lower priority than trial-specific signals. |
| 9. Molecular/target information | Mechanism and related compounds may inform some progression outcomes, but complete molecular mapping is not needed for operational completion. | Candidate ChEMBL mappings, verified ingredients, historically dated publications. | Contemporary max-phase/approval annotations leak future development. Existing chemical candidates are retrospective identity evidence, not historical features. Acquire only after lower-cost baselines. |

The recruitment study concerns unsuccessful accrual, not our exact completion
endpoint. It found relevant associations but weak discrimination for a simple
model; it is motivation to test features, not an expected AUC promise. Terminated
trials can stop for efficacy, safety or business reasons; completion is not
proof that the intervention worked.

## Experiment sequence and decision rules

1. Reuse accepted B15 completion-only rows and historical timing. Establish
   matched design vs +sponsor experiments (B33) without requiring drug links.
2. Execute a separately named observed-registry continuation baseline (B34):
   name×phase first-public index → next pure phase registered within three
   calendar years. Complete follow-up for both classes, chronological split,
   names/shared-index-NCT purged, unresolved/immature histories retained.
3. Inspect errors and coverage. Add first-public operational/eligibility
   features, then inexpensive text, as separate matched experiments. Do not
   retain a feature merely because available or because one small cell improves.
4. Attempt a bounded financial-source pilot and sponsor–filer crosswalk if
   resources permit; evaluate on matched public-company observations and retain
   the broad model for everyone else. Private-company missingness is not zero
   cash. Record acquisition failures instead of pretending integration worked.
5. Extend confirmed identity and follow-up coverage for actual drug/program
   progression. Test fixed-horizon or survival/multi-state approaches according
   to ascertainment/censoring; do not multiply unrelated phase probabilities.

Every comparison records hypothesis, source, feature group, task, coverage,
baseline/updated AUC, paired delta/uncertainty, compute/acquisition cost and
limits. Calibration, stopping-class AP, Brier/log loss, subgroup support and
missing-label coverage accompany AUC. Pooled phase performance cannot replace
per-phase estimates. Repeated experiment selection uses development data:
record exposure and avoid presenting a repeatedly inspected validation cohort
as an untouched test. The final holdout stays sealed.

## External-source feasibility notes

The SEC provides free submissions and XBRL JSON APIs. Company Facts can preserve
individual filing facts, whereas the Frames API selects last-filed observations
for calendar periods; historical feature construction therefore needs the
underlying filing availability, not a current frame lookup. API access must
follow [SEC fair-access guidance](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data),
including an identified user agent and bounded requests. A fiscal period ending
before a trial does not imply its financial statement was public by that trial.
Cash is instantaneous; R&D and operating cash flow have durations and cannot
be summed across overlapping fiscal periods. No paid WRDS/Compustat access is
assumed. NIH RePORTER documents award notice and project budget fields, but
historical release and organization identity need explicit checks before use.

## Results are recorded separately

See the [task ledger](harness/TASK_LEDGER.md) and
[current state](harness/CURRENT_STATE.md). This document is supporting research
and prioritization, not evidence of an executed feature gain, external data
integration, accepted drug identity, or a fitted progression model.
