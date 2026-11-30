# All-trials completion prediction

This is a separate, pooled-phase analysis. Existing phase-by-phase models,
datasets, outputs and interrupted runs remain unchanged.

## Question

At a trial's first public registry checkpoint, can its design, sponsor's prior
track record and eligible organization-level resources predict completion?
Completion does not establish efficacy, statistical significance or approval.

```text
112,938 existing drug-trial rows, including combined/missing/other phases
  → first-public design + earlier sponsor history
  → separately dated company finances / institutional resources
  → one row per NCT; no earlier-phase link required
  → logistic regression / random forest / gradient boosting
  → rolling historical validation; final outcome holdout stays sealed
```

## What is being implemented

Two pooled training cohorts will be compared: all112938 existing records,
and68623 purePhase1/2/3 records. Both retain missing arms/resources and use
the same fixed outcomes/models/years. Fullcleanedtables remain unchanged.
Broad-trained and restricted-trained models will also be evaluated on the
same pure-phase validation rows; comparing only different-population AUCs
would not isolate the effect of changing the training cohort.

Current own-trial design/sponsor/resource inputs do **not** automatically
aggregate all earlier trials for the same drug. That richer extension would
require explicit drug links and latest-public-before-checkpoint earlier-trial
versions, with arms/results summarized without duplicating target rows.

- Reuse the accepted cleaned cohort and all-interventional sponsor history.
- Retain the cohort's 108,534 interventional, 4,015 observational and 389
  expanded-access records; report study-type breakdowns so the all-record
  analysis is not mistaken for Jai's interventional-only cohort.
- Adapt Jai's previous finished-trial count, first-trial flag and smoothed
  stopping rate to information publicly available before each checkpoint.
- Preserve missing arms, phases, histories and finances instead of dropping
  trials. Phase is an input, not a requirement for a separate phase model.
- Expand sponsor-first/year-first resource matching, distinguishing exact
  matches, probable associations, affiliation proxies and unresolved cases.
- Cache company histories once per needed CIK, then perform dated joins.
- Compare three **separate** outcome assumptions: confirmed completion versus
  stopping; the requested unknown-as-failed stress test; and documented
  completion within three calendar years with sufficient follow-up.

## Safeguards and interpretation

Jai's original SQL includes only COMPLETED, TERMINATED or WITHDRAWN trials;
his completed-versus-not-completed label therefore does **not** label ongoing
or unreported trials failures. Our unknown-as-failed experiment is a new
sensitivity, not a literal reproduction of his label rule. His reference
pipeline also uses start dates and an AACT snapshot; this track uses first-public
historical versions and recorded public availability. Identical scores are not
expected merely because similar estimators are used. Every unavailable or
adapted design feature must be listed in the generated parity report.

Unknown-as-failed negatives are assumed, not confirmed failures. Documented
completion within a time window is not eventual lifetime completion. Do not
compare different target definitions as though their AUCs measured the same
question. Missing financial amounts remain unknown, never zero dollars.

Current-directory company identities and probable associations are explicit
retrospective sensitivities, not verified historical legal identity. Financial
filings must still predate the prediction checkpoint. Institutional annual
release/vintage assumptions remain visible; a university affiliation is not
proof the hospital has the university's own balance sheet. Avoid double-counting
parent/child funding and keep NIH awards separate from R&D expenditure.

Train-only preprocessing, frozen feature/model settings, dated label
availability, independent source/model checks, bounded repairs and the existing
supervisor apply. Prior development scores have already been seen; these are
development-adaptive experiments, not a fresh final test.

## Execution status

The full112938-row historical data replay and independent raw-source replay
have passed. A six-fit real-data pilot also passed independent model,
probability, preprocessing and metric reproduction. Its validation sample
has only50trials: it checks execution, not scientific performance.

Six full core runs are planned: three outcomes × two cohorts, four historical
years, three fixed models and two core feature groups. The first run saved
18 completed fits before a usage-monitor timeout stopped execution. An
independent reviewer verified those saved files. The checkpoint-preserving
retry **completed successfully**: it reused all 18 fits and finished the six
remaining cells, without changing the models or scientific rules. This first
24-fit batch is the broad-cohort confirmed-outcome experiment; the other five
batches are still pending. Its independent numerical replay is underway.

