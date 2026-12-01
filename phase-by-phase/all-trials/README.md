# All-trials completion prediction

## Current checkpoint — November 30

- **Core:** six runs / 144 models independently replayed.
- **Earlier-phase extension:** six runs / 72 additional models independently replayed.
- **Resources only:** all six batches independently passed numerical review.
  One lost original launcher exit remains unknown; a separate supervised
  verification exited zero. This does not invent an original successful exit.
- **Resources + earlier evidence:** allsix comparisons independently accepted
  (72models). Final recovery22 exitedzero, preserved four fits and fitted only
  eight unfinished plans; all87originalfiles unchanged. Numerical replay
  passed12models/59,718keyed probabilities in95.30s. Original21failedexit1
  remains recorded; original3600s deadline was not reset.
- **Development sweep complete:** 432distinct completed model cells across
  core, prior-only, resources and combined groups. No training or numerical
  review remains pending for this fixed pooled sweep. This is not completion
  of every older phase-specific, NLP or final-test task.
- **Final holdout:** sealed; no final-test performance claim.

This is a completed development checkpoint. Older descriptions of active
queues below are historical, not evidence that those processes remain alive.

### Final three-year completion results

These are matched within each cohort and concern documented completion
within three calendar years, not eventual clinical success.

| Inputs | Broad RF | Broad boosting | Pure1/2/3 RF | Pure1/2/3 boosting |
| --- | ---: | ---: | ---: | ---: |
| Design + sponsor history | .7881 | .7854 | .8412 | .8411 |
| + earlier-phase evidence | .7871 | .7858 | .8409 | .8406 |
| + resources instead | .7843 | .7838 | .8391 | .8405 |
| + resources + earlier evidence | .7833 | .7857 | .8384 | .8409 |

**Conclusion:** no consistent added-information ranking improvement under
these fixed specifications. More matching coverage is not automatically more
predictive value. Do not tune against the sealed final holdout to reverse a
negative finding. RF1000trees/HGB200iterations and all input definitions stayed
fixed; recovery changed execution mechanics only.

## Executed code evaluations and leakage checks

The final combined current-source regression command exited zero:
**247 passed in31.24s**, including the monitoring and repaired recovery code.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src:phase-by-phase/harness .venv/bin/python -m pytest phase-by-phase/tests/test_all_trials_b48.py phase-by-phase/tests/test_all_trials_resources_b49.py phase-by-phase/tests/test_prior_phase_public_b52.py phase-by-phase/tests/test_prior_phase_models_b53.py phase-by-phase/tests/test_supervisor.py phase-by-phase/tests/test_run_remaining_execution.py phase-by-phase/tests/test_resume_b53_execution.py -q
```

The latest focused regression command exited zero: **198 passed in18.22s**.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src:phase-by-phase/harness .venv/bin/python -m pytest phase-by-phase/tests/test_all_trials_b48.py phase-by-phase/tests/test_all_trials_resources_b49.py phase-by-phase/tests/test_prior_phase_public_b52.py phase-by-phase/tests/test_prior_phase_models_b53.py -q
```

These are synthetic/adversarial code checks, including actual DuckDB queries
on fixtures and real estimator fits on synthetic missing/unseen categories:

