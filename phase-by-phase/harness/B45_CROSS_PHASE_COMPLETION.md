# B45: six conditional completion forecasts

## Target and scope

At an eligible first-public Phase 1 checkpoint, predict completion of that NCT,
and completion of the first later recorded candidate-linked Phase 2 and Phase 3
NCT(s). Phase 2 has its own completion and later Phase 3 completion; Phase 3 has
its own completion. These are six upper-triangle completion tasks, not later
registration, efficacy, FDA approval or a verified drug-development trajectory.
The checkpoint is the inherited authenticated first-public registry observation,
not an independently verified biological phase-start date.

The coordinator's prospective protocol is in [the task ledger](TASK_LEDGER.md).
The structured-trials skill's source authentication, separate unknown labels,
historical feature firewall, pilot-before-scale and independent-gate workflow
govern this implementation. The builder owns no shared ledger or prior sources.

## Immutable source/data workflow

The executable [builder](../src/phase_by_phase/cross_phase_completion_b45.py)
hashes fixed manifests, the approved B18 name normalizer, selected B38/B26/B12/
B11 artifacts and all nine raw core parts before row projection. Only index
keys and accepted design/sponsor features are projected from B38. Its 112,938
unique keys are checked before restricting to the inherited pure-phase cohort.
No-arm/missing information within that cohort remains present.

Full B12 pre-2024 first-public keys and phase/date provenance extend B26's
recorded normalized DRUG-name candidates beyond its pre-2020 trial boundary.
The full clean intervention table is joined on exact NCT/version, and its
adapter public date must equal the selected checkpoint. The old B26 name/trial
rows replay with zero set differences. Names exclude control/placebo-like
strings using the unchanged B18 normalizer; aliases do not enlarge identity.
Exact strings/normalization are not chemical, indication or program verification.
Combination, obsolete-child and name-fanout flags remain audit-only sidecars;
none drops an index or becomes a predictor.

For each higher-phase question, select the minimum strictly later target
first-public date across **all** names of that index. Retain every target on
that date. Multiple names supporting one index/target do not duplicate its
pair; every support path is retained separately. No status or label enters
this selection, and a first target with an unknown outcome is never replaced
by a later target with a known/successful outcome. Own-phase targets use the
same NCT, including indices without a candidate name.

Before projecting any status, per-core-part key/date tables restrict to selected
target NCTs and public versions strictly before 2024-01-01. Status history has
only these keys, dates, registry status, completion-date provenance and source
file. No results table or 2024+ status/outcome is requested. Raw-file hashing
does not project their values.

Completion exactly reuses B15/B33's first later nonobsolete terminal version,
ordered by public date/version. TERMINATED/WITHDRAWN are zero. COMPLETED is one
only with ACTUAL completion date strictly after the target checkpoint and not
after its public posting: month precision uses month start for the first guard
and month end for the latter guard. Invalid/unknown provenance remains unknown.
Later reopening or contradictory terminal category invalidates the label once
the reversal is strictly before the relevant cutoff; an exact-cutoff reversal
does not invalidate the earlier snapshot. Latest pre-2024 status is retained
in a separate audit table, not used to cherry-pick a replacement terminal event.

No later trial, no candidate name, ongoing/unreported status, invalid completion
date, reversal or censoring is unknown, never automatic failure. Consequently
the modeled question is **conditional on a future observed linked trial having
a known completion outcome**. Its future cohort selection is not suitable for
a population probability of clinical advancement.

## Folds, purging, weights and models

Rolling validation years are 2016–2019. Training indices begin in 2005, precede
January 1 of the validation year, and require a label strictly after the index
and strictly before that training cutoff. Validation labels are strictly before
2024-01-01. Purging uses **all** validation indices/targets, including unknown
ones: no shared index/target NCT or recorded name can remain in training. In
particular, a validation target NCT cannot survive as an own-training index.
An additional transitive name/NCT-component sensitivity is prepared from the
complete candidate-name graph, with the same fixed eligibility rules.

Selected ties have base weight 1 / all selected targets. Known-label fold rows
are normalized again to sum to one per index, with unknown rows assigned zero
model weight. Support counts are conservative distinct-index counts, not
inflated pair/path counts: at least 100 training indices, 50 validation indices,
and 10 indices supporting each class in each partition. Unsupported cells are
explicitly not estimable; no alternative target or weaker purge is substituted.
Model uncertainty resamples whole transitive name/NCT components, not pairs.

