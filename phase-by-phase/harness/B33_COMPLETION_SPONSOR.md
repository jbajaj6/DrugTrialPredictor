# B33 completion with historical sponsor experience

Completed the requested full B33 development run: 80 model cells and 246,520
prediction rows. Pooled forest AUC rose from .6513 to .6655 with sponsor history,
while pooled Brier worsened slightly. Independent acceptance remains pending.

Builder handoff; earlier execution checkpoints below preserve the run history. Scope is the new
standalone B33 module, its focused tests and this handoff. Coordinator ledger,
README/state, accepted code, raw data and old outputs are preserved.

## Frozen implementation choices recorded before B33 scores

Use the exact five B33 pins and all nine core hashes. Project B15 completion
columns only and inherit its recorded-DRUG eligibility and reversal labels.
Restrict first-public targets to 2005–2019 and pure Phase 1/2/3; no complete
arm, alias, drug-identity or linkage gate. The fixed pre-score pilot uses the
first 200 NCTs per phase/checkpoint-year, with 2018 logistic/HGB comparisons;
full evaluation uses all targets and supported 2016–2019 phase and pooled
cells, all five prescribed model/baseline types. These are adaptive development
experiments, with B15 scores previously exposed, never pristine validation or
final-holdout results.

Sponsor identity is Python exact trim/casefold of the B12 first-public name.
History includes all first-public observable interventional trials, including
non-drug trials, whose exact first-public core key exists. Historical sponsor
changes are not read or remapped. Core status is projected only for public dates
before 2020; no results-child table, significance column, completion date,
stopping reason or 2024+ outcome value is requested. Obsolete historical
versions are retained: modern obsolescence cannot erase old public knowledge.
Within a history-NCT/day the highest version determines state; first-public
identity retains the lowest first-day version. Availability is public posting
date, never a retrospectively attached completion date.

Per-NCT registrations and completed/stopped category changes become deltas.
A later reversal subtracts the earlier terminal state starting on its public
date, preserving earlier as-of counts. Sponsor daily sums and cumulative
strict-before as-of joins avoid target×history expansion. Workload is all
registered trials without a currently known COMPLETED/TERMINATED/WITHDRAWN
state, including unknown statuses, not a claim that every such trial is active.
Source event NCT/version/file, first-public identity keys and left-truncation
flags are retained; target rows retain the latest contributing event date/key.
Exact target/identity checkpoint equality, history dates >= history first-public,
and strict-before joining jointly prove self-exclusion. Off-checkpoint targets
fail closed.

Missing sponsor counts/rates remain unknown with an explicit missing indicator.
Known sponsor with no earlier history has zero counts and a declared fixed
Beta(1,1) completed-versus-stopped rate of .5. Left-truncated and unknown-date
history counts are separate; absence of archive history is not absence of
experience. This uses registry sponsor strings, not verified drug clusters or
modern corporate identity.

Train-only median imputation, missing indicators, scaling and categorical
constant-missing/unknown-aware encoding are fitted within each model pipeline.
No class weighting. Logistic C=1/max_iter=1000; forest 1000/min_leaf=5/two jobs;
HGB exactly 200 iterations (early stopping disabled), lr=.05, 15 leaves,
min_leaf=20, l2=1; seed 42. No parameter search. Phase-aware pooled models retain
phase membership. Prevalence and phase-rate probabilities use training labels
only. Paired pointwise 95% intervals use 200 seed-42 first-public sponsor-cluster
bootstrap draws, with missing sponsor NCTs as singleton clusters; no drug-identity
or multiplicity-adjusted inference is claimed. Completion and stopping AUC/AP,
Brier, log loss, ten calibration bins and phase/year/missingness support are saved.

Every stage refuses overwrite; original pins and used core parts are
reauthenticated before row reads, derived caches verify their hashes and code,
and each completed model cell has a durable manifest/model/prediction/report.
The original source/license attribution remains Anamnesis Data and
ClinicalTrials.gov, CC BY-NC 4.0. DuckDB uses <=2GB, two threads and zero permitted
spill; BLAS/OpenMP and estimator threads are capped at two. Paid inference and
network data acquisition are absent.

