# B35A operations and historical text staging

**Current builder status: BLOCKED — shared B35A/B35B repair budget exhausted
(3/3). No acceptable v2 model result or scientific readiness is claimed.**

V1 was rejected by the independent source auditor for own-target endpoint-state
predictors. The coordinator authorized repair2; its focused tests found an
all-null metadata dtype defect. Repair3 normalized nullable strings, but its
reporting-strata function shadows the helper `upper` with a local date-bound
variable. This raises `UnboundLocalError: cannot access local variable 'upper'
where it is not associated with a value` at
`src/phase_by_phase/completion_operations_b35.py:167`. No fourth repair was
attempted. The source is left reviewable in its failed state; do not run it as
a scientifically accepted pipeline.

Repair3 focused: **28 passed, two failed**, exit1. Failing tests:
`test_checkpoint_strata_are_audit_only_and_month_aware` and
`test_all_missing_metadata_and_text_retains_unknowns`. Endpoint ACTUAL-past,
ACTUAL-future, missing/unrecognized-type masking counterfactuals pass, but the
complete stage does not pass. Full suite: **730 passed, two failed**, exit1
(the same two failures; five existing adapter warnings). Harness **PASS**, exit0.
No v2 real feature stage, pilot or full model was
launched. No v1 updated model or feature cache was reused as v2. All historical
v1 metrics below are rejected evidence, retained only for traceability.

Read-only preservation check exit0: independent B33 verdict and exact supplied
manifest/rows/module pins authenticated, all original nine raw-core parts and
inherited source pins authenticated, every v1 feature/pilot/full content hash
still matches its original manifest. Prior raw metadata/text staging remains
preserved; it is not a repaired operations model. No network, new inference
spend, holdout or significance access occurred. Additional spend **$0**.
Coordinator ledger/state/README, B33 and other builders were not edited.

The coordinator must receive this blocker and reconcile the shared repair
budget before any further repair or fitting. Independent scientific readiness
has **not been issued**. Broad completion support and historical text coverage
were established in the preserved source audit (68,623 rows; 12,326 eligible
validation labels; title/summary100%, criteria68,622/68,623), but corrected
operations timing and paired model comparisons remain unmet. V1 comparisons
cannot support a text-readiness approval. First-public dates are not uniformly
at launch; exact source lineage cannot rule out all own interim/outcome prose.
No efficacy, identity, progression or memory readiness is claimed. B35B remains
gated pending a permissible corrected route and independent evaluation.

Current execution records and preserved failure stacks:
`data/processed/b35_execution_2026-11-27_v2/` (fresh ignored directory).
Current module SHA256:
`4ea961c3ecdcbe9580d5687e4c80a1cf1cd98a4b7675d093c26d8ddd3e37b1a6`.
Focused tests SHA256:
`933f7624ff2e3c8ec73ecb4cc94d50ecee90c336de3d4f2ee33b2a8ad426bd04`.
`preserved_inputs.json` is a builder blocker record, not evaluator readiness.

## Preserved rejected v1 execution evidence

Everything through the original final-verification section below describes
v1, before the auditor's rejection. Its earlier remaining-repair statements
are historical; current shared use is3/3. The subsequent repair checkpoints
record the failed v2 route prospectively and preserve both failures.

## Frozen execution route

Read AGENTS, structured-trials skill, execution/recovery/current state, B35
ledger, B35 builder prompt and independent B33 acceptance before any rows.
B33 independent verdict is PASS_REAL_DATA_CHECKS_DEVELOPMENT_ONLY; supplied
manifest/rows/module hashes and all original B33 pins authenticated before
row access. Jai's `../src/dtp/ingest/science.py` batch embedding/PCA code was
inspected read-only; reuse is limited to verified stage caching and train-only
preprocessing. No embeddings, vocabulary, TF-IDF, SVD or PCA are fitted here.

Before B35 scores: pilot fixed to 2016 Phase 3, logisticC1 and HGB200. After
pilot success, all 2016–2019 × Phase 1/2/3/pooled × both models, with identical
rows in baseline and updated cells; reuse verified pilot cells. No parameter
search or score-selected years. Frozen B33 unweighted settings and fold/support
helpers apply. Baseline preprocessing is the unchanged B33 design+sponsor
pipeline; operations append explicit numeric/categorical allowlists. Label and
source dates remain provenance, never model inputs. Sponsor identity is an
unverified first-public string; neither efficacy nor drug identity is claimed.

## Commands and bounded recovery

