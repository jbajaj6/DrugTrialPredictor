# B45 independent data and prefit evaluation

## Current checkpoint: PASS_REAL_DATA_CHECKS for priority P1→P3 fitted outputs

The final v3 data, repaired model-code/test versions and explicit independent
prefit decision below supersede the initial model-gate failure. This approves
fixed, bounded execution. The priority P1→P3 numerical outputs now pass the
independent postfit replay recorded below. Remaining five cells are not yet
numerically accepted.
The initial failure/repair1 record remains preserved below.

Reviewer `resource_models_b43` did not author B45. Scope is the six conditional
completion cells recorded prospectively in the ledger, not registration,
efficacy, target redefinition, resource ablations or the sealed holdout. No
B45 source/model/test implementation or scientific acceptance criterion was
edited by this reviewer, and no model was fitted.

Initial data-only focused command from the repository root:

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider phase-by-phase/tests/test_cross_phase_completion_b45.py
```

Exit0: **13 passed in 1.74 seconds**. The subsequent model-stage test/code
review is recorded separately below; the data-stage pass does not authorize
new real fits.

## Source and actual-data replay

Read B33/B15 label implementation, B38 features, B26 name policy, B12/B11
provenance and the raw source inventory. The accepted B15 rule is first later
nonobsolete terminal version, public-date/version order; stopped is zero,
COMPLETED is one only with ACTUAL completion date conservatively after its
checkpoint and not after publication (month start/end guards). B33 removes
labels only once a reversal is strictly before the relevant cutoff. All these
semantics were independently reconstructed; later successful labels were not
selected to replace an invalid or unknown first terminal event.

Read-only provenance preparation exited0, authenticating the original B33
sources plus B12/B11 and old B26 inputs before metadata projection. B12 alone
contains 8,095 / 10,532 / 5,527 additional first-public Phase1/2/3 DRUG metadata
rows dated2020–23; the pre2020 graph cannot be assumed complete for later
targets. These metadata are for candidate target selection, not future design
predictors or verified program identity.

The [independent audit script](../data/processed/b45_independent_data_review_2026-11-30_v1/audit.py)
does not import B45 or call its pair/label/fold functions. It authenticates all
used source bytes and output bytes before reading row values; reconstructs the
target-scoped strictly pre2024 raw status projection; reconstructs name links
from exact first-version B11/B12 rows; computes first terminal labels and
reversals independently in pandas; reconstructs earliest later targets and
all tied support paths; uses an independent BFS rather than the builder's
union-find; then recomputes all fold purges, labels, normalized weights and
support gates. It issues no HTTP, paid request, model fit or 2024+ status
projection.

Initial reviewer-script execution exited1 only because Parquet DATE fields
were Python dates while DuckDB returned timestamps. The reviewer normalized
copies to nanosecond datetime values; no product/source/criteria changed and
this is **not** a B45 repair. Corrected v1 command:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -u phase-by-phase/data/processed/b45_independent_data_review_2026-11-30_v1/audit.py
```

Exit0 in **24.609975 seconds**; [v1 evidence](../data/processed/b45_independent_data_review_2026-11-30_v1/evidence_b45_data_full_2026-11-30_v1.json).
It verifies 20 input hashes and158 output hashes; 68,623 inherited pure-phase
indices with14,373 no-arm rows;179,234 name/trial rows;70,813 target NCTs;
1,091,542 exact target-scoped pre2024 status versions;139,007 pair rows;
37,138 deduplicated support paths; and2,830 target reversals. All new diagonal
labels/dates/reversals match the original B38/B15 values on all68,623 indices.
All first-later dates, date ties, unknown placeholders, component IDs and48
fold/mode definitions reproduce. No-later/no-name cases remain unknown, never
negative. The 2016 P1→P3 component sensitivity has92 known training indices,
below the100 gate, and must not fit. The full-v2 replay follows below.

## Initial model-code prefit FAIL and authorized repair1/3