All **209 focused tests passed** against the staged code. This is a focused
engineering result, not a claim that the entire historical suite is green:
two previously recorded B35 failures remain unresolved.

The first full batch passed independent numerical replay: 24 serialized
models, 32 fold reports, eight aggregates and 161,008 saved prediction rows
reproduced. On the same 20,126 known-outcome validation trials, random-forest
ROC-AUC improved from **0.6657 (design)** to **0.6832 (+ sponsor history)**;
boosting improved from **0.6568 to 0.6830**. These are development ranking
scores, not percent accuracy or evidence of efficacy.

### Unfinished at the requested Git checkpoint

- Five other full core batches: the pure-phase confirmed-outcome comparison,
  and both cohorts for unknown-as-zero and three-year documentation.
- Expanded resources: the reviewed plan is ready, but the five-download
  acquisition pilot, full acquisition, final feature audits and model fits
  have not run.
- Earlier-phase evidence: source timing/link tests passed; the real-data
  pilot, full evidence build and independent data review have not run.
- Optional earlier-evidence/resource runner: independent review found an
  author-alias approval-gate defect. Repair2 is authorized but not implemented;
  no real B53 fit is approved. Passing unit tests did not override this FAIL.
- Final matched-cohort comparisons, resource/prior-effect conclusions and
  refreshed graphs depend on those unfinished analyses.

The user requested an immediate code/documentation checkpoint on
`leo/giannis`, without waiting for these remaining tasks. Downloaded records,
credentials and serialized models stay outside Git. Main is unchanged.

## Understand the row counts

**Millions of versions are not millions of independent trials.** The source
inventory has4496043 core versions and613405 trial-history metadata records.
One trial can have many updates. Arms, interventions, measurements and adverse
event categories create additional child rows; they are not independent model
examples and cannot be counted as extra independent trials.

This analysis inherits112938 eligible first-public2005–19 records with a
recorded DRUG intervention. It is not every record in the entire registry.
We have not reconstructed a numerical waterfall for every earlier legacy
filter here, so the difference from613405 must not be attributed to one
invented cleaning rule.

| First-public phase category | Trials |
| --- | ---: |
| PurePhase1 | 19343 |
| PurePhase2 | 29704 |
| PurePhase3 | 19576 |
| Mixed/other, includingPhase4/early/NA | 39911 |
| Missing phase | 4404 |
| **Broad total** | **112938** |
| **Additional purePhase1/2/3 sensitivity** | **68623** |

The44315 records outside the pure-phase cut are **not discarded from the
broad analysis** and are not all unlinked trials. We retain22923 records
without arm rows. There are108534interventional,4015observational and389
expanded-access records; results for these study types need separate context.

**Check your understanding:** Why would repeating a trial's ten versions as
ten independent training examples make the evaluation misleading?

## Outcomes: three questions, not three names for the same answer

These actual counts describe the complete cleaned cohort at the exclusive
2024-01-01 observation boundary. Training-fold counts are smaller because a
2016 forecast cannot train on outcomes first reported in2020.

| Outcome state | Broad112938 | Pure68623 |
| --- | ---: | ---: |
| Confirmed completed | 55758 | 34865 |
| Confirmed terminated/withdrawn | 15336 | 9298 |
| Reference unresolved/invalid | 41844 | 24460 |
| Unknown-zero: all assigned negative | 57180 | 33758 |
| Three-year documented completion | 29419 | 19085 |
| Three-year no documented completion | 71123 | 40857 |
| Three-year unknown/invalid | 12396 | 8681 |

For the broad reference outcome, the41844 unknowns comprise23926 without
terminal documentation by the cutoff,13803 with an invalid/unusable first
completed-date record,4111 reopened/contradictory after first terminal, and4
with contradictory statuses on the same public day. Unknown does **not** mean
the drug failed, the sponsor went bankrupt, or the trial never completed.