All commands run from this directory. Per-command argv, environment, UTC start
and end, wall seconds, exit code and full stdout/stderr are preserved in ignored
`data/processed/b35_execution_2026-11-27_v1/`. Pre-implementation pin/schema
probe exited 0 and verified all B33/source pins. Every new stage refuses an
existing output directory; reuse authenticates policy/code/input/content hashes.

Initial focused command:
`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_completion_operations_b35.py`
exited 1: 4 failed/18 passed. Exact shared root error:
`_duckdb.BinderException: Binder Error: GROUP BY term out of range - should be between 1 and 1`.
Preserved in `focused_initial.log` and matching JSON. No real text extraction or
model fit preceded it. **Repair 1/3 (B35A/B35B combined):** replace positional
`GROUP BY 1,2` with `GROUP BY nct_id,nct_version` in header duplicate validation.
No scientific definitions changed; unaffected frozen B33 inputs remain valid.
The new route is rerun focused checks, source staging, pilot checks, full models,
artifact checks and full suite/harness. Two targeted repairs remain.

## Verified source/pilot checkpoint

Focused repair replay: 22 passed/exit0, 3.637151333s wall. Feature staging:
exit0, 9.233256625s wall (7.081273583s in-stage). All 68,623 exact source headers
passed date equality and uniqueness checks before raw text projection. Retained
all 14,373 no-arm rows. All original B33 columns are exactly identical to the
accepted cache after sorting by NCT. Builder source audit reconstructs eight
text examples directly from authenticated raw core and verifies every output
public date, row identity and estimated-only/day-precision duration invariant.

Raw text is `historical_text.parquet` with exact NCT/version/checkpoint and
source-public-date keys plus the three original fields. Raw text is not
concatenated, capped or modified here; later authorized text fitting would apply
the separately frozen field-boundary/capping rule. `historical_metadata.parquet`
contains the remaining exact projection and provenance; `feature_rows.parquet`
contains no raw prose. No sponsor strings or IDs are appended to prose. Title
and summary nonempty 68,623/68,623; eligibility nonempty 68,622/68,623. Missing
criteria remains unknown with an explicit flag. Parsed minimum age unknown
1,738; maximum age unknown 34,494 (including unconstrained/unspecified upper
bounds, not an invented numerical limit). DMC unknown 19,905; healthy-volunteer
status unknown 848. Unknown feature values remain missing in artifacts and are
imputed only within fold training preprocessing.

Most source dates are month-only: start 55,290; completion 43,329; primary
completion 46,320. Calendar-month planned intervals are not exact day intervals.
Days are present only when both dates have DAY precision and the target type is
ESTIMATED. Completion planned months observed 49,086, exact planned days 8,588;
primary-completion planned months 54,429, exact planned days 8,561. One negative
primary-completion planned interval stays unknown with an invalid-interval flag.
Raw date values/precision are preserved for audit. ACTUAL target dates never
produce planned numeric durations.

Fixed 2016 Phase3 pilot: both unweighted model families completed, exit0,
8.762863125s wall (6.117123000s in-stage). 905 unique validation trials, 3,620
prediction rows (two feature sets × two models), four metric rows. Builder
artifact check exited0 in 4.656881750s; all saved AUC/AP/Brier/logloss and ten-bin
calibration records recompute exactly. Saved numeric imputation medians equal
training-only medians; labels/public dates pass frozen chronology. This is
engineering/data evidence, not an independent scientific-readiness verdict.

An optional operating-system RSS probe (`ps -Ao pid,rss,command`) was denied
with `zsh:1: operation not permitted: ps` (combined inspection command exit1).
This is a sandbox inspection limitation, not a model/product failure or a
scientific change. DuckDB is explicitly limited to 2GB, two threads and zero
spill; BLAS/OpenMP and model calls use two threads. No peak-RSS measurement is
inferred from the denied probe. Arrow prints denied CPU-cache `sysctlbyname`
queries on this sandbox; source/model commands nevertheless exit0.

Builder sequencing error preserved: `full_artifact_audit` started while the
full model process was still writing aggregate cluster intervals. It exited1
with `FileNotFoundError: [Errno 2] No such file or directory: 'data/processed/b35_full_models_2026-11-27_v1/manifest.json'`;
full stack/command/times are in the execution log. An immediate `ls` inspection
also exited1 because that manifest was not yet present. No model or source
assertion failed and no code/artifact was changed. Recovery: wait for the full
model process to exit successfully, then rerun the unchanged artifact check.
This is an orchestration correction, not an additional product repair or a
reason to rerun/reselect model cells; B35 targeted repair use remains 1/3.

## Completed matched development models