## Execution checkpoint

- Required contract, skill, recovery/state and frozen B33 section read.
- Source authentication probe: all five pins and nine core parts matched,
  exit 0; only schemas then inspected. Correct B12 path is the `guidefix` path.
- Nested quota probe through `harness.supervisor.read_weekly_usage()` exited 1
  (`App Server rate-limit response timed out`). No model had run. Read-only
  reconciliation verified the enclosing monitored B33 supervisor attempt is
  running, max_seconds=3600, projected_percent=5, started_at=1795795994.5313559.
  Its existing loop polls quota about every 30 seconds and fails closed. This
  builder does not override or rebuild that monitor.
- Initial focused command:
  `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m pytest -q tests/test_completion_sponsor_b33.py > data/processed/b33_checks_2026-11-27_v1/focused_initial.log 2>&1`
  exited 0: 12 passed in 4.44s. Includes strict-before/same-day, reversal,
  self/future, identity casefold, missing sponsor, no-arm retention,
  non-drug-history eligibility, label cutoff/unknown, all three actual fixed
  estimator fits, train-only preprocessing, pairing and authentication/cache
  failures. Pytest's inherited parent cache location was unwritable; subsequent
  checks disable the cache plugin.
- Exploratory shell issues only: nonexistent local `pyproject.toml` made a
  batched read exit 1; `ps` is sandbox-denied (exit 127); no data/artifact change.

No product repair has been needed at this checkpoint. Real-data pilot, full
comparisons and final verification are pending; no acceptance or performance
claim is made here.

## Frozen-code execution checkpoint (2026-11-27)

Before full evaluation, bounded engineering hardening added a production
allowlist/firewall test, authenticated partial-cell resume and cross-year
aggregate metrics. No failed product check or scientific policy change caused
this: targeted repair count remains **0 of 3**. Initial v1 pilot evidence is
preserved; the frozen code was rerun into fresh v2 pilot directories before
full fitting. Frozen code SHA-256:
`4876ef4bde879cbfcb735bf42ff58634990c14925f0526c3cd1f5a0fd21e94ed`.

Frozen focused command (exit 0, 14 passed/3.53s):

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_completion_sponsor_b33.py > data/processed/b33_checks_2026-11-27_v1/focused_frozen.log 2>&1
```

Frozen full-suite command (exit 0, 682 passed/88.00s, five existing adapter
DeprecationWarnings; includes concurrently added unrelated tests):

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m pytest -q -p no:cacheprovider tests > data/processed/b33_checks_2026-11-27_v1/full_frozen.log 2>&1
```

Initial full suite also exited 0 (662 passed/61.97s); the intermediate focused
suite exited 0 (14 passed/3.74s). Harness command exited 0/PASS:
`PYTHONDONTWRITEBYTECODE=1 ../.venv/bin/python harness/check.py > data/processed/b33_checks_2026-11-27_v1/harness_initial.log 2>&1`.

All feature commands use:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -u -m phase_by_phase.completion_sponsor_b33 features --out OUTPUT [--pilot-per-phase-year 200]
```

Executed feature outputs, each exit 0:

| Output under `data/processed/` | Selection | Seconds |
| --- | --- | ---: |
| `b33_pilot_features_2026-11-27_v1` | pilot 200/phase/year, initial code | 5.65 |
| `b33_pilot_features_2026-11-27_v2` | same pilot, frozen code | see manifest |
| `b33_full_features_2026-11-27_v1` | all eligible targets, frozen code | 7.48 |
| `b33_feature_replay_2026-11-27_v1` | fresh full replay | see manifest |

Exact logs are `pilot_features.log`, `pilot_features_frozen.log`,
`full_features.log`, `feature_replay.log` under
`data/processed/b33_checks_2026-11-27_v1/`.

Both pilot model commands exited 0 and used:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -u -m phase_by_phase.completion_sponsor_b33 models --features FEATURE_OUTPUT --out MODEL_OUTPUT --years 2018 --models logistic,hist_gradient_boosting
```

