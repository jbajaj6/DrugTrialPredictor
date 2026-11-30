# B38 broad completion and dated finance — execution handoff

> **Coordinator continuation after the builder checkpoint:** the frozen 2016
> pilot was subsequently executed directly in the coordinator's permitted
> environment, with all internal live quota/cancellation/reserve guards still
> enabled. It exited0, seven cells/67.291seconds, at
> `data/processed/b38_pilot_2016_2026-11-27_v2`, manifest SHA
> `84c33a1f21a238bc29e245cd8000f3c797226c8aa9067886c0346dd0bf82dead`.
> Code remained `e7e848cf1e3804700b7782786a9123dda496b65aa50461021b1da097d222658e`.
> Its twelve successful live readings each reported82% used; no gate was
> disabled or stale reading substituted. Independent real-pilot review is
> pending before the full run. The historical builder-stage blocker below
> describes the nested sandbox only, not the subsequently completed pilot.

Status: **real feature build complete; experiment BLOCKED before first model**.
This builder does not accept its own work. Independent auditor/evaluator
artifacts are linked below. B35 remains blocked and unchanged. The actual fixed
2016 pilot returned exit 1 at the required live quota preflight. No B38 fitted
cell, prediction, AUC, AP, Brier, calibration estimate, or paired interval exists.
The four-year experiment was not run because the pilot did not pass its gate.
This is an infrastructure blocker, not evidence that the model works or fails.