| Check | What must happen |
| --- | --- |
| Historical outcome cutoff | A completion first public on/after a training cutoff is not already-known training success. |
| Already-known outcomes | A target already terminal at its checkpoint cannot masquerade as a new forecast. |
| Calendar horizon | Three-year maturity handles leap days, anniversaries, reopened records and contradictory statuses explicitly. |
| Final holdout | Status projections reject 2024+ outcome rows and out-of-scope trial IDs. |
| Sponsor track record | Only past available outcomes contribute; no future global prior is fitted. |
| Version/child joins | Trial/version keys must match; earlier evidence must be strictly before the target checkpoint. |
| No stale results | Select the latest whole earlier-trial version; removed fields cannot survive from an older version. |
| Treatment attribution | Exclude controls/ambiguous combination attribution; preserve unknowns and valid safety denominators. |
| Financial availability | Filing must precede the checkpoint; exact/probable branches replace rather than duplicate amounts. |
| Institution/unit policy | Date-boundary rules apply; NIH dollars and NSF thousands remain separate measures. |
| Source integrity | Tampered bodies, metadata, URLs, hashes and missing journal bindings fail closed; unattempted downloads are not invented 404s. |
| Predictor firewall | Only declared columns enter fitting; own future status/results, identifiers and audit text cannot become predictors. |
| Fair comparison | Duplicate/missing keys, changed labels, wrong cohort/year/group and incomplete baselines are rejected. |
| Train-only preprocessing | Imputation/encoding/scaling fit on training rows; unknown validation categories remain supported. |
| Saved-model execution | Fixed estimators fit, serialize, reload in a fresh process and reproduce predictions. |
| Independent acceptance | A generic data pass or the author's own approval cannot authorize baseline/model reuse. |

Separate **real-data audits** authenticated the full trial/resource/prior
artifacts; the prior audit rederived all33 numeric evidence columns. Separate
**numerical model reviews** reload completed models, replay saved validation
probabilities, check exact keys/labels/settings and recompute AUC, average
precision, Brier score and log loss. Passing synthetic tests alone is not a
real-data audit or evidence that resources improve predictions.

### What actually enters the estimators

**44 design fields → +3 sponsor-history fields → +45 resource fields →
optionally +33 earlier-phase evidence fields.** The richest fixed comparison
has125 inputs; core has47. Exact-only and exact-plus-probable resource
matching are alternative branches, not90 resource fields stacked together.

- **Design:** first-public study type, phase, randomization/allocation,
  masking, intervention model/purpose, sponsor class, planned enrollment,
  arm/intervention/link counts, age/sex/healthy-volunteer eligibility,
  comparator flags, condition/outcome counts and explicit missingness.
- **Sponsor:** previously finished-trial count, smoothed prior stopping rate,
  and first-trial indicator, constructed from already-public history.
- **Resources:** observed flags, signed-log amounts and ages for company
  cash/assets/liabilities/R&D/operating cash flow/revenue; cash-to-assets and
  R&D-to-assets; NIH award counts/funding and NSF higher-education R&D
  categories, with their observation flags and ages.
- **Earlier phases:** eligible trial/arm/regimen/design-pattern counts,
  available enrollment and completion/stopping summaries, primary-reporting
  coverage and valid-denominator serious-adverse-event summaries. A count of
  reported p-values is coverage, not an efficacy grade. Phase2 gets eligible
  Phase1 history; Phase3 gets eligible Phase1/2 history. Missing history does
  not remove the target trial.

**Not inputs:** the target's own eventual completion/results/stopping reason,
later revised enrollment, future Phase3 evidence, raw names/NCT IDs, or free
text/embeddings. Later target records supply labels only. Rich raw/cleaned
child tables remain available for later separately declared text work.

**Remaining scientific limits:** current company identities, probable
associations, hospital/university affiliations and revised annual institution
vintages are retrospective sensitivity assumptions. These tests do not prove
historical legal identity or original publication vintage. Same-name drug
links remain candidate associations, not verified ingredient/indication
matches. Time-split validation allows recurring sponsors/drugs and is not a
claim about entirely unseen organizations or drugs. Repeated development
comparisons have already been seen; the final holdout remains sealed.

The exact push-checkpoint test command passed **81 tests in 31.81 seconds**:
`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src:phase-by-phase/harness .venv/bin/python -m pytest phase-by-phase/tests/test_prior_phase_models_b53.py phase-by-phase/tests/test_supervisor.py phase-by-phase/tests/test_run_remaining_execution.py phase-by-phase/tests/test_resume_b53_execution.py -q`.
This is a focused source/recovery regression result, not a full historical-suite
pass or an additional scientific performance evaluation.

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