- **Reference:** fit on known completed versus known stopped outcomes. The
  broad cohort supplies71094 known labels overall; the pure subset supplies
  44163. Missing labels stay in the audit tables, not in this fit's target.
- **Unknown-zero:** explicitly assume every reference unknown is negative.
  The57180 broad negatives combine15336 confirmed stops with41844 assumed
  negatives. This tests the user's pessimistic assumption; it does not turn
  the41844 assumptions into verified clinical failures.
- **Three-year:** ask whether a valid completion was publicly documented
  within three calendar years. A mature negative means no qualifying
  documentation within that window, not eventual lifetime failure. Invalid
  or contradictory records remain unknown rather than silently negative.

The broad reference and three-year datasets have over50000 usable labels
overall. The pure reference cut does not; it is an additional sensitivity,
not a reason to inflate the dataset with repeated arms or versions. The
course rubric's row requirement and the number of independent labeled
examples must be reported separately and honestly.

**Check your understanding:** In the unknown-zero experiment, can an assigned
negative be described as a confirmed failed trial? Why not?

## How the cleaned tables connect

**Keep rich source tables; create a narrow model table.** We do not erase the
arms/text/results simply because a forest needs one row per target NCT.

```text
Historical registry versions: NCT + version + public date
  → exact-version arms / interventions / links / outcomes / safety / text
  → first-public target design                    [predictor inputs]
  → earlier sponsor history, strictly dated       [predictor inputs]
  → dated source disclosures                      [optional inputs]
  → selected earlier Phase1/2 evidence             [optional inputs]
  → ONE target row per NCT

Later target statuses → separate label table → scoring only, NEVER inputs
```

The implemented B48 data directory contains:

| File | Grain and purpose |
| --- | --- |
| `input_keys.parquet` | One exact NCT/first-public-version/date key per target |
| `feature_rows.parquet` | One target row:44design inputs plus3sponsor inputs and audit keys |
| `identity_history_audit.parquet` | Sponsor identity/count/date provenance, not extra predictors |
| `status_history.parquet` | Only scoped target versions publicly dated before2024; label audit |
| `label_rows.parquet` | Original terminal/reversal/contradiction fields, separate from inputs |
| `folds/` | Year/outcome train and validation keys, labels, assumptions and reasons |
| `candidate_names.parquet` | Recorded-name overlap audit; not verified drug identities |
| `feature_parity.json` | Actual Jai-feature mappings, adaptations and unavailable fields |

B49 adds separate candidate/decision tables, needed-company lists, raw-source
bindings, selected financial/institution facts and all-target numeric resource
tables. B52 is an additional implementation under audit: it retains target–
prior mappings and selected-version child caches before constructing numeric
earlier-evidence summaries. Neither adds duplicate target rows to manufacture
a larger training sample. B52 results are not yet claimed as executed.

**Check your understanding:** Why keep the later target outcome in a separate
table even though the model needs it during training?

## What the first-public predictor can see

**44 design inputs** include study type, allocation, intervention model,
purpose, masking, sponsor class, phase, planned enrollment, arm/intervention/
link/alias counts, and missingness/structural-quality indicators. Additional
historical inputs include age/sex/healthy-volunteer eligibility, DMC, recorded
planned start year, collaborator/condition/planned-outcome counts and comparator
flags. Counts are not clinical dose extraction; a condition count is not a
disease-area classification.

**Three sponsor inputs** adapt Jai's approach: observed prior finished trials,
smoothed prior stop rate and an observed first-trial flag. These use other
interventional records publicly known before the checkpoint, including nondrug
studies. The flag means first in this observed history, not proof the company
has never conducted a trial. Missing history is not fabricated success.

**Optional resources:** financial values use disclosures filed before the
checkpoint, not the fiscal-year number alone. NIH awards and university R&D
are distinct measures. An affiliated university's resources are a marked
proxy, not the hospital's own balance sheet. Exact/probable current identities
and revised institutional data remain retrospective qualifications.