Full command exited0, wall **103.207145167s**, in-stage **101.062614291s**.
Completed all 32 year/phase/model cells, each with baseline and updated fits
(64 feature/model combinations; pilot's two cells copied only after verified
hash/policy/input checks). Models, per-cell predictions/reports and manifests
are saved. The full run has **98,608 predictions, 12,326 unique validation
trials**, 9,659 completed / 2,667 stopped. Across the 20,420 validation
checkpoints, **8,094 labels stay unknown**. All 16 year/phase support cells pass
the unchanged 100-train/50-validation/10-each-class gates. Validation sets are
identical across feature groups; pooled and phase-specific predictions are
separate model evaluations, not additional independent trials.

The unchanged completed-run artifact audit exited0, 11.290629583s: all feature
and content hashes, inherited B33 column equality, exact raw examples, label
chronology, finite probabilities, all 64 train-only saved imputation medians,
model settings and all 64 metric/calibration records passed. Maximum metric
recomputation error **0**. Accepted B33 model manifest was independently pinned
before reading its prediction artifact; all **49,304 baseline probabilities**
are **bit-identical** to B33, max difference0 (baseline comparison exit0,
2.469088041s). No B33 RF1000 cells were refit.

Aggregated four-year results below use completion AUC and Brier; both model
families' AP for completion/stopping, logloss, calibration bins and every
phase/year score are in `metrics.json`, `aggregate_metrics.json`,
`experiment_table.csv` and `subgroups.json`.

| Phase | Model | n | Baseline AUC | +Operations AUC | Baseline Brier | +Operations Brier |
|---|---|---:|---:|---:|---:|---:|
| 1 | LogisticC1 | 4,536 | .685613 | .719173 | .133991 | .166866 |
| 1 | HGB200 | 4,536 | .703406 | .737585 | .133244 | .136799 |
| 2 | LogisticC1 | 4,855 | .611283 | .617231 | .203408 | .273038 |
| 2 | HGB200 | 4,855 | .614799 | .660147 | .203815 | .232537 |
| 3 | LogisticC1 | 2,935 | .584757 | .653328 | .157831 | .202266 |
| 3 | HGB200 | 2,935 | .606612 | .666862 | .154946 | .165470 |
| Pooled | LogisticC1 | 12,326 | .650690 | .670143 | .165273 | .214851 |
| Pooled | HGB200 | 12,326 | .665308 | .699524 | .165035 | .199206 |

Ranking improved in these aggregate comparisons, while **probability accuracy
worsened for both families and all phases**. Pooled HGB logloss .504553→.593665;
pooled logistic .508003→.963404. Phase2 logistic aggregate logloss2.157440 is
retained as observed, not silently repaired, clipped or selected away. These
unweighted models are not evidence of improved calibration. No AUC0.80 result
or reliable calibrated operational model is claimed; no retuning followed the
scores.

Paired uncertainty is explicitly **operations minus baseline**. For pooled
HGB, pointwise 95% sponsor-cluster percentile interval (seed42, 200 draws):
AUC delta+.034216 [.023659,.044695], Brier delta+.034171
[.028418,.040018], logloss delta+.089113 [.073564,.105638]. Pooled logistic:
AUC delta+.019452 [.006385,.030976], Brier delta+.049578
[.042883,.056740], logloss delta+.455401 [.402544,.516601]. Positive Brier/
logloss deltas mean worse probabilities. `paired_intervals.json` and
`aggregate_paired_intervals.json` retain all metrics/cells and draw counts.
These are development, pointwise, unverified sponsor-name clusters, without
multiplicity adjustment or verified-drug generalization.

## Artifact index and frozen hashes

Fresh ignored outputs (no previous source/report overwritten):

- `data/processed/b35_features_2026-11-27_v1/`: raw historical text, metadata,
  operations/B33 feature rows, complete source headers, exact raw source
  examples, coverage, authenticated inputs and content manifest.
- `data/processed/b35_pilot_models_2026-11-27_v1/`: fixed pilot freeze, both
  model families × baseline/operations saved pipelines, predictions and reports.
- `data/processed/b35_full_models_2026-11-27_v1/`: all requested cells,
  freeze, per-trial predictions, model files, calibration/metrics, paired
  intervals, coverage, subgroups, experiment table, progress and hashes.
- `data/processed/b35_execution_2026-11-27_v1/`: exact execution records,
  unabridged errors and builder-check scripts. `artifact_checks.py` and
  `baseline_checks.py` preserve the corresponding `/private/tmp/` executed
  scripts for later replay; `command_runner.py` records exact subprocess argv.