Core design/sponsor/resource inputs do not automatically aggregate earlier
trials. The separately audited B52 extension now builds that layer: eligible
Phase1 evidence for Phase2 targets, and Phase1/2 evidence for Phase3 targets,
using each earlier trial's latest public version strictly before the target
checkpoint. Whole-name links remain candidate associations, not verified
ingredient/indication identity. Missing links do not remove target rows.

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

All six full core runs completed and passed independent numerical replay:
three outcomes × two cohorts × four historical years × three fixed models ×
two core feature groups =144fitted models. Interrupted reference/all and
unknown-zero/all runs preserved18 and23completed fits respectively and ran
only their missing cells. No data/scientific model rule changed for recovery.

At the pushed checkpoint, **209 focused tests passed** against its staged
code. The subsequent final B53gate repair passed41builder tests and27affected
independent tests; the monitor repair passed12tests in both executions. These
are scoped engineering results, not a claim the entire historical suite is
green: two previously recorded B35 failures remain unresolved.

The subsequent bounded-retry wrapper and monitor regression command passed
18tests in0.13s. Its six mocked execution cases also passed independently
in0.06s: original/remaining time caps, fresh usage checks and TERM→KILL cleanup,
without launching any real child process or model. The scientific runner is
unchanged; this tests recovery mechanics, not model performance.

The first full batch passed independent numerical replay: 24 serialized
models, 32 fold reports, eight aggregates and 161,008 saved prediction rows
reproduced. On the same 20,126 known-outcome validation trials, random-forest
ROC-AUC improved from **0.6657 (design)** to **0.6832 (+ sponsor history)**;
boosting improved from **0.6568 to 0.6830**. These are development ranking
scores, not percent accuracy or evidence of efficacy.

### Verified core results: design + sponsor history

| Separate target | Training/validation cohort | Validation trials | RF AUC | Boosting AUC | RF Brier ↓ |
| --- | --- | ---: | ---: | ---: | ---: |
| Confirmed completion vs stopping | Broad | 20,126 | 0.6832 | 0.6830 | 0.1666 |
| Confirmed completion vs stopping | Pure1/2/3 | 12,324 | 0.6854 | 0.6801 | 0.1674 |
| Unknown-as-zero sensitivity | Broad | 35,140 | 0.6710 | 0.6565 | 0.3409 |
| Unknown-as-zero sensitivity | Pure1/2/3 | 20,420 | 0.7092 | 0.6959 | 0.3417 |
| Completion documented within3years | Broad | 34,296 | 0.7881 | 0.7854 | 0.1570 |
| Completion documented within3years | Pure1/2/3 | 19,906 | 0.8412 | 0.8411 | 0.1439 |

These rows answer different questions and sometimes evaluate different
populations. The0.8412does **not** replace the0.6832eventual-completion score:
it concerns three-year documentation in pure-phase trials. AUC is ranking,
not percent correct. In the same reviewed three-year artifacts, a training-only
phase-category-rate baseline has AUC0.5894broad/0.6402pure, versus
RF0.7881/0.8412. Pure-phase RF AUC by validation year is0.8292(2016),
0.8357(2017),0.8421(2018),0.8584(2019); the pooled score is therefore not
solely an across-year aggregation effect. These checks do not establish that
all timing/identity assumptions are correct, or that a later-year rise is
caused by model improvement rather than a changing trial population.
Unknown-as-zero has poor calibration: broad RF logloss
1.0332 and Brier0.3409; boosting logloss2.1510/Brier0.4319. Earlier training
cutoffs contain unresolved trials that later mature, making the blanket
negative assumption especially problematic. This is a sensitivity result,
not evidence those trials clinically failed or a reliable individual probability.

To isolate the training-cohort change, independent checks matched the exact
same pure-phase validation keys/labels/years for120comparisons:

| Target, same pure validation population | Trials | Broad-trained RF+sponsor | Pure-trained RF+sponsor |
| --- | ---: | ---: | ---: |
| Confirmed reference | 12,324 | 0.6874 | 0.6854 |
| Unknown-as-zero | 20,420 | 0.7141 | 0.7092 |
| Three-year documentation | 19,906 | 0.8425 | 0.8412 |

The broad-trained point estimates are slightly higher on these matched rows.
This is descriptive development evidence, not a multiplicity-adjusted
significance claim or proof it will win on the sealed final holdout.

### Verified earlier-phase extension: confirmed reference

Both full reference core-prior runs passed independent numerical replay:
12newmodels each, with exact-key baseline probabilities reused.

| Cohort | RF baseline AUC → +prior | Boosting baseline AUC → +prior | RF Brier baseline → +prior |
| --- | --- | --- | --- |
| Broad,20,126trials | 0.6832 → 0.6818 | 0.6830 → 0.6803 | 0.1666 → 0.1646 |
| Pure1/2/3,12,324trials | 0.6854 → 0.6820 | 0.6801 → 0.6815 | 0.1674 → 0.1658 |

Earlier summaries do not deliver a clear ranking improvement here; RF
probability error improves modestly even while its AUC declines. Sparse
reported prior evidence, candidate-not-verified drug links and conservative
attribution limit interpretation. Do not tune away an unfavorable result.
Resource and other-outcome extensions are reported only after their own
complete numerical reviews, not from partial per-year logs.

All six core-prior batches are now complete and independently accepted:
72new fits, with the existing core baseline probabilities reused. The other
four accepted comparisons are:

| Separate target/cohort | RF baseline AUC → +prior | Boosting baseline AUC → +prior | RF Brier baseline → +prior |
| --- | --- | --- | --- |
| Unknown-as-zero, broad | 0.6710 → 0.6795 | 0.6565 → 0.6543 | 0.3409 → 0.3265 |
| Unknown-as-zero, pure1/2/3 | 0.7092 → 0.7144 | 0.6959 → 0.6981 | 0.3417 → 0.3271 |
| Three-year documentation, broad | 0.7881 → 0.7871 | 0.7854 → 0.7858 | 0.1570 → 0.1575 |
| Three-year documentation, pure1/2/3 | 0.8412 → 0.8409 | 0.8411 → 0.8406 | 0.1439 → 0.1444 |

The small unknown-as-zero RF gain does not cure its problematic target
assumption or poor probability calibration. Three-year ranking changes are
near zero, with slightly worse RF probability error. These are same-key
descriptive comparisons, not a reason to change the frozen models or declare
earlier-phase evidence useless in general.

### Verified expanded resources: broad confirmed reference

The first full resource run completed24fits and passed independent replay of
253output hashes,24portable models and120,756saved probabilities. A separate
30-row descriptive comparison verified the same20,126validation NCTs and
labels for core, exact-resource and probable-resource predictions.

| Model, same20,126trials | Design+sponsor AUC | +exact resources | +exact/probable resources |
| --- | ---: | ---: | ---: |
| Logistic | 0.6541 | 0.6573 | 0.6594 |
| Random forest | 0.6832 | 0.6842 | 0.6858 |
| Gradient boosting | 0.6830 | 0.6833 | 0.6821 |

RF Brier improves0.1666→0.1642→0.1638; logloss0.5076→0.5020→0.5012.
The ranking gains are small/mixed, not a significance claim. Greater matching
coverage does not prove greater identity accuracy or a causal funding effect.
Financial/institution features are one pooled feature layer, **not separate
company-only and university-only prediction cohorts**. Missing resources do
not exclude trials. Current-identity and revised-annual-vintage qualifications
remain; this is not proof of a fully original-vintage resource forecast.

Independent baseline reuse and the12-fit resource+prior gate are issued for
this completed run. Other resource runs and combined runs remain in their
fixed queues; no baseline refits, new matching search or result-based tuning.