The v1 feature/model suffixes matched, as did v2. Logs are `pilot_models.log`
and `pilot_models_frozen.log`. Frozen v2 fitted eight cells/16 paired
metric records, 2,920 prediction rows in 17.64s. The pre-score pilot choice was
not changed in response to observed performance.

Frozen pilot real checks exited 0 (8.67s), recomputed all 16 metric/calibration
records and the 2018 pooled HGB paired intervals, verified eight saved model
imputers against training-only medians, and independently reconstructed raw
latest statuses for 12 phase/year sponsor examples:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python data/processed/b33_checks_2026-11-27_v1/real_checks.py data/processed/b33_pilot_features_2026-11-27_v2 data/processed/b33_pilot_models_2026-11-27_v2 data/processed/b33_checks_2026-11-27_v1/pilot_real_checks.json > data/processed/b33_checks_2026-11-27_v1/pilot_real_checks.log 2>&1
```

All five full feature content files reproduced byte-for-byte. Timing-bearing
manifests intentionally differ. SHA-256 values:

| Artifact | SHA-256 |
| --- | --- |
| `authenticated_inputs.json` | `1f29c589ca61666f0e735d9902e50c9ba44fc7146a74d75c65185dd0a3669533` |
| `counts.json` | `be389df6a786867dff4cc9a95c4c0eea101e65f651847eb78ae5d1ac04d8d5f5` |
| `events.parquet` | `e86ce81570ecc5b9d473bafafca740b1ed1f19ea39daadc6dd7e280c9bd8d102` |
| `feature_rows.parquet` | `dc89977cb5072459be4315b506b56b57baff2262c344ea0b5d4caa5f34c5d728` |
| `sponsor_cumulative.parquet` | `6dc38a5c56b1ff69253998ff10e9e7fed7f2f3edb402aff76275d78a827e9b81` |

Partial-resume checks: copied only frozen pilot `freeze.json` and completed
`2018_PHASE1_logistic/` into a new ignored
`b33_partial_checkpoint_fixture_2026-11-27_v1/`. The `models` command with
`--features data/processed/b33_pilot_features_2026-11-27_v2 --out data/processed/b33_resume_models_2026-11-27_v1 --years 2018 --phases PHASE1 --models logistic --reuse data/processed/b33_partial_checkpoint_fixture_2026-11-27_v1`
exited 0; its prediction file byte-matched the original
(`fe6fe1f4fe070f0525ac411b7b6abbdd4d0c10d28d1ace26a0bcb8ce883f3901`).
A second resume with `--out data/processed/b33_resume_chain_2026-11-27_v1 --reuse data/processed/b33_resume_models_2026-11-27_v1`
also exited 0. Logs: `resume_models.log`, `resume_chain.log`. Reused cells have
new manifests tied to the new freeze and retain the original manifest hash;
partial files without completed authenticated cell manifests are never reused.

Full feature accounting: 112,938 inherited B15 NCTs; 44,315 mixed/missing phase
excluded explicitly; 68,623 pure-phase targets; 14,373 with no arm rows; 5,872
with no prior observable sponsor history; zero missing-sponsor targets in this
source (the synthetic unknown-sponsor path is tested). Historical population:
256,357 interventional NCTs, 1,999,843 eligible versions, 395,319 category-change
or registration events, 6,130 negative terminal-count/reversal events. Target
archive-left-truncation flags are zero; historical caveats still apply.

The full model run is in progress at this checkpoint. Completion and observed
performance will be recorded below without changing the frozen settings.

### Targeted repair round 1: prediction assertion roundoff

An additional post-freeze test-only sentinel check initially failed:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_completion_sponsor_b33.py > data/processed/b33_checks_2026-11-27_v1/focused_own_outcome_firewall.log 2>&1
```

Exit 1: 1 failed/13 passed, forest-only `assert_array_equal` on two predictions
from the same two-thread forest. Maximum difference was
`1.1102230246251565e-16`, one of five probabilities. The test changes unused
`completion_label` and `overall_status` sentinel fields to check the whitelist.
The appropriate exact assertion is on the transformed feature matrix; threaded
forest probability accumulation can differ by floating-point roundoff.