| Artifact | SHA-256 |
|---|---|
| B35 module | `7fc8014e4d4dd47ac5a5a4c187bae16382765ded9c4cd934e09fa22147788cfa` |
| Focused tests | `93a4abe66fafdd822d2e531e9fc44cf03c2056a5dc278c0fadf6b5a860d5315e` |
| Feature manifest | `40f3349d1e8b889410c47dce0dce3a03414dfbc7fcb918b80facd88334187a76` |
| Feature rows | `3038b76d3c290b6e3aacc05991bcb66c02e7a3864db67ce85735ecc6e78adc60` |
| Raw historical text | `0a876377ce50bbc88597963efefc4045ddd1e8150e1016f0de8eed34422e5aab` |
| Raw historical metadata | `59417066e5d663bee467982cc441abc9b5b2f31ae40e2cce6d100f91fb4f1171` |
| Pilot model manifest | `d261e1fc36100dad3e9cee268d8d0eb7f7f6bc4dd0774ddab92e3deaa9135ec1` |
| Full model manifest | `44e435fad6ff5d66bf883082a210c2f1761e5e57c5cd55273fcc8f581d6d513f` |
| Full freeze | `18c199e176235cc2b56329fe5393cd03ccd2e336ed423a6cd06f2783a16add84` |
| Full validation predictions | `d106b72797fce8a299938bcf6e1573e5217e588c976a1b757766115043347794` |

Each manifest lists all content hashes, including every model/cell. B33 source
pins remain the exact user-supplied manifest/rows/module pins; full inherited
B15/B12/inventory/nine-core-part hashes are in `authenticated_inputs.json`.
Freeze preceded fitting and includes code/source manifest hashes, feature
allowlists, fixed settings and split policy. Fold membership/labels are fully
determined by the pinned feature rows and unchanged `B33.fold_rows`; the
saved predictions preserve every validation identity. Pilot-cell reuse proves
verified caching without refitting or accepting a partial model file.

## Completion-text handoff boundary

**Independent scientific-readiness decision remains pending. No text fitting
is authorized by this builder report, and no true readiness JSON is written.**
Broad completion support is substantial (12,326 eligible validation labels,
all phase/year support gates passed), while 8,094 validation checkpoints remain
unknown and follow-up varies by era. Historical title/summary coverage is100%,
eligibility coverage99.9985%, all on exact dated first-public source keys;
text is separately keyed and source examples reconstruct exactly. Strict fold
chronology and executed paired comparisons support independent consideration
of the predeclared later inexpensive completion-text experiment.

Observed predictive evidence is limited: operations improve aggregate ranking,
yet worsen probability accuracy, and no model reaches0.80. These results are
not strong calibrated-model validation, not a reason to tune on development
outcomes, and not an efficacy/identity/progression/memory readiness result.
Prior B15/B33 exposure makes the comparisons development-adaptive. Natural
names in original prose are retained; no new-drug-disjoint claim is possible.
No network, paid inference, LLM extraction, result-child source, significance
label, or 2024+ final outcome was used. Additional spend is **$0**. The sealed
final holdout remains sealed.

The later independent evaluator should inspect actual source/diffs/artifacts,
recompute timing/labels/metrics and paired intervals, and decide whether JSON
scientific-readiness evidence can be issued **only for this broad completion
text experiment**. B35B still requires its separate existing supervisor text
gate and the frozen train-only TF-IDF/SVD protocol. B35A/B35B targeted repairs
used1/3; two remain. This builder does not edit coordinator ledger/state/README
or approve that gate.

## Final verification and replay commands

Final checks: **22 focused passed**, **724 full-suite passed** (five existing
historical-adapter deprecation warnings), **harness PASS**. All exit0. Full-suite
wall70.487925958s (pytest69.37s); harness wall0.055934250s. Full source/model
artifact audit and accepted-B33 baseline equivalence checks also exit0 as above.
Only the three assigned source/test/handoff files were created outside ignored
B35 outputs; pre-existing worktree modifications are not this builder's edits.
Independent evaluator review and completion-text scientific gate remain the
next steps; no evaluator verdict is fabricated.

All Python commands use `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src`; the command
runner also records two-thread environment settings. Executed stage/check argv
are preserved in the corresponding execution JSON files:

```bash
../.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_completion_operations_b35.py
../.venv/bin/python -u -m phase_by_phase.completion_operations_b35 features --out data/processed/b35_features_2026-11-27_v1
../.venv/bin/python -u -m phase_by_phase.completion_operations_b35 models --features data/processed/b35_features_2026-11-27_v1 --out data/processed/b35_pilot_models_2026-11-27_v1 --pilot
../.venv/bin/python /private/tmp/b35_audit.py data/processed/b35_pilot_models_2026-11-27_v1
../.venv/bin/python -u -m phase_by_phase.completion_operations_b35 models --features data/processed/b35_features_2026-11-27_v1 --out data/processed/b35_full_models_2026-11-27_v1 --reuse data/processed/b35_pilot_models_2026-11-27_v1
../.venv/bin/python /private/tmp/b35_audit.py data/processed/b35_full_models_2026-11-27_v1
../.venv/bin/python /private/tmp/b35_baseline_check.py
../.venv/bin/python -m pytest -q -p no:cacheprovider tests
../.venv/bin/python harness/check.py
```

Stage commands deliberately refuse these now-existing output paths; evaluator
replay must use fresh output names. Read-only builder checks can use the saved
scripts in the execution directory. The pilot-to-full reuse has already been
executed and validated, so no additional full refit is required to establish
this builder's recorded output. No model fit followed the final tests.

## Repair2 prospective execution checkpoint

The independent data audit rejected v1 endpoint-state predictors; see
[B35 data audit](B35_DATA_AUDIT.md) and the coordinator-authorized
[repair2 protocol](TASK_LEDGER.md#b35a-safety-rejection-and-targeted-repair2-2026-11-27).
This is targeted repair **2/3 combined B35A/B35B**, leaving one repair.
Remove endpoint type and estimated-state indicators, and mask all endpoint
precision/interval/flags unless its exact historical type is ESTIMATED.
Retain all rows, raw metadata/text and accepted B33 lineage. No v1 feature or
updated-model cache is reusable as v2. The unchanged fixed pilot and 32-cell
full route will run into fresh `_v2` paths; no parameter/label/cohort change.
V1 development scores were already visible before this recorded repair.

Reporting now separates recorded ACTUAL start/primary milestones before,
after or overlapping first-public checkpoint; month dates are calendar-month
intervals for this audit. These strata remain outside feature rows and fitted
preprocessing. The estimand is first-public registration, not universal
at-launch prediction. Exact historical text provenance does not certify
absence of own interim/outcome narrative; the auditor's 14-summary diagnostic
was limited and found background/hypothetical wording, not established target
results. Text fitting remains independently gated.

V2 exact command, UTC, exit-code, timing and child peak-RSS records are in
`data/processed/b35_execution_2026-11-27_v2/`; v1 logs/errors remain immutable.
Read-only setup search produced zsh glob and missing-guide-path errors; they
changed no input or model and are not product/scientific assertion failures.

Repair2 focused run exited1 (27 passed, two failures) before real staging or
fitting: `AttributeError: Can only use .str accessor with string values!` for
all-null endpoint types inferred by DuckDB as nullable Int32 in synthetic
fixtures. Exact stacks/argv/times are in `focused_repair2.log/.json`.
**Repair3/3:** normalize nullable metadata through pandas StringDtype before
uppercasing, then represent unknown categories as true NaN for preprocessing;
also handle wholly unavailable criteria/sex and audit metadata. This preserves
the frozen null/type mask and adds an all-missing extraction regression.
No scientific definition or source pin changes. **No further targeted repairs
remain across B35A/B35B.** Any unresolved product failure must be handed off as
a blocker rather than assigned a new task name or silently repaired again.

## Final v2 blocked verification record

| Command record | Exit | Wall seconds | Peak child RSS bytes | Outcome |
|---|---:|---:|---:|---|
| focused_repair2 | 1 | 4.386733125 | 281657344 | 27 passed / 2 failed; nullable-string defect |
| focused_repair3 | 1 | 4.201007292 | 263585792 | 28 passed / 2 failed; helper shadowing |
| full_suite_repair3 | 1 | 71.008216000 | 517636096 | 730 passed / same 2 failed |
| harness_repair3 | 0 | 0.056734625 | 18677760 | PASS |
| preserved_inputs | 0 | 3.105286375 | 196624384 | B33 pins and prior content preserved |

RSS is Darwin `getrusage(RUSAGE_CHILDREN).ru_maxrss`, recorded by the command
runner; no new real-data stage or model memory measurement is implied.
All commands use two-thread environment settings. Additional spend is$0.
`execution_manifest.json` hashes current execution files and reports the blocker
without creating a scientific-readiness verdict. Original v1 logs preserve the
SQL error and premature manifest-audit error. No new-source/model artifacts or
metrics are claimed for v2. `git diff --check` exited0. This final blocker report
is the only change after verification; source/tests remain at the hashes above.