The pure-phase confirmed-reference resource run also passed independent
replay:24models/253hashes/73,944saved probabilities, compared on the same
12,324trials. It does **not** show a meaningful ranking gain:

| Model, same12,324pure-phase trials | Design+sponsor AUC | +exact resources | +exact/probable resources |
| --- | ---: | ---: | ---: |
| Logistic | 0.6682 | 0.6667 | 0.6655 |
| Random forest | 0.6854 | 0.6845 | 0.6852 |
| Gradient boosting | 0.6801 | 0.6794 | 0.6782 |

Keep this negative result alongside the small broad-cohort gain. The two
tables have different validation populations; comparing their absolute AUCs
does not isolate the effect of adding resources.

### Verified combined inputs: confirmed reference

Both combined reference runs passed independent numerical replay,12newfits
each. They reuse the accepted exact/probable-resource baseline probabilities
on identical trials; no baseline is refitted.

| Cohort/model | +resources AUC | +resources and earlier-phase evidence AUC |
| --- | ---: | ---: |
| Broad / random forest | 0.6858 | 0.6838 |
| Broad / boosting | 0.6821 | 0.6811 |
| Broad / logistic | 0.6594 | 0.6557 |
| Pure1/2/3 / random forest | 0.6852 | 0.6820 |
| Pure1/2/3 / boosting | 0.6782 | 0.6773 |
| Pure1/2/3 / logistic | 0.6655 | 0.6599 |

RF Brier changes0.1638→0.1632broad and0.1647→0.1645pure: slightly lower
probability error despite lower ranking AUC. The combined layer is not a
clear ranking improvement. These are development comparisons, not evidence
that added funding or earlier results cause an outcome.

The unknown-as-zero broad resource-only run is also independently accepted:
RF core/exact/probable AUC0.6710/0.6745/0.6739; boosting0.6565/0.6575/0.6551;
logistic0.6642/0.6602/0.6529 on the same35,140NCTs. Mixed small changes do not
fix the unknown-as-zero label/calibration problem described above.

### Additional independently verified comparisons

Allsix resource-only batches passed. The remaining resource-only RF results
are three-year broad0.7881→0.7843, three-year pure0.8412→0.8391 and
unknown-zero pure0.7092→0.7119 (core→exact/probable resources).

Combined unknown-zero/pure and three-year/broad runs then passed independent
replay of12models each:61,260 and102,888keyed probability rows respectively.

| Same-key target/cohort | Model | Resources AUC | Resources + earlier evidence AUC |
| --- | --- | ---: | ---: |
| Unknown-zero / pure1/2/3 | RF | 0.7119 | 0.7116 |
| Unknown-zero / pure1/2/3 | Boosting | 0.6989 | 0.7013 |
| Unknown-zero / pure1/2/3 | Logistic | 0.6801 | 0.6790 |
| Three-year / broad | RF | 0.7843 | 0.7833 |
| Three-year / broad | Boosting | 0.7838 | 0.7857 |
| Three-year / broad | Logistic | 0.7608 | 0.7597 |

Unknown-zero/pure RF paired delta-AUC interval[-.002187,.001498] includes
zero; Brier improves.3328→.3234 but calibration remains poor. Broad three-year
RF paired delta interval[-.001839,-.000026] is slightly negative; Brier
worsens.158175→.158554. These are200-draw pointwise sponsor-cluster bootstrap
intervals, not multiplicity-adjusted discovery claims. Small mixed changes
are not evidence of a generally superior added-information model. The final
three-year/pure combined run also independently passed:
RF.839102→.838409, boosting.840452→.840950, logistic.818725→.816384.
RF paired delta-AUC interval[-.001693,.000195] and boosting interval
[-.000190,.001263] include zero; RF Brier.145022→.145514 is slightly worse.
Allsix combined comparisons are now numerically accepted.

### Earlier execution history (superseded by the completed checkpoint above)