The authoritative prospective criteria remain the untouched
[B38 frozen ledger](TASK_LEDGER.md#b38-independent-broad-cohort-completion--financial-ablation-2026-11-27).
This handoff serves as the bounded execution log; coordinator ledger/state,
previous modules, source files, and accepted results were not edited.

## Implemented scope

New implementation: [broad_completion_finance_b38.py](../src/phase_by_phase/broad_completion_finance_b38.py).
Focused fixtures: [test_broad_completion_finance_b38.py](../tests/test_broad_completion_finance_b38.py).
The B38 module uses accepted B33 helpers for hashing, bounded DuckDB, strict
sponsor as-of attachment, label availability/folds, fixed estimators, metrics,
calibration and paired bootstrap. It authenticates B33 before data reads and
never invokes history construction or B33 stage verification for B38 features.
Its own manifests identify B38 and inherit all original input pins. B36's
selected wide/long facts are authenticated and reconciled, not reselected.
There is no B35 import, source rebuild, download, paid API, text fitting,
significance projection, results-child read, or 2024+ outcome access.

The completed feature build retains **all 112,938** B15 development targets,
including **22,923 no-arm** rows. Completion/design columns are an explicit
projection; exact B12 NCT/version/public-date identities anchor history.
Accepted cumulative history is attached strictly before each first-public
checkpoint. The accepted events prove history starts no earlier than its own
first-public checkpoint, excluding the target's own subsequent status history.
All 68,623 previously accepted pure-phase sponsor features agree exactly.
Sponsor normalization remains Python `strip().casefold()`; five broad rows
would differ under a SQL `lower()` shortcut.

| Support category | Targets |
| --- | ---: |
| PHASE1 | 19,343 |
| PHASE2 | 29,704 |
| PHASE3 | 19,576 |
| MIXED_OTHER | 39,911 |
| MISSING_PHASE | 4,404 |

Original historical `phase_membership` remains the design feature. The explicit
missing/support grouping does not invent a phase. There are 10,479 targets with
no observable sponsor history, and zero missing sponsor identities in these
actual inputs. Synthetic tests preserve the distinction between unknown
sponsor information and known zero prior history.

Finance mapping covers 4,127 targets across four direct-name issuer candidates.
Observed concept counts: cash 2,636; assets 2,636; liabilities 1,085; annual R&D
1,047; annual operating cash flow 2,462; annual revenues 1,483; annual contract
revenue 84. Mapping and seven observed-fact flags are distinct from values.
Signed log1p preserves negative amounts; cash/assets and annual R&D/assets
require observed numerators and positive assets. Missing values/ratios stay
null in the artifact. Issuer IDs, names, detailed state strings and outcome
variables are outside the model allowlists. This is consolidated issuer finance,
not a trial's budget or runway.

## Frozen fitting/evaluation route, not yet executed successfully

Fixed rolling years 2016–2019 use the B33 strict Jan 1 training-label/reversal
availability rule, with validation labels/reversals before 2024. There is no
train/validation NCT overlap, whole-cohort preprocessing or per-phase refit.
Support gates are 100 train, 50 validation and 10 in each class. Every supported
year has seven planned cells: prevalence, phase-category rate, RF1000 design+
sponsor, and four HGB200 groups: design; +sponsor; +finance coverage; +finance
values. Estimators retain seed42, unweighted training, RF leaf5/two jobs and HGB
lr.05/leaves15/leaf20/L2=1/no early stopping. Imputation, scaling and encoding
fit inside each training cell only.

Before any fit, B38 freezes code/input/feature/settings/split identity, saves
all candidate train/validation keys and labels, then saves exact fitted-training
keys. Completed cells are checksummed, contain serialized estimators and
per-NCT predictions, and can be reused only against the same code, feature
manifest and exact keys/labels. Partial directories without completed cell
manifests are not reusable cells. The parent supervises a separate fit process,
checks quota at entry/exit and at most 30-second intervals, and terminates the
worker on unavailable quota or the 3,600-second stage cap. At <=10% remaining,
fixed real fits pause conservatively; a 7% reserve plus margins also applies.
DuckDB is bounded to 2 GiB/two threads/zero spill; numerical libraries and model
threads are two. This is not an OS-wide RAM limit.

Planned reporting includes completion/stopping AUC/AP, Brier/logloss, calibration,
coverage, same-prediction phase/year/no-arm/sponsor/finance/issuer subgroups and
200-draw sponsor-cluster pointwise paired intervals. Finance-value improvement
is measured against coverage-only. Issuer subgroups get actual class support
and point estimates only; no four-cluster confidence inference is implemented.
Broad-trained design+sponsor RF/HGB predictions must exactly match accepted B33
pure-validation NCT/label sets before comparing on those same 12,326 trials.
The accepted model manifest, its prediction file and freeze are authenticated.
A broad full-population AUC cannot be compared directly with a pure-phase AUC.
These are adaptive development estimates, not new-drug generalization, verified
clinical progression, efficacy, or an untouched final test.

## Actual execution log and repairs

All commands run from `phase-by-phase/`, using the existing `../.venv/bin/python`.
Python/module commands set `PYTHONDONTWRITEBYTECODE=1`; module/test commands set
`PYTHONPATH=src`. No command repaired, skipped, or moved B35 tests.

1. Initial required-file inspection: exit 0 after an initial inventory command
   exit 2 for absent `.agents/.codex` search directories. Two exploratory shell
   glob searches returned exit 1 because guessed supervisor/glob paths did not
   exist; corrected searches located `harness/supervisor.py`. No product files
   changed during these discovery failures.
2. Initial sanctioned `supervisor.read_weekly_usage()` probe: exit 1,
   `GateError: App Server rate-limit response timed out`. A diagnostic app-server
   subprocess returned child exit 1, stderr `Error: Operation not permitted
   (os error 1)` and empty stdout. Auditor tried three installed CLI alternatives
   with the same sanctioned reader; all failed. No reliable live reading was
   obtained. No account secrets were printed or copied.
3. Initial focused command, exit 0: **23 passed / 5.62 sec**:
   `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_broad_completion_finance_b38.py`.
4. **Repair 1/3**, independent evaluator finding before any real model:
   the initial in-process monitor recorded quota failure but could not stop an
   active fit; time limit was checked only between cells. Replaced fitting with
   a cancellable subprocess, enforced the stage deadline during fitting, added
   conservative <=10% pause, and strengthened resume to compare exact validation
   keys as well as labels. Added synthetic cancellation/deadline tests.
   Focused rerun exit 0: **25 passed / 6.37 sec**; log
   `data/processed/b38_checks_2026-11-27_v1/focused_repair1.log`.
   No scientific criterion changed; two B38 repair rounds remain. B35 uses zero
   further repairs. Auditor-only casefold-query and JSON-key serialization
   mistakes are preserved in its directory, with corrected probes; they are
   not implementation/scientific repairs.
5. Actual full feature build, exit 0, **3.8355 sec inside module**:
   `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -u -m phase_by_phase.broad_completion_finance_b38 features --out data/processed/b38_features_2026-11-27_v1`.
   Log: `data/processed/b38_checks_2026-11-27_v1/features.log`.
   Arrow emitted sandbox CPU-cache `sysctlbyname` warnings; build completed.
6. Actual fixed 2016 pilot command, **exit 1 / 3.6231 sec wall**, UTC
   2026-11-27 16:56:43.296166 through 16:56:46.919222:
   `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -u -m phase_by_phase.broad_completion_finance_b38 models --features data/processed/b38_features_2026-11-27_v1 --out data/processed/b38_pilot_2016_2026-11-27_v1 --years 2016`.
   Exact command/timestamps/exit: `data/processed/b38_checks_2026-11-27_v1/pilot.json`;
   traceback: `pilot.log` beside it. Failure is the same quota gate, before
   creating any cell. Freeze, candidate train/validation keys and coverage were
   saved; no model manifest/predictions/score was generated. Do not interpret
   `coverage.estimable=true` as a model pass; it describes label support only.
7. Independent focused final command exit 0: **25 passed / 5.49 sec pytest,
   6.4770 sec wall**. Independent full-suite exit 1: **753 passed, two known B35
   failures**, 74.29 sec pytest /75.4300 sec wall. Independent harness exit 0,
   **PASS**, .0410 sec wall; `git diff --check` exit 0. Logs and command metadata:
   `data/processed/b38_eval_2026-11-27_v1/`. Full-suite exact failures:
   - `tests/test_completion_operations_b35.py::test_checkpoint_strata_are_audit_only_and_month_aware`
   - `tests/test_completion_operations_b35.py::test_all_missing_metadata_and_text_retains_unknowns`
   Both are the existing `UnboundLocalError` for local `upper` at
   `src/phase_by_phase/completion_operations_b35.py:167`. B35 is unchanged and
   the project remains globally red. Full captured logs preserve tracebacks,
   adapter deprecations and pytest cache write warnings. A final full-suite
   rerun after repair1, with `-p no:cacheprovider`, also exited 1: **755 passed,
   the same two B35 failures**, five adapter warnings, 70.52 sec pytest /
   71.8012 sec wall. It includes all 25 final B38 tests; exact code/test hashes
   are in `full_suite_final.json`, with traceback in `full_suite_final.log`.
8. Independent real-output checker exit 0 / 2.2615 sec: all 112,938 inherited
   keys/labels/design rows and 68,623 accepted sponsor rows agree, finance
   transformations/ratios and pilot keys agree, and zero pilot models or
   predictions exist. The evaluator's initial checker exited 1 on comparing
   a preserved pandas index with a Parquet-reset index; its corrected checker
   resets indices and passes without any product change. Both scripts/logs
   remain in `b38_eval_2026-11-27_v1`.
9. Independent synthetic worker smoke test exit 0: a real HGB subprocess fit
   used only 80 artificial training/four artificial validation rows. It verified
   the success path and simulated 80%-used allowance, 90%-used conservative
   block and unavailable-usage block. This synthetic-only process test is not
   a real-data pilot pass or quota reading. Artifact:
   `b38_eval_2026-11-27_v1/synthetic_worker_check.json`.

## Real-data support and examples

The independent auditor reconstructed all four split supports without fitting:

| Year | Train labeled | Validation labeled | Validation unknown | Pure validation | Mapped labeled validation |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2016 | 32,041 | 5,588 | 3,043 | 3,401 | 169 |
| 2017 | 36,971 | 5,410 | 3,244 | 3,310 | 145 |
| 2018 | 42,972 | 4,885 | 4,029 | 2,930 | 139 |
| 2019 | 48,795 | 4,245 | 4,696 | 2,685 | 163 |

All-year labeled validation totals 20,128 (15,749 completed; 4,379 stopped),
with 15,012 remaining unknown. Mapped labeled validation has only 616 trials
(515 completed; 101 stopped) across four firms. This support audit is not a
model result, and missing labels are not stopping events.

Concrete preserved examples, with no prediction claim:

- `NCT00116077`, first public 2005-06-27, has missing phase and zero arm rows.
  It remains in B38 with `MISSING_PHASE`; sponsor history is last public
  2005-06-24 (225 registered, 72 completed, one stopped). Finance is unmapped
  and amounts remain null.
- `NCT00003552`, first public 2007-03-05, retains historical
  `PHASE1|PHASE2` and zero arms. Support group is `MIXED_OTHER`, not an exclusion.
- `NCT00956956`, Pfizer, first public 2009-08-11, has selected cash
  USD2,244,000,000, period end 2009-06-28, filed 2009-08-06, accession
  `0001157523-09-005774` (10-Q). Assets are USD139,339,000,000;
  cash/assets is .0161046082. Availability precedes prediction. These are issuer
  statements, not trial funding.
- `NCT00115765`, Amgen, first public 2005-06-27, is mapped but has
  `no_known_eligible_fact` for cash; raw cash, transformed cash and cash/assets
  remain null and its observed-cash flag is zero.

Expanded examples: `data/processed/b38_checks_2026-11-27_v1/examples.json`.

## Evidence and hashes

Code SHA-256:
`e7e848cf1e3804700b7782786a9123dda496b65aa50461021b1da097d222658e`.
Focused-test SHA-256:
`c8609bd1e1cf7c87ae20759898288c3b64fcaf351fe8dcdb2b2fce73b7806f60`.

| Artifact | SHA-256 |
| --- | --- |
| B38 feature manifest | `25e35d6e20420350867ecb70b670e04b0326e1f46db9f86da9503e381a6fafad` |
| B38 feature rows | `bca8ba106722b7560a0bd63bb77ece57c0a432879cbda0daba61ce22ca04f86c` |
| B38 input keys | `c2eb0ce41be6bfa36c5d4e69c1726a90948f30dcfad995600d569c465e63b851` |
| Blocked pilot freeze | `1ebae8e2357d6516fbcff709c786a93159ec4a310047a9e11c59529de14767ca` |
| Pilot candidate train keys | `2d84a71209a23d15472fedda0ee5bd6e83bd1ffc06c0c04993999af888adbef8` |
| Pilot candidate validation keys | `54ef174ebfd262178aa83dd235aacabbad071c465acba35303c329d565c67a74` |
| Independent input audit | `e18921366546272948d2e9ec6725820d35c8362cc4de4890ae4b9bf937f802b4` |
| Independent four-fold support | `067053cbdd7360ee7b3b0d44377653068b208ca420a0f5cd8e2b7a694a639b8e` |

The complete inherited source/code/child and independent PASS hashes are in
`b38_features_2026-11-27_v1/authenticated_inputs.json` and its manifest.
This includes the original B15/B12/inventory and all nine core pins, all five
B33 feature children (including events/cumulative), the accepted B33 model
manifest/predictions/freeze, B36 module/manifest/wide/long/report, and both
independent PASS documents. Full values, rather than abbreviated hashes, are
retained in those machine-readable files.

Independent source audit: `data/processed/b38_audit_2026-11-27_v1/audit.json`
and `support.json`; scripts `audit_v2.py` and `support_v2.py`, both exit 0.
Independent evaluation: `data/processed/b38_eval_2026-11-27_v1/evidence.json`,
SHA-256 `f9622cb84de4a098e13fc6a148cde77edc5a77e60f1efbfb9ca728651f3bb3ab`.
The independent final verdict is **BLOCKED/PARTIAL**: PASS_SYNTHETIC engineering
and PASS_REAL_DATA_CHECKS for features/lineage, with **no real model acceptance**.
The evaluator reviewed this handoff before this verdict citation was appended.
No supervisor acceptance was submitted.

## Remaining route and limitations

Restore a reliable sanctioned live quota reader in an environment with the
necessary permission; the gate must not be disabled or replaced by a stale
reading. Then retry **2016 only** into a fresh ignored directory, preserving the
blocked v1. Review pilot predictions/models/checks independently before scaling
all four years. The existing feature cache is reusable only while the exact
code and all pins authenticate. Example retry command, not yet executed:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -u \
  -m phase_by_phase.broad_completion_finance_b38 models \
  --features data/processed/b38_features_2026-11-27_v1 \
  --out data/processed/b38_pilot_2016_2026-11-27_v2 --years 2016
```

After an independently passing pilot, full-run command, **not yet executed**:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -u \
  -m phase_by_phase.broad_completion_finance_b38 models \
  --features data/processed/b38_features_2026-11-27_v1 \
  --out data/processed/b38_full_2026-11-27_v1 --years 2016,2017,2018,2019 \
  --reuse data/processed/b38_pilot_2016_2026-11-27_v2
```

No finance-value gain, calibrated improvement, 0.80 result, or matched B33 score
comparison can be reported before those runs exist. Feature tests and source
audits are insufficient to accept a model. Sponsor-name linkage is not verified
corporate/clinical identity; histories can be truncated, labels incomplete and
follow-up era-dependent. The four issuer candidates are neither a parent
crosswalk nor representative public/private finance. Development outcomes were
already exposed in earlier experiments. The final holdout remains sealed and
additional expenditure is $0.