The model-stage version with code SHA
`3b956496e22f54c61788ee68c02eb7c31a228934000169bb907a044692f5ff70`
required PASS_REAL_DATA_CHECKS, allow_model_fits=true and exact data/code/test
hashes, but did **not** require a named independent evaluator or reject
builder/self approval. This was a prefit acceptance-provenance defect, not a
label/cohort failure or poor score. Its focused estimator tests checked
unfitted configuration only, leaving the new weighted actual fit path untested.

The coordinator authorized **B45 targeted repair1/3** before any real fit:
require explicit independence and named nonbuilder/nonself reviewer provenance,
retain all exact hash bindings, and execute actual weighted fixed RF1000/HGB200
synthetic pipeline fits including missing/numeric/Boolean/unseen-category
handling. No scientific label, cohort, purge, weight, model setting or support
criterion may change. Frozen datasets and prior artifacts remain intact.

Real modeling remains blocked until the final data artifact, repaired code,
tests and independent decision are reviewed and hash bound. The reviewer-only
date conversion above does not consume the production repair budget; this
prefit failure and repair1 history must not be erased by renaming the run.

## Final-data v2 replay before the gate repair

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -u phase-by-phase/data/processed/b45_independent_data_review_2026-11-30_v1/audit.py phase-by-phase/data/processed/b45_data_full_2026-11-30_v2 547411d7f26dae8cc551ee56a43f53ad05423be8a29f937ed1f05da3e8bc0099
```

Exit0 in **24.208659 seconds**; [v2 evidence](../data/processed/b45_independent_data_review_2026-11-30_v1/evidence_b45_data_full_2026-11-30_v2.json).
All20 source and158 output hashes pass; all original-source, pair, label,
reversal, diagonal, graph-component and48-fold assertions pass as above.
This binds actual data manifest
`547411d7f26dae8cc551ee56a43f53ad05423be8a29f937ed1f05da3e8bc0099`
and its frozen data-code SHA
`3b956496e22f54c61788ee68c02eb7c31a228934000169bb907a044692f5ff70`.
The model-stage configuration tests also exited0: **18 passed in2.60 seconds**,
but do not supersede the documented independent-approval provenance failure.

The per-fold data retain unknown validation cases while purging training
against every validation index/target/name. Known ties normalize to total
weight1 per index, unknown rows receive model weight0, and distinct-index
support counts do not inflate with target ties. The primary P1→P3 known
training indices395/525/677/785 and validation302/272/190/160 reproduce; the
component2016 cell remains below threshold and explicitly not estimable.
These are feasibility counts, not successful forecasts or a model gate.

## Repair1 and final independent prefit PASS

Reviewed the completed repair1 diff: explicit literal independence and named
reviewer provenance are now mandatory; builder/self/coordinator/root/module
author aliases (including canonical builder paths) are rejected; exact data,
module and test hash bindings remain mandatory. No pair, label, weight,
feature, purge, threshold or estimator setting changed. The added actual
weighted RF1000/HGB200 synthetic tests exercise all-missing nullable numeric,
nullable Boolean, missing categorical and validation-only category inputs;
they check finite probabilities, the actual 1,000 fitted trees/200 iterations,
fixed parameters and train-only category discovery.

Final independent focused command above: **exit0, 36 passed in2.70 seconds**.
These authorized synthetic tests are not real-data B45 fits. The first launch
of the final-check batch did not run because automatic permission approval
review timed out. Its permitted single retry succeeded; that environment
timeout is neither a product failure nor a reason to weaken acceptance.

Final full-v3 audit command:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -u phase-by-phase/data/processed/b45_independent_data_review_2026-11-30_v1/audit.py phase-by-phase/data/processed/b45_data_full_2026-11-30_v3 fddb60c44ef1ee3bf28150d5ffef39b6c0d1551555cf980c0f36849faa8f96a8
```