- Both confirmed-outcome core runs passed independent model/prediction/metric
  replay. On the identical12,324 pure-phase validation rows, broad-trained
  RF+sponsor AUC0.6874 versus pure-trained0.6854; boosting0.6864 versus0.6801.
  These are descriptive development comparisons, not significance claims.
- All six core batches completed and passed independent final numerical
  reviews; same-pure validation comparisons also passed. Unknown-as-zero/all
  recovery preserved23finished models and fitted only one missing model.
- Full earlier-public evidence passed exhaustive173-file/source/key/date/
  attribution and33-feature checks:112,938targets retained,466,273selected
  versions,172,456allowed result versions. Eligible Phase1 evidence exists
  for5,204targets and Phase2 for2,412; counts can overlap. Two reference
  core-prior model runs completed and passed independent checks,12newfits
  each, with accepted baseline probabilities reused rather than refitted.
- The optional approval-gate defect was repaired and independently checked.
  This does not retroactively erase its original rejection or authorize an
  experiment without an exact data/baseline gate.
- Full SEC acquisition processed all1,259needed company IDs:523compatible
  responses and736source404unknowns. It made737missing requests, reusing the
  remaining cache. The final full resource join and light independent audit
  passed; each matching branch retains112,938keys. NIH/NSF annual facts were
  reused rather than downloaded again. Six exact resource-model gates are
  approved; model comparisons remain pending.
- DuckDB joins are bounded to2GiB/two threads/no spill; heavy model jobs are
  staggered, fixed to two threads. Source/model checkpoints are reused and
  no unchanged full-data cleaning or exhaustive financial identity review is
  repeated. Models themselves run in scikit-learn, not DuckDB.

| Full joined resource coverage | Exact matches | Exact + probable associations |
| --- | ---: | ---: |
| Trial rows retained | 112,938 | 112,938 |
| Company financial values observed | 4,283 | 6,599 |
| Institutional funding/R&D values observed | 18,095 | 24,697 |
| Either type observed, without double-counting trials | 21,420 | 29,371 |
| Date-eligible company IDs contributing financial values | 164 | 357 |

The previous financial cache supplied4,252trials/158company IDs. Expansion
therefore adds2,347financially observed trials in the probable-association
branch, not112,938new financial histories. More source responses do not
guarantee a filing existed before an old prediction checkpoint. A404 is a
source gap, not zero resources or proof a company failed. Institutional values
remain qualified annual-policy/revised-vintage inputs; probable names and
affiliation proxies are not verified historical legal identities. These
limitations remain when interpreting any resource-model score.

### Historical unfinished list at commit213bc9c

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
tables. The fully built and independently audited B52 layer retains target–
prior mappings and selected-version child caches before constructing33numeric
earlier-evidence summaries. Neither adds duplicate target rows to manufacture
a larger training sample. Its full reference/all model run has also passed
independent numerical replay; other comparisons have separate execution gates.

**Check your understanding:** Why keep the later target outcome in a separate
table even though the model needs it during training?

## What the first-public predictor can see

| Frozen feature group | Model input columns before encoding |
| --- | ---: |
| Design | 44 |
| Design + sponsor history | 47 |
| Design + sponsor + earlier-phase summaries | 80 |
| Design + sponsor + resources, either matching branch | 92 |
| Design + sponsor + resources + earlier-phase summaries | 125 |

Resource branches are alternatives, not45+45columns stacked together.
The33earlier-evidence and45resource columns include observation/missingness
and timing/count summaries; they are not that many separately measured
clinical effects. Audit IDs/text/outcome labels are excluded from these counts.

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

## Execution and optimization: what actually runs

**Parquet source files → bounded DuckDB joins → narrow numeric feature rows →
scikit-learn models → saved predictions → independent metric replay.**

- Scope sponsors/company IDs and checkpoint years before HTTP. Download each
  needed company history once, reuse cached compatible/404 responses, then
  select only disclosures available before each trial's checkpoint.