Prospective local repair: assert transformed matrices exactly identical, then
compare probabilities at absolute tolerance `1e-14`/relative tolerance zero.
This changes only a numeric test assertion, not source authentication, features,
labels, splits, models, support gates or scientific acceptance criteria. Frozen
code and full-run artifacts remain unaffected; the failed log is preserved.
Repair budget: **1 of 3**. Rerun focused/full/harness after this repair.

## Completed full experiment and final builder handoff

**All requested B33 comparisons completed; independent acceptance is pending.**
Frozen code was not changed after full fitting. Full model command exited 0 in
382.61s (feature stage 7.48s), within the enclosing 3600-second supervisor bound:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -u -m phase_by_phase.completion_sponsor_b33 models --features data/processed/b33_full_features_2026-11-27_v1 --out data/processed/b33_full_models_2026-11-27_v1 > data/processed/b33_checks_2026-11-27_v1/full_models.log 2>&1
```

All 16 phase/year cohort cells met the frozen 100/50/10 support gates. All five
model/baseline types and both feature groups produced 80 completed model cells,
160 metric/calibration records, 246,520 prediction rows and 96 saved fitted model
objects. The full model directory is about 805 MiB. Predictions represent 12,326
unique labeled validation NCTs, with 9,659 completed and 2,667 stopped. The
feature contrasts are matched exactly within every model/year/phase cell.

Across the four validation years, 20,420 target NCTs were eligible; 8,094 remain
unknown under the inherited label/reversal policy. No unknown was converted to
stopping. Counts and full phase/year/subgroup support are in `coverage.json`,
`subgroups.json` and `data/processed/b33_checks_2026-11-27_v1/support_table.csv`.
Only 32 labeled validation NCTs have no arm rows: their inclusion is verified,
but subgroup predictive evidence is sparse. Of all 325,733 pre-2020 observable
first-public identities, 256,357 are interventional, 67,197 observational,
1,630 missing study type and 549 expanded access. Historical interventional
identities include 11,018 left-truncated records; none has a missing sponsor
or unknown left-truncation flag in this source. See `historical_coverage.json`.

### Observed development performance

These are combined out-of-time 2016–2019 development predictions. All scores,
per-year counts, completion/stopping AUC/AP, Brier/log loss, ten-bin calibration,
and paired intervals are retained, not just the examples below. Intervals are
pointwise, paired sponsor-cluster bootstrap intervals, not confirmatory or
multiplicity-adjusted evidence. Delta is sponsor minus design.

| Phase | Model | Labeled NCTs | Design AUC | +Sponsor AUC | AUC delta [95% interval] | Design Brier | +Sponsor Brier |
| --- | --- | ---: | ---: | ---: | --- | ---: | ---: |
| PHASE1 | logistic | 4,536 | 0.68548 | 0.68561 | +0.00013 [-0.01234, +0.01003] | 0.13290 | 0.13399 |
| PHASE2 | logistic | 4,855 | 0.60697 | 0.61128 | +0.00431 [-0.00673, +0.01773] | 0.19728 | 0.20341 |
| PHASE3 | logistic | 2,935 | 0.55829 | 0.58476 | +0.02647 [+0.00500, +0.04606] | 0.15796 | 0.15783 |
| POOLED | logistic | 12,326 | 0.64326 | 0.65069 | +0.00743 [-0.00016, +0.01535] | 0.16360 | 0.16527 |
| PHASE1 | random_forest | 4,536 | 0.68669 | 0.69290 | +0.00621 [-0.00560, +0.01747] | 0.13190 | 0.13184 |
| PHASE2 | random_forest | 4,855 | 0.60419 | 0.61535 | +0.01116 [-0.00293, +0.02455] | 0.19847 | 0.20125 |
| PHASE3 | random_forest | 2,935 | 0.56201 | 0.61031 | +0.04830 [+0.01487, +0.07766] | 0.15728 | 0.15507 |
| POOLED | random_forest | 12,326 | 0.65133 | 0.66550 | +0.01417 [+0.00603, +0.02370] | 0.16371 | 0.16413 |
| PHASE1 | hist_gradient_boosting | 4,536 | 0.69433 | 0.70341 | +0.00907 [-0.00301, +0.02222] | 0.13251 | 0.13324 |
| PHASE2 | hist_gradient_boosting | 4,855 | 0.59594 | 0.61480 | +0.01886 [+0.00476, +0.03395] | 0.20130 | 0.20381 |
| PHASE3 | hist_gradient_boosting | 2,935 | 0.56249 | 0.60661 | +0.04413 [+0.01812, +0.07276] | 0.15893 | 0.15495 |
| POOLED | hist_gradient_boosting | 12,326 | 0.65335 | 0.66531 | +0.01196 [+0.00385, +0.01983] | 0.16347 | 0.16503 |

The pooled phase-rate baseline has aggregate AUC .56495/Brier .16746;
the pooled prevalence baseline has AUC .47689/Brier .16964. Each fold's constant
prevalence baseline has AUC .5; concatenating different fold-specific rates can
produce an aggregate AUC different from .5. Sponsor features improve pooled
ranking for the fixed forest/HGB, while pooled Brier worsens for all three
learned models. Phase 3 has the clearest ranking gains and improved Brier for
forest/HGB. This does not establish uniformly better probabilities. No model
reached .80; the highest individual fold AUC is .75393. Previously exposed B15
and pilot results, adaptive development, incomplete labels, observable registry
history and unverified sponsor strings limit generalization. This is trial
registry completion/stopping, not efficacy, approval or verified drug progression.
The final holdout remains sealed.

### Real checks, replay and repaired verification

Full real check command exited 0:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python data/processed/b33_checks_2026-11-27_v1/real_checks.py data/processed/b33_full_features_2026-11-27_v1 data/processed/b33_full_models_2026-11-27_v1 data/processed/b33_checks_2026-11-27_v1/full_real_checks.json > data/processed/b33_checks_2026-11-27_v1/full_real_checks.log 2>&1
```