The separate gated model entry point uses accepted index DESIGN+SPONSOR only.
It reuses and hash-checks B33 preprocessing/settings, which fit only training
data. RF has 1,000 trees, minimum leaf 5, sqrt features, seed 42, two jobs. HGB
has 200 iterations, learning rate .05, 15 leaves, minimum leaf 20, L2 1, seed
42, early stopping off. No tuning, new ablation, SEC, institutional, target
design, future-name/count/fanout, target status/date or outcome predictor.

Before any real fit, an independent JSON decision must bind the exact full data
manifest, model module and test hashes, with decision PASS_REAL_DATA_CHECKS and
allow_model_fits true. The run freezes its feature list, folds, weights, model
settings, code, source/approval hashes, cohort warning and development-score
exposure. Phase 1→3 is the priority run, followed by the remaining five tasks.
Each new model run is capped at 3,600 seconds, uses cancellable children, checks
live quota before and every 30 seconds during fitting (7% reserve; pause at 90%
used), and requires at least 8 GiB free disk. All partial outputs are preserved;
there is no automatic deletion. Models must wait for coordinator CPU clearance.

## Executed initial attempt

The sandbox denied the project Python's dynamic framework (exit 134) and the
system `shasum` Perl framework (exit 134) during read-only inspection. Project
Python ran successfully through the authorized escalation thereafter. These
were environment access failures, not failed scientific/model runs.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python \
  -m pytest phase-by-phase/tests/test_cross_phase_completion_b45.py -q
```

Initial data tests: exit0, 13 passed in .54s. After the separate gated model
entry was added: exit0, 18 passed in 1.69s; no real-data fitting in these checks.
Tests cover all six cells, name-less retention, date ties/multiple name paths,
2020–23 targets, conservative ACTUAL/month guards, first-terminal/reversal
cutoffs, shared-NCT/name/component purging, unknown validation purging,
per-index weights, distinct-index thresholds, fixed estimator settings,
unfitted preprocessing, gate/hash failures, weighted metrics/cluster intervals
and the pre-fit disk guard.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -u \
  -m phase_by_phase.cross_phase_completion_b45 --pilot 300 \
  --out phase-by-phase/data/processed/b45_data_pilot_2026-11-30_v1
```

Actual 300-index join/label pilot: exit0, 4.089583333s, 385 target NCTs and 8,285
strictly pre-2024 status versions. The deterministic first-300-NCT pilot is not
a representative model sample and has no model score. Manifest SHA-256:
`86e41c467a093ed59d816326ecea6833804b6064cd341c9dae2e27034cf14358`.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -u \
  -m phase_by_phase.cross_phase_completion_b45 \
  --out phase-by-phase/data/processed/b45_data_full_2026-11-30_v1
```

Full initial data build: exit0, 23.536063417s; manifest SHA-256
`1151ba72d162c64b9aec94f59866edfbdcbd324f57fe941aa44f2ea72762f46b`.
Preserved immutable. A fresh full v2 replay binds the final module after adding
the separately gated model entry; it does not overwrite/relabel v1 or change
the target, features, weights or cohort. Independent acceptance remains pending.

Observed full source/data counts: 68,623 pure-phase index rows (19,343 Phase 1;
29,704 Phase 2; 19,576 Phase 3), including 14,373 no-arm rows. B12 supplies
477,191 pre-2024 first-public keys. There are 179,234 name/trial rows, including
40,004 first-public 2020–23 rows. Selected targets number 70,813 NCTs, including
1,438 first-public 2020–23 targets. Their source projection has 1,091,542 pre-2024
status versions; 2,830 targets have a recorded reversal. Old B26 replay
differences: zero. Support paths: 37,138.

All 24 primary fold/task cells pass numerical support thresholds; 23 of 24
component-sensitivity cells do. These are **data-support results, not model
acceptance or predictive scores**. For Phase 1→3, primary known train indices
are 395/525/677/785, known validation indices 302/272/190/160 for 2016–19.
Stopped-class train support is 75/98/139/139; validation 51/67/49/35. The 2016
component sensitivity has only 92 known training indices and must not fit.

No B45 real-data fit has been run at this checkpoint. Full v2 independent data
and model-code review, explicit approval binding, and CPU clearance are the
next execution gates. Existing accepted diagonal model scores remain separate
comparators with different cohorts/denominators.

## Final data/model-code freeze for independent review

The full v2 command replaced only the output argument above with
`phase-by-phase/data/processed/b45_data_full_2026-11-30_v2`: exit0,
12.886298334s. The final pins are:

| Artifact | SHA-256 |
| --- | --- |
| Full v2 manifest | `547411d7f26dae8cc551ee56a43f53ad05423be8a29f937ed1f05da3e8bc0099` |
| B45 data/model module | `3b956496e22f54c61788ee68c02eb7c31a228934000169bb907a044692f5ff70` |
| B45 focused test module | `ee3e3c0591421833cec0f5c60149e3744b338575c2725ae9ceae307e1683812f` |

Actual replay check exit0: all counts equal v1; all pair/fold outputs are byte-
identical. Five audit tables have changed row ordering, not changed records:
bidirectional DuckDB EXCEPT ALL returns zero differences for name trials,
status history, target labels, latest pre-2024 status and name ambiguity.
Comparison against authenticated B38 completion label/date/reversal fields
for every one of the 68,623 own-phase indices returns **zero differences**.
These are builder checks, not independent acceptance.

The independent approval JSON must contain the final full-v2 manifest hash,
current module hash and test hash under `data_manifest_sha256`,
`model_code_sha256` and `test_code_sha256`, respectively, with
`decision: PASS_REAL_DATA_CHECKS` and `allow_model_fits: true`.
Only the independent reviewer can supply that gate.

After independent approval and coordinator CPU clearance, the exact priority
invocation is:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -u \
  -m phase_by_phase.cross_phase_completion_b45 --stage models --cells p1p3 \
  --data phase-by-phase/data/processed/b45_data_full_2026-11-30_v2 \
  --approval INDEPENDENT_APPROVAL_JSON \
  --out phase-by-phase/data/processed/b45_models_p1p3_2026-11-30_v1
```