- Read only needed Parquet columns and exact NCT/version/date keys. Earlier
  evidence is selected in year partitions before bringing child payloads into
  memory; do not form a global trial×allversions×allarms Cartesian join.
- Keep rich text/arm/result caches separate from the narrow model input.
  Small pandas tables bridge preparation and scikit-learn; DuckDB is not the
  forest-training engine.
- Limit DuckDB to2GiB/two threads, disable spill, and train with two threads.
  Stagger at mosttwo heavy model jobs rather than launching every experiment
  simultaneously on this8GiB-memory computer. Mandatory8GiBfree disk and live
  usage guards still stop an unsafe job.
- Preserve completed model cells and authenticate their hashes before reuse.
  The two interrupted core runs reused18 and23finished cells respectively;
  no extra trees were trained just to reproduce completed work.
- Optional earlier-evidence runs fit only12newcells and reuse accepted
  baseline probabilities. New model files use lossless xz compression; all
  1,000forest trees remain intact. No quantization/tree removal or score-driven
  parameter changes are used.
- Independent checks run once per new completed artifact; unchanged accepted
  raw data, matching decisions and model results are not repeatedly rebuilt.

Actual commands are recorded in each supervisor log under
`../data/processed/b48_supervisor_2026-11-30_v1/`,
`../data/processed/b49_supervisor_2026-11-30_v1/` and
`../data/processed/b53_supervisor_2026-11-30_v1/`.
For example, these **executed** commands were launched from the repository
root with the project environment and existing independent gates:

```sh
PYTHONPATH=phase-by-phase/src .venv/bin/python -u \
  -m phase_by_phase.all_trials_resources_b49 acquire \
  --plan phase-by-phase/data/processed/b49_plan_2026-11-30_v3 \
  --out phase-by-phase/data/processed/b49_sources_full_2026-11-30_v2 \
  --cache phase-by-phase/data/raw/b49_sec_cache_2026-11-30_v1

PYTHONPATH=phase-by-phase/src .venv/bin/python -u \
  -m phase_by_phase.all_trials_resources_b49 features \
  --plan phase-by-phase/data/processed/b49_plan_2026-11-30_v3 \
  --sources phase-by-phase/data/processed/b49_sources_full_2026-11-30_v2 \
  --out phase-by-phase/data/processed/b49_resources_full_2026-11-30_v1

PYTHONPATH=phase-by-phase/src .venv/bin/python -u \
  -m phase_by_phase.prior_phase_models_b53 models --scope core_prior \
  --base-data phase-by-phase/data/processed/b48_data_full_2026-11-30_v3 \
  --prior-data phase-by-phase/data/processed/b52_data_full_2026-11-30_v1 \
  --baseline-models phase-by-phase/data/processed/b48_reference_all_core_models_2026-11-30_v1 \
  --baseline-review phase-by-phase/data/processed/b50_core_replay_2026-11-30_v1/baseline_review_reference_all_v1/baseline_reuse_decision.json \
  --approval phase-by-phase/data/processed/b50_core_b52_review_2026-11-30_v1/b53_reference_all_core_prior_prefit_decision.json \
  --outcome reference --cohort all \
  --out phase-by-phase/data/processed/b53_reference_all_core_prior_models_2026-11-30_v1
```

Outputs are write-once; copying a command against an existing destination
correctly refuses to overwrite it. These commands show reproducibility, not
an instruction to bypass the supervisor/gates or refit accepted runs.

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
  repair passed the actual pilot and exhaustive full-data source replay.
- An author-alias approval-gate defect was rejected, repaired and independently
  retested before real B53 fits. A passing generic test suite did not override
  the specific rejected gate.
- Transient local usage RPC failures interrupted otherwise valid work. A
  reviewed bounded live retry repairs only those transport failures; it does
  not reuse stale quota, bypass source access restrictions or refit completed
  model cells. Persistent monitor failure still stops the affected task.

Each has exact evidence and a bounded repair history in the ledger. Source
correctness, executable real-data checks and predictive performance are three
different achievements; none substitutes for the others.