It authenticated all original pins and all 346 model content hashes; recomputed
all 160 metric/calibration records from saved per-NCT predictions; verified
matched NCTs/labels against the exact folds; independently rebuilt latest
strict-before raw statuses for 12 phase/year sponsor examples; checked 12 saved
2018 model imputers against training-only medians and RF1000/HGB200 settings;
and exactly replayed the 2018 pooled HGB paired intervals. Runtime is recorded
in `full_real_checks.json`. Example: at NCT02644525's 2016-01-01 checkpoint,
first-public NIAID history contains 1,487 registered, 1,136 known completed,
133 stopped and 218 ongoing/not-known-terminal trials, matching a direct raw
latest-version reconstruction. All contributing public dates precede the target.

A fresh actual HGB200 fit also exited 0 and byte-reproduced both-feature-set
predictions for 2018 Phase 3:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -u -m phase_by_phase.completion_sponsor_b33 models --features data/processed/b33_full_features_2026-11-27_v1 --out data/processed/b33_hgb_fit_replay_2026-11-27_v1 --years 2018 --phases PHASE3 --models hist_gradient_boosting > data/processed/b33_checks_2026-11-27_v1/hgb_fit_replay.log 2>&1
```

Prediction SHA-256: `4977c0f47f6b039b7da771170cd8d617f0c107562756626a00cc7322647a86f8`.
Forest prediction summation with two jobs can differ at machine precision, as
the preserved round-1 test failure documents; no byte-deterministic forest
refit claim is made.

A separate metadata equality probe verifies that all 28 inherited B15 design
fields and exact first-public keys equal the pinned B12 design on all 68,623
targets. The initial exploratory assertion exited 1 because B12 DATE is a
Python `datetime.date` while DuckDB B15 uses timestamp[us]; displayed calendar
values were equal. This was a probe representation issue, not a data/code
failure or a second product repair. Normalizing only the calendar representation
and rerunning exited 0:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python data/processed/b33_checks_2026-11-27_v1/design_equivalence_check.py > data/processed/b33_checks_2026-11-27_v1/design_equivalence.log 2>&1
```