Exit0 in **16.623620 seconds**. [Final v3 evidence](../data/processed/b45_independent_data_review_2026-11-30_v1/evidence_b45_data_full_2026-11-30_v3.json)
reproduces every source/status/name/pair/label/reversal/component/fold assertion
previously described, with20 input and158 output hashes. All v1/v2 evidence
and data artifacts remain preserved. A pandas warning about future None/NaN
equality is a reviewer representation warning, not a changed unknown-label
policy or mismatched value.

The [independent prefit decision](../data/processed/b45_independent_approval_2026-11-30_v1/decision.json)
allows fixed RF/HGB execution for all six cells, P1→P3 first, with the stated
resource guards and only supported fold/mode combinations. The2016 P1→P3
component fold must skip both estimators:92 training indices do not meet100.
No parameter/cohort selection follows the first P1→P3 scores. The decision is
named and bound to the exact following versions:

| Binding | SHA256 |
| --- | --- |
| Final full-v3 data manifest | `fddb60c44ef1ee3bf28150d5ffef39b6c0d1551555cf980c0f36849faa8f96a8` |
| Final data/model module | `b15fdf50c71cbaa97fbe055fad6ea13ebb3cb34be1f6084f11940185c9ac29d2` |
| Final focused tests | `10a1089c58faf11aae077279154a313ee0a6e792a67d205c1c0a0a5c3fc2c9a3` |
| Independent audit script | `2d0f328feebeab6a7fa547e7f72bd29b8e2cb59a0ff66506255f43eade685e29` |
| Final actual audit evidence | `01ec54339ab8cc7400a0dc333477745c4df2dfe805d48a6510e17b7b43eeb497` |

Model-code inspection confirms that only index DESIGN+SPONSOR enters its
closed predictor allowlist; sample weights reach each estimator; training-only
B33 preprocessing and fixed settings are hash checked; predicted partitions
use the frozen purged keys; the run freezes sources/data/code/tests/approval,
weights, folds and settings before fitting; workers are cancellable with live
quota/runtime/disk guards; and uncertainty resamples full transitive groups.
Unknowns remain in data funnels but never become negative training labels.

This remains a **conditional recorded-name-linked completion** experiment,
not a validated population probability of reaching/completing a later clinical
phase. It uses first-public registry checkpoints rather than independently
verified biological phase starts. Original-source archival limitations and
unverified identity remain. The per-index training loss and metrics are
normalized for known ties; preprocessing is fitted only on known training-pair
features, never validation or target features. Fixed component sensitivities
with missing folds must report their actual fold years/denominators.

No real B45 fit, network request, paid call, source/model implementation edit
or final-holdout projection was performed by this reviewer. Actual fitted
models, probabilities, metrics and grouped uncertainty require subsequent
independent numerical evaluation; this prefit pass is not that result verdict.

## Priority P1→P3 independent postfit PASS

Read-only supervisor query:

```sh
sqlite3 -readonly phase-by-phase/data/processed/b45_supervisor_2026-11-30_v1/state.sqlite 'SELECT id,task_id,number,strategy,status,exit_code,output_path,failure FROM attempts;'
```

Exit0: attempt1 / `B45_P1P3_COMPLETION_MODELS`, strategy
`frozen_independently_approved_v3_priority_p1p3`, status
`awaiting_evaluation`, exit_code0. The immutable actual log records14 fits
and86.572644292 seconds. Execution success alone was not treated as model
acceptance.

The [independent postfit checker](../data/processed/b45_independent_postfit_review_2026-11-30_v1/audit.py)
does not import B45 or call the builder's metric, uncertainty or preprocessing
fit helpers. It reauthenticates final code/tests/approval/data, all158 data
outputs and all145 model-run output hashes before inference. It compares
every saved training/validation key, label, weight and feature value with the
approved purged fold joined to the original index features, and confirms
known-target weights sum to1 for every index. It checks the closed feature
allowlist, fixed fitted1000-tree RF and200-iteration HGB settings and class
order. Independently calculated training medians, missingness indicators,
numeric scaling means/variances and categorical sets match fitted preprocessors;
no validation-derived preprocessing is present.