See the [prospective task ledger](../harness/TASK_LEDGER.md),
[current verified state](../harness/CURRENT_STATE.md) and
[execution rules](../harness/EXECUTION_RULES.md).

Underlying registry records: ClinicalTrials.gov. Historical versions:
Anamnesis Data, CC BY-NC 4.0; retain the dataset attribution and full citation
in the [parent project README](../README.md).

## Final leakage-prevention checklist

These are implemented and tested controls, not a guarantee of zero leakage:

1. **Freeze the question:** completion, unknown-as-zero and three-year
   documentation are separate targets; do not relabel them as efficacy.
2. **Freeze the checkpoint:** target design comes from its first public
   version, not today's revised record. First public is not necessarily
   before enrollment or the sponsor's internal decision.
3. **Join the correct version:** trial/version/child keys must agree;
   one-to-one model joins reject duplicate, missing or mismatched keys.
4. **Keep the target's future out:** own later status, results, actual
   enrollment and stopping reason supply no predictor values.
5. **Date earlier evidence:** earlier-trial public versions must strictly
   precede the target checkpoint; exclude self-links and do not carry forward
   results deleted from a newer selected whole record.
6. **Respect treatment attribution:** controls and ambiguous combination
   attribution remain excluded/unknown, with original arms/denominators kept.
7. **Date sponsor history:** only already-public prior outcomes contribute;
   no future full-dataset success-rate prior or target outcome is inserted.
8. **Date labels at each training cutoff:** eventual outcomes cannot become
   known training answers before their public availability. Handle reopened,
   contradictory and imprecisely dated status records explicitly.
9. **Require horizon maturity:** three-year labels need their full calendar
   observation window; unresolved lifetime outcomes are not confirmed failure.
   The separately requested unknown-zero sensitivity explicitly marks its
   assumed negatives and reports poor calibration.
10. **Validate forward in time:** rolling2016–19 trials are predicted from
    earlier eligible training data, not a random mix of past/future trials.
11. **Date finances:** eligible filings precede checkpoints; period end may
    not be after filing. Fiscal-year names alone do not establish availability.
12. **Separate institution policies:** apply annual release cutoffs, keep
    NIH/NSF units distinct and avoid parent/child double-counting. Original
    annual publication vintage is not verified for every value.
13. **Use an explicit predictor allowlist:** identifiers, raw sponsor/drug
    names, audit metadata and unprocessed/free-text result reports are not
    silently passed into estimators. NLP was not added in this sweep.
14. **Fit preprocessing on training only:** medians, missing indicators,
    scaling and category vocabularies are independently checked against the
    saved training rows, never learned from validation rows.
15. **Compare identical outcomes and rows:** feature ladders use the same
    validation keys/labels/years; accepted baseline probabilities are reused,
    not opportunistically refitted or compared on favorable subsets.
16. **Freeze settings and preserve failures:** source/input/model hashes and
    RF/HGB settings stay fixed; recovery reuses complete fits without tuning
    after an unfavorable score or erasing failed attempts.
17. **Seal the final holdout:** 2024+ final outcomes remain unavailable to
    development; these are adaptive development comparisons, not final-test
    evidence or multiplicity-adjusted discoveries.
18. **Independently reproduce outputs:** authenticate artifacts, reload saved
    models, reproduce probabilities and recompute metrics before acceptance;
    passing unit tests alone is insufficient.

**Remaining risks, not solved by these checks:** contemporary company matches
can encode future identity/survival, probable institution affiliations can be
wrong, revised annual tables can contain later corrections, and candidate
drug-name links need not identify the same ingredient/indication. Missing
results are selective. Sponsors/drugs may recur across chronological folds,
so this is not unseen-entity generalization. High AUC does not remove these
limitations; original-vintage/identity-strict and unseen-entity validation
would be separately declared sensitivity work, not an excuse to tune the
sealed holdout. No claim of perfect leakage prevention is made.