The B15 projection contains first-public design plus completion fields only;
no significance field is projected. B12 supplies authenticated first-public
sponsor identity/design lineage, including exact design-value equality.

After targeted repair 1, final focused/full/harness commands all exited 0:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_completion_sponsor_b33.py > data/processed/b33_checks_2026-11-27_v1/focused_repair1.log 2>&1
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m pytest -q -p no:cacheprovider tests > data/processed/b33_checks_2026-11-27_v1/full_repair1.log 2>&1
PYTHONDONTWRITEBYTECODE=1 ../.venv/bin/python harness/check.py > data/processed/b33_checks_2026-11-27_v1/harness_repair1.log 2>&1
```

Results: **14 focused tests passed/4.68s; 699 full tests passed/90.93s; harness
PASS**. Full-suite count includes new concurrent unrelated tests; it does not
attribute those files to this builder. The five adapter DeprecationWarnings
and sandbox CPU `sysctlbyname` warnings did not fail checks. The own-outcome
sentinel check now proves exact transformed-feature equality and probability
equality within 1e-14. Repair budget used: **1 of 3**, test assertion only.
No unresolved product failure or scientific protocol deviation is asserted.

### Artifact index and hashes

- Feature stage: `data/processed/b33_full_features_2026-11-27_v1/` contains
  `feature_rows.parquet`, `events.parquet`, `sponsor_cumulative.parquet`, counts,
  authentication evidence and its manifest.
- Model stage: `data/processed/b33_full_models_2026-11-27_v1/` contains
  `freeze.json`, per-cell models/predictions/reports/manifests,
  `validation_predictions.parquet`, `experiment_table.csv`, `metrics.json`,
  `paired_intervals.json`, `coverage.json`, `subgroups.json`,
  `aggregate_metrics.json`, `aggregate_paired_intervals.json`, timings and hashes.
- Checks/commands/logs: `data/processed/b33_checks_2026-11-27_v1/`, with the
  executed read-only check scripts, source examples, support and aggregate
  summary CSVs and preserved failure logs. The complete original shell/tool
  trace, including exploratory heredocs, is in the enclosing supervisor's
  `data/processed/b33_supervisor_2026-11-27_v1/attempt-1.jsonl`.

| Artifact | SHA-256 |
| --- | --- |
| Full feature manifest | `d904fe7a2388b47e91eaf78e760a3ec98723fee6f1dfd054e787f2a39f130dd4` |
| Full model manifest | `d187100c14530d0c0135aa223ccf4f0d12d170853ef22d648bd64e8b88c42624` |
| Full predictions | `398dcc35f8153fd5a8ecb4d61f7c263523ce2f6fa4005501aebda7efe703fd64` |
| Experiment table | `7297164adabc112f31bf4d7f4927104d944c4bea338332fbace8bac8d36ec165` |
| Full metrics/calibration | `33d972c4f564397c7f9e30268102feaafd1078351181f8e18d07f03bd33e4a37` |
| Full paired intervals | `980b461bc0eb0bd2f813644b79615ef3f1ff5c8e5e7274cd8606920eb2662f43` |
| Full real checks | `70856cdad3c41d06777e320d1e33b3123ff8b3c0090443153162332e7c9fb182` |
| B33 source | `4876ef4bde879cbfcb735bf42ff58634990c14925f0526c3cd1f5a0fd21e94ed` |
| Focused tests after repair 1 | `a17a855c81a535f72b1803c27db874ff7ded6e5a0b1d3ce33d66c44655bd044a` |

Final scope is only the assigned B33 source, focused tests and this handoff,
plus fresh ignored B33 outputs. Coordinator ledger/README/state, other builders'
files, accepted pipeline code, raw snapshots and old outputs were not edited.
No paid services or API reasoning inference were used; additional expenditure
is $0. Engineering checks, real-data evidence and model performance are reported
separately; only the independent evaluator can decide acceptance.