The subsequent run changes `--cells remaining` and uses a fresh
`b45_models_remaining_2026-11-30_v1` output. This is a reviewable command,
not an assertion it has executed.

## Targeted repair 1/3: independent approval provenance

Independent pre-fit review rejected the initial model gate because
`verify_approval` accepted a builder/self/coordinator declaration without named
independent provenance. This was a **model-gate FAIL**, not a rejection of the
source cohort, labels or accepted prior work. The coordinator authorized only
targeted repair1/3: require literal `independent: true`, a nonempty named
`evaluator` other than builder/self/coordinator/module author, retain exact
data/model/test hashes, and actually fit both fixed estimators on synthetic
missing-value fixtures. No real-data fit was authorized by this repair.

The repaired check rejects empty/nonstring evaluator names, false/missing/
string/numeric independence, self/builder/coordinator/root/module-author names
and canonical builder-agent paths; it continues to reject any changed data,
module or test hash. Named independent reviewers are accepted only when all
other bindings match. This is procedural provenance, not a cryptographic
identity-verification service.

Actual command after repair1:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python \
  -m pytest phase-by-phase/tests/test_cross_phase_completion_b45.py -q
```

Exit0: **36 passed in 5.19s**. This includes actual weighted synthetic fits of
both unchanged RF1000 and HGB200, with nullable Boolean predictors, an entirely
missing nullable floating column, additional numeric missingness, missing
categoricals and validation-only categories. Both produce finite probabilities;
tests inspect the fitted 1000-tree/200-iteration counts, exact fixed parameters,
retained all-missing training column and absence of validation-only categories
from the learned encoder. No real trial features or outcomes entered those fits.

Fresh immutable full v3 data replay binds the repaired module. V1/v2 remain
unchanged. All scientific target/link/label/feature/fold/weight rules remain
unchanged; no score or acceptance threshold was used to choose the repair.
Independent re-evaluation is still required before real-data fitting.

Actual v3 command: the full-data command above with fresh output
`phase-by-phase/data/processed/b45_data_full_2026-11-30_v3`. Exit0,
28.300474417s; zero real-data fits. Counts match v2 and all pair/fold files are
byte-identical; audit-table byte differences are row ordering only.

| Repair1 final artifact | SHA-256 |
| --- | --- |
| Full v3 manifest | `fddb60c44ef1ee3bf28150d5ffef39b6c0d1551555cf980c0f36849faa8f96a8` |
| Repaired B45 module | `b15fdf50c71cbaa97fbe055fad6ea13ebb3cb34be1f6084f11940185c9ac29d2` |
| Expanded B45 tests | `10a1089c58faf11aae077279154a313ee0a6e792a67d205c1c0a0a5c3fc2c9a3` |

These **supersede the v2 pins for future model approval**. The priority model
command must now use full v3 data and its fresh independently authored approval
with `independent: true` and a named `evaluator`, in addition to the three exact
hashes and existing PASS_REAL_DATA_CHECKS/allow_model_fits fields. No old
approval is promoted or edited by the builder. Repair budget used: 1/3.
