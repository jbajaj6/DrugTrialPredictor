# B53: independently gated prior-evidence models and resource baseline storage

## Scope and unchanged science

The new [runner](../src/phase_by_phase/prior_phase_models_b53.py) and
[tests](../tests/test_prior_phase_models_b53.py) implement the optional model
stage of the prospective [B52 extension](TASK_LEDGER.md), without editing B48
or B52. They inherit B52's repair budget (shared repair2/3 now used), not a fresh source
budget. No old stopped phase experiment, raw download, NLP/embedding,
efficacy grader, source repair or Git push is invoked here.

B48 is imported read-only with exact code SHA
`eecb31cbb562af7079e60b305019220fb605416a8da068cd801c67a6ef4b3ab9`
and test SHA
`01044b766b0594d8eb32a6b903489bf229de481c582a5f94e2765683d6e6b09a`.
All three estimators, preprocessing, label/cohort helpers and metrics are
reused directly. Fixed logisticC1/maxiter1000/seed42; RF1000/minleaf5/sqrt/
seed42/jobs2; HGB200/lr.05/leaves15/minleaf20/L2=1/noearlystop/seed42.
There is no model/feature tuning or target selection from scores.

Each command fixes one outcome, all/pure123 cohort and scope, with full rolling
2016–19 or a separately approved2016pilot. The112938cleaned keys are retained;
pure123 selects68623 exactly as B48, before known-label selection on both
partitions. Unknown prior evidence never excludes a target. B48's100training/
50validation/10eachclass support rule remains unchanged and unsupported folds
are explicit skips, not relaxed thresholds.

| Explicit scope | New fitted groups | Full-run maximum |
| --- | --- | ---: |
| `core_prior` | `design+sponsor+prior` | 12 fits |
| `resource_prior` | `design+sponsor+exact_probable+prior` | 12 fits |
| `resource_baseline` | Existing `design+sponsor+exact` and `design+sponsor+exact_probable` | 24 fits |

Prior scopes **never refit baseline groups**. They authenticate and reuse
completed saved baseline predictions, not baseline model pickles. The separate
resource-baseline scope prospectively implements the same two fixed existing
B48 resource specifications with efficient new-file storage; it does not add
prior features or refit old core groups. It requires independently approved
B49 resources but no B52 source data, so source dependencies remain separate.

## Source and baseline gates

Prior scopes require a completed full B52 artifact with112938target keys,
current independently approved B52 code/test/policy hashes, exact numeric
feature allowlist and identical frozen B48 base-data manifest. Every B52
output hash is authenticated. Only KEYS and declared numeric `b52_*` features
are read into the model join; text, names, selected-version/arm/target audit
metadata and own outcomes cannot become predictors. All missing values stay
missing through the exact-key one-to-one join and train-only preprocessing.
B52 source/label/identity/coverage limitations remain unchanged.

Baseline reuse requires a completed B48 model artifact, or a completed B53
resource-baseline artifact after independent numerical acceptance. The runner
authenticates **every baseline output hash**, root manifest/freeze, runner/
test/settings/source-data binding, original independent feature/cohort gate,
selected groups, expected completed fit count and cell-model/prediction/
manifest presence. It verifies each eligible train/validation key table against
current frozen folds. For each model/year, predictions must have identical
KEYS, label/assumption/study-type/phase/cutoff metadata and finite probabilities.
Missing, partial, duplicate, changed-label, wrong-outcome/cohort/year/group or
tampered artifacts fail closed. No unfinished scores may be read or promoted.

Required independent numerical baseline review (not a generic data pass):

```json
{
  "task": "BASELINE_NUMERICAL_REVIEW",
  "decision": "PASS_NUMERICAL_REPLAY",
  "independent": true,
  "evaluator": "NAMED_NON_AUTHOR_REVIEWER",
  "allow_baseline_reuse": true,
  "baseline_manifest_sha256": "EXACT_COMPLETED_BASELINE_MANIFEST_SHA",
  "baseline_data_manifest_sha256": "EXACT_B48_DATA_MANIFEST_SHA",
  "baseline_runner_code_sha256": "EXACT_BASELINE_RUNNER_SHA",
  "baseline_test_code_sha256": "EXACT_BASELINE_TEST_SHA",
  "outcome": "reference",
  "cohort": "all",
  "years": [2016, 2017, 2018, 2019],
  "approved_feature_groups": ["design", "design+sponsor"],
  "evidence_sha256": "EXACT_64_HEX_NUMERICAL_EVIDENCE_SHA"
}
```