**Optional earlier-phase evidence:** Phase2 gets eligible earlierPhase1;
Phase3 gets eligible earlierPhase1/2. Choose the latest whole earlier record
strictly public before the target checkpoint, verify the recorded drug/arm
association still holds, and never carry retracted results forward. Preserve
individual arms, treatments, numeric measurements, safety totals and text.
Unsupported links/results remain unavailable; the target stays in the cohort.

The first extension uses structured reporting/safety summaries, **not NLP**.
It does not average pain scores with tumor volumes or interpret any p-value
as proof a drug worked. Dose/schedule prose remains available for later work,
but reliable structured dose/regimen parsing has not been claimed.

**Forbidden inputs:** target completion status/date, its later results,
later target text revisions, future sponsor outcomes, later financial filings,
current drug approval/max-phase fields, and raw match-confidence/audit IDs.

**Check your understanding:** If a Phase1 result is posted after the Phase2
checkpoint, should the public-data model receive it?

## How the models and validation work

```text
Training years before2016 + labels public before2016 → predict2016 trials
Training years before2017 + labels public before2017 → predict2017 trials
Training years before2018 + labels public before2018 → predict2018 trials
Training years before2019 + labels public before2019 → predict2019 trials
```

Validation outcomes are observed only before2024. Three-year training rows
must have completed their follow-up window before that fold's training cutoff.
Missing-value medians, scaling and category encodings are fitted only on each
training partition. No test-set fitting, random resampling across time or
outcome-driven feature/parameter selection is authorized.

- **Logistic regression:** a transparent additive comparison with fixed
  regularization. It helps determine whether complex trees are necessary.
- **Random forest:**1000trees, minimum5trials per leaf, two training workers.
  Average class probabilities, not a claim that1000independent clinical
  experts agree. More trees stabilize the ensemble; they cannot fix leakage
  or incorrect labels.
- **Gradient boosting:**200small sequential trees, learning rate0.05,
  up to15leaves/tree and minimum20trials/leaf. Each addition improves the
  training loss; it does not automatically improve future-year predictions.
- **Simple references:** training prevalence and training phase-category
  rates, both evaluated on exactly the same validation trials.

We report ROC-AUC, precision-recall measures for both classes, Brier score,
log loss and calibration, with year/phase/study-type diagnostics and sponsor-
cluster uncertainty. AUC0.68 would mean roughly68% correct ranking of a
random positive–negative pair, **not68% accuracy or a68% individual chance
of completion**. An individual probability also needs calibration evidence.

Both broad-trained and pure-trained models are checked on the same pure-phase
validation keys. Otherwise a better overall AUC could simply reflect easier
trials rather than better training. Shared recorded drug names are audited;
dated knowledge from earlier trials is legitimate input, not automatically
leakage. It does limit claims about wholly unseen drugs/programs.

**Check your understanding:** Why can AUC rise when the evaluation population
changes even if the model itself did not improve?

## What the independent checks already caught

**Passing tests are necessary, not sufficient.** Independent adversarial and
real-data checks caught defects missed by the original focused tests:

- Same-day terminal/status mixtures could create false fresh completion
  labels. The repaired public-day guard and contradiction rules correct4
  actual reference labels and retain their original audit records.
- Similar personal names could be mistaken for companies in SEC matching.
  Official organizational context is now required for both match tiers.
- Western and Eastern Michigan universities are not interchangeable merely
  because their strings are close. Direction/campus conflicts and generic
  biotech-sector-only overlaps require rejection, while plausible corporate
  typos remain eligible as probable associations.
- B52 synthetic boundary tests exposed wrong-date child payload projection
  before rejection and incomplete co-intervention counting. Its targeted
  repair is required before any real earlier-evidence pilot is approved.

Each has exact evidence and a bounded repair history in the ledger. Source
correctness, executable real-data checks and predictive performance are three
different achievements; none substitutes for the others.

See the [prospective task ledger](../harness/TASK_LEDGER.md),
[current verified state](../harness/CURRENT_STATE.md) and
[execution rules](../harness/EXECUTION_RULES.md).

Underlying registry records: ClinicalTrials.gov. Historical versions:
Anamnesis Data, CC BY-NC 4.0; retain the dataset attribution and full citation
in the [parent project README](../README.md).
