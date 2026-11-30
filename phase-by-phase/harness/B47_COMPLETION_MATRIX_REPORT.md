# B47: six completion scores, read-only presentation

## Scope and interpretation

The coordinator's [B47 protocol](TASK_LEDGER.md) authorizes a new standalone
scientific HTML/JSON/PNG report, not training, source changes or a new endpoint.
[The renderer](../src/phase_by_phase/completion_matrix_report_b47.py) displays
the two completed B45 runs only after independent numerical acceptance.
It never imports B45 training functions, deserializes a model, predicts, joins
raw sources, projects outcomes or accesses the final holdout.

The complete visualize skill was read. Its standalone scientific-figure
boundary applies: a normal matplotlib export and native static report are used,
not an inline widget or interactive application. The report has no external
resources or script dependency. Existing B42/B44/report outputs are untouched.

The main figure has two upper-triangle matrices: fixed RF1000 and HGB200. Both
use the same 0–1 ROC-AUC color scale and directly labeled scores; lower cells
are **not asked**, not zero. ROC-AUC is ranking, not accuracy. Rows are index
first-public phase checkpoints, not independently verified biological starts.
Columns are own-NCT completion or first-later candidate-linked completion.

Primary four-year results and transitive-component sensitivity have separate
tables. Every aggregate includes exact fold years, validation indices, pairs,
components, stopped pairs, Brier and saved grouped uncertainty. Separate yearly
tables add known training support, stopped-class support and unknown-only
validation coverage. Full precision is retained in JSON; display rounding is
not a change to the underlying scores.

Phase1→3 component sensitivity excludes unsupported2016: only92known training
indices, below100. Neither estimator is fitted for that fold. Its2017–19 pool
is explicitly **not a matched comparison** with the primary2016–19 pool.
Intervals are the saved pointwise200-draw transitive name/NCT bootstrap, not
independent pairs or multiplicity-adjusted confidence claims.

Off-diagonal estimates are conditional on a future observed candidate-linked
trial with a known completion outcome, not population advancement probability.
Exact recorded names do not establish molecule/regimen/indication/program
identity. Unknown, ongoing, unreported, reversed and no-later cases are not
failures. Development-adaptive exposure, first-public checkpoint limitations,
index DESIGN+SPONSOR-only features and no final-holdout access are visible.

## Authentication and fail-closed behavior

The renderer checks all three final root manifests exist **before projecting
any score**. It then authenticates the fixed approved full-v3 data manifest,
the known priority manifest, the independently supplied remaining manifest
hash, and both independently supplied postfit evidence hashes. Caller-supplied
remaining/evidence pins must come from the coordinator's accepted immutable
checkpoint, not an unfinished run.

Every declared data/model output is streaming-hashed, including serialized
models without loading them. Root freezes and per-cell manifests must bind
the approved exact code/test/data/output hashes, features, fixed settings,
years and modes. Independent evidence must be named/nonbuilder, PASS_REAL_DATA_CHECKS,
train-only preprocessing checked, zero reviewer fits and zero holdout reads.
Exact per-fold/aggregate metrics and grouped intervals are compared against
independent replay with absolute tolerance1e-12. All48frozen support definitions,
94supported estimator/fold outputs,24aggregates and the single mandatory
unsupported fold must be present. RF/HGB denominators must match within each
task/mode. Missing/incomplete/tampered artifacts, wrong lineage, invalid scores,
duplicates, unsupported-fold promotion and mismatched denominators fail closed.

Only the fresh `visualizations/phase-completion-matrix-2026-11-30-v1` stem is
intended for actual delivery. Existing HTML/JSON/PNG output blocks overwrite.
The JSON binds report-code/input/output hashes; PNG/HTML are linked locally.

## Executed synthetic checks

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python \
  -m pytest phase-by-phase/tests/test_completion_matrix_report_b47.py -q
```

Initial attempt: exit1,17passed/1failed in19.84s. The failing test tried to
extend the already-four-year primary row instead of the deliberately
three-year component row, so it did not mutate the intended condition.
The test fixture was corrected; no scientific or product acceptance rule
changed. Corrected execution: **exit0,18passed in19.29s**.

The tests create two entirely synthetic completed roots/evidence and render
a real PNG/HTML/JSON export. They exercise full six-cell coverage, mandatory
skip semantics, no unfinished-score reads, all relevant output tampering,
independent provenance, replay disagreement, invalid counts/metrics, duplicate
rows, caveats, full-precision JSON, output hashes and no-overwrite behavior.
The synthetic PNG was visually inspected: two0–1panels/direct values/notasked
lower triangle/clear axis and estimator labels. This is not actual-data
acceptance or a substitute for independent page/figure inspection.

At this checkpoint the priority P1→3 postfit evidence is accepted:
`b45_independent_postfit_review_2026-11-30_v1/evidence_b45_p1p3_models_2026-11-30_v1.json`,
SHA`2963cb522e39e0d4609c9802b2f03ba127f4dc9ac3a7f004886e54075dbb4f90`.
Remaining-cell output is still running and has **not been opened for scores
or rendered**. Actual rendering waits for exit0 plus independent numerical
acceptance of that completed run. Main/independent evaluator owns final
actual page/figure acceptance. No B47 targeted product repairs used.