For resource-baseline reuse, group/runner/test fields name the accepted B53
resource baseline, not B48's code. Review metadata is part of the new prefit
approval binding. Core/resource baseline model serialization is never loaded
for pairing; the existing B48 `__main__.canonical_features` pickle portability
caveat therefore does not require an alias or refit in this comparison.

Named independent B53 prefit schema:

```json
{
  "task": "B53_PREFIT",
  "decision": "PASS_REAL_DATA_CHECKS",
  "independent": true,
  "evaluator": "NAMED_NON_AUTHOR_EVALUATOR",
  "allow_model_fits": true,
  "model_code_sha256": "EXACT_B53_CODE_SHA",
  "test_code_sha256": "EXACT_B53_TEST_SHA",
  "base_code_sha256": "EXACT_FROZEN_B48_CODE_SHA",
  "base_test_sha256": "EXACT_FROZEN_B48_TEST_SHA",
  "base_data_manifest_sha256": "EXACT_B48_DATA_MANIFEST_SHA",
  "prior_data_manifest_sha256": "EXACT_B52_DATA_MANIFEST_SHA",
  "prior_code_sha256": "EXACT_APPROVED_B52_CODE_SHA",
  "prior_test_sha256": "EXACT_APPROVED_B52_TEST_SHA",
  "baseline_manifest_sha256": "EXACT_COMPLETED_BASELINE_MANIFEST_SHA",
  "baseline_review_sha256": "EXACT_NUMERICAL_REVIEW_SHA",
  "approved_outcomes": ["reference", "unknown_zero", "three_year"],
  "approved_cohorts": ["all", "pure123"],
  "approved_years": [2016, 2017, 2018, 2019],
  "approved_scopes": ["core_prior"],
  "approved_models": ["logistic", "random_forest", "hist_gradient_boosting"],
  "approved_feature_groups": ["design+sponsor+prior"],
  "prior_feature_allowlist": ["EXACT_ORDERED_B52_NUMERIC_ALLOWLIST"]
}
```

The placeholder allowlist must be replaced with the **entire exact ordered
B52 list**, not this example string. Resource scopes additionally bind
`resource_manifest_sha256`, current `resource_code_sha256` and
`resource_test_sha256`; B48's original numeric namespace, missingness, key/hash,
retrospective identity and institutional-vintage policy guards apply unchanged.
For `resource_baseline`, use a separate decision approving that scope and its
two exact feature groups, `prior_feature_allowlist: []`, and omit prior-data/
baseline-comparison fields; passing prior/baseline paths to that mode is rejected.
Builder/self/coordinator/module-author names, false or integer independence/
fit flags, missing/duplicate/unapproved scopes and mismatched hashes are rejected.

## Freeze, portability, storage and resource limits

Before the first fit, the runner freezes all cell feature/key files and hashes,
ordered feature columns, cohort/count/key hashes, fold support funnels and
eligible key hashes, fixed settings, source/output inventories, approval and
baseline review bindings. Workers receive the exact freeze digest and verify
cell containment, current source/test/policy, model/group, every input hash,
cohort membership, fold keys and feature/label row alignment. They recheck the
independent gate and approval hash before fitting.

Workers call the imported `phase_by_phase.all_trials_b48.make_model`, whose
normalizer references the stable imported `canonical_features`, not a B53
`__main__` function. NEW B53 models use joblib compression `('xz',3)`, preserving
all1000RF trees and identical predictions; old B48 model files are untouched.
The format is explicitly frozen in policy/manifest. The tests compare xz3 and
uncompressed predictions bit-for-bit, then load/predict in a fresh Python
process without an alias.

Fits are sequential/cancellable/two-thread, with a3600second total run cap.
The imported live quota guard enforces7%reserve/conservative90%used pause and
8GiBfree disk before preparation/each fit and every30seconds during a running
worker. Guard failure terminates only the active child; partial outputs remain
preserved and no automatic deletion or quota bypass exists. Storage pressure
can still stop a run; compression is not permission to relax the disk floor.

## Metrics and honest comparison

Prior predictions contain saved baseline probabilities joined by exact KEYS.
Reports include B48's ROC-AUC/APbothclasses, Brier/logloss/calibration,
sponsor-cluster uncertainty and honest outcome labels, plus paired200draw
sponsor-cluster new-minus-baseline intervals. Lower Brier/logloss is better;
positive ranking differences are descriptive, not multiplicity-adjusted tests.
No baseline effect is inferred by comparing different validation populations.