Actual serialized-model inference is limited to two threads and matches all
saved probability arrays and keyed predictions to absolute tolerance1e-12.
The checker independently recalculates every fold/aggregate weighted AUC, AP,
Brier and log loss, including all count fields. A separate numeric group-code
implementation resamples whole transitive name/NCT components200 times,
including cross-year instances together, reproducing every interval and
valid-draw count to1e-12. It does not refit a classifier or access holdout rows.

Exact final command from repository root:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 VECLIB_MAXIMUM_THREADS=2 .venv/bin/python -u phase-by-phase/data/processed/b45_independent_postfit_review_2026-11-30_v1/audit.py phase-by-phase/data/processed/b45_p1p3_models_2026-11-30_v1
```

**Exit0 in9.624151834 seconds: PASS_REAL_DATA_CHECKS**,14 fitted models,
3,216 saved prediction rows across models/modes, four aggregate rows and
all14 fold reports reproduced. The single unsupported fold report remains
explicit:2016 P1→P3 component mode has92 known training indices and neither
estimator was fitted. Primary aggregates cover2016–19; component aggregates
cover2017–19 only. They are not equal-denominator performance comparisons.

| Mode / model | Known index count | Pair count | Components | Weighted AUC | 200-cluster percentile interval | Weighted AP |
| --- | ---: | ---: | ---: | ---: | --- | ---: |
| Primary RF | 924 | 963 | 59 | 0.577301 | [0.335922, 0.604485] | 0.830978 |
| Primary HGB | 924 | 963 | 59 | 0.531197 | [0.225902, 0.542162] | 0.809086 |
| Component RF | 622 | 645 | 45 | 0.543957 | [0.527864, 0.796423] | 0.795027 |
| Component HGB | 622 | 645 | 45 | 0.537729 | [0.378938, 0.843487] | 0.791495 |

These are development-adaptive, selected known-outcome registry-linked
completion forecasts, not the unconditional chance of Phase1 reaching or
successfully completing Phase3. The924 indices are not924 independent drugs:
there are59 transitive groups, sometimes very large, and uncertainty is broad.
Recorded-name candidate links are not verified clinical program identities.
High AP also reflects a completion-majority cohort, not strong discrimination.
No efficacy, prospective-validation or resource-effect inference follows.

| Immutable binding | SHA256 |
| --- | --- |
| P1→P3 model manifest | `e2757fdbefe3099e22c8dee3fed19b741b0ce75b43a28bb6c4972ca95e613c1c` |
| Prefit freeze | `d0f70a72574ddd2a6dbdb79a3763e41e2302c281f4257bb890344dc2315d7e05` |
| Actual execution log | `d1f016442c1d1fbe2525ef4ecf5fa38d3261697a3d8a8f20734b8b82fac84fc5` |
| Independent postfit checker | `82917581c3fbe411cf984f2d4d97dd0ac104b2598c71e3c9dcce06739dcd372a` |
| [Independent actual numerical evidence](../data/processed/b45_independent_postfit_review_2026-11-30_v1/evidence_b45_p1p3_models_2026-11-30_v1.json) | `2963cb522e39e0d4609c9802b2f03ba127f4dc9ac3a7f004886e54075dbb4f90` |

Two earlier checker-only assertions exited1: its expected RF settings omitted
the already-frozen explicit `class_weight=None`, then its category comparison
converted native Parquet object `None` to the NaN imputation marker. Read-only
inspection confirmed pinned B33 correctly retains `None` as a categorical
level. The reviewer corrected only those representations; no product code,
data, criteria or repair budget changed. A sandboxed Git-status diagnostic
failed128 because the sandbox blocks the system Git configuration; a sandboxed
Perl-backed checksum diagnostic failed134 before reading files. Python SHA256
verification then exited0. Neither diagnostic is a scientific/model defect.

The remaining five cells were subsequently launched unchanged by the
coordinator under the same prospective approval. Their numerical review is
pending successful completion; these P1→P3 scores do not select or tune them.