Saved-prediction diagnostics cover the common pure123 validation population,
P2, P3, P2/P3 union and has/no eligible prior-candidate evidence, with exact key
hashes and both sets of metrics on the same rows. They are diagnostics, not
posthoc fit/cohort selectors. Base year/phase/study-type/interventional-only/
confirmed-subset diagnostics remain. Candidate association and absence of
observed evidence are not verified drug identities or biological outcomes.
No final holdout, efficacy score or success grade is introduced.

## Tests and coordinator commands

From workspace root:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python \
  -m pytest phase-by-phase/tests/test_prior_phase_models_b53.py -q
```

Executed checks before the final writer fixtures:24passed11.18s; extended
three-scope/gate/cancellation/reuse version27passed13.37s. One intervening
attempt stalled on host import I/O, was terminated143, then the unchanged
retry passed. No criterion was relaxed. Initial frozen-source rerun: exit0,
**29passed in15.27s**, including complete synthetic preparation/dispatch/report/
hash-manifest writers for core-prior and both resource-baseline groups. Those
writer tests mock workers (zero fits) and assert full112938key retention,
missing-prior retention, exact new-group counts, freeze-before-worker, all
output hashes and no baseline refit. All actual estimator fits in these tests use synthetic
missing/nullable Boolean/unseen-category fixtures, never real cohort rows.

Commands below are **not executed** and require exact independent approvals.
Replace capitalized dependencies with completed approved directories/decisions.

```sh
# Core prior extension,2016pilot; omit --pilot-year for all4frozen years.
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -u \
  -m phase_by_phase.prior_phase_models_b53 models --scope core_prior \
  --base-data phase-by-phase/data/processed/b48_data_full_2026-11-30_v3 \
  --prior-data APPROVED_FULL_B52_DATA --baseline-models APPROVED_B48_MODELS \
  --baseline-review APPROVED_BASELINE_NUMERICAL_REVIEW_JSON \
  --approval APPROVED_B53_PREFIT_JSON --outcome reference --cohort all --pilot-year \
  --out phase-by-phase/data/processed/b53_reference_all_core_prior_pilot_2026-11-30_v1

# Same two existing resource groups, no prior data;2016pilot or full4years.
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -u \
  -m phase_by_phase.prior_phase_models_b53 models --scope resource_baseline \
  --base-data phase-by-phase/data/processed/b48_data_full_2026-11-30_v3 \
  --resources APPROVED_B49_RESOURCES --approval APPROVED_B53_RESOURCE_PREFIT_JSON \
  --outcome reference --cohort all --pilot-year \
  --out phase-by-phase/data/processed/b53_reference_all_resource_baseline_pilot_2026-11-30_v1
```

`resource_prior` uses the first command's prior/baseline/review arguments,
`--resources APPROVED_B49_RESOURCES` and its separate approval, with a completed
numerically accepted resource baseline. Repeat separately for all/pure123 and
the three frozen outcomes, using fresh scope/cohort/outcome-specific outputs;
no selection by highest AUC. The full final model artifact exists only after
every supported cell completes and output inventories are written. Partial
directories are never accepted performance. No real-data fit was run by this
builder and no self-approval or new model score is claimed.

## Shared extension repair2/3: independent-author alias gate

Independent review of the initial29-test version found a real gate defect:
known authors written as `prior_phase_models_b53.py`, filesystem paths or
dotted modules (and the B52 source filename) were accepted as independent
evaluators. The actual approval-gate probe exited1, despite the focused suite
passing. Its immutable FAIL evidence SHA is
`78ce80487df099278fe50dd2782621c0ed9d2afb53f8c26d75663a2d1dc9caa7`.
No real B53 fit, network request or source approval occurred. That failure
is preserved, not retroactively replaced by the earlier synthetic pass.

The coordinator authorized a B53-only bounded repair: normalize the final
filesystem-name component, Python extension and dotted module/symbol
components before applying the existing known-author exclusions. Windows and
POSIX paths, case variants and qualified module forms cannot turn the B52/B53
authors into independent reviewers. The shared `named_independent` helper
protects both prefit approval and baseline numerical reuse. Named non-author
reviewers, including `/root/resource_models_b43`, remain eligible; no parent
directory is mistaken for the reviewer's identity. B48/B52 and every source/
feature/label/cohort/model/timing criterion are unchanged.

Executed the focused command above after this repair: exit0,
**41passed in13.85s**. Twelve author filename/path/module variants are exercised
end-to-end at baseline reuse and within the actual prefit gate; positive
non-author identities also pass. All existing fixed-estimator missing/unseen,
xz3/fresh-process portability, exact binding, cancellation and complete
synthetic writer tests reran. **Shared extension repair budget:2/3 used**.
Independent evaluator review of these exact new hashes is still required
before real B53 execution; no builder self-approval or fit is granted.
