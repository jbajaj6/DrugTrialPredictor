# B48: unified all-trials completion experiments

## Frozen scope

The [prospective B48–B50 protocol](TASK_LEDGER.md) replaces neither previous
accepted results nor stopped B45/B47 work. This new module retains all112938
authenticated B38first-public2005–19DRUG-trial keys, all phases and study types,
oneNCTrow, with no link/arm/resource requirement. B38contains108534INTERVENTIONAL,
4015OBSERVATIONAL and389EXPANDED_ACCESS rows; it is not an all-interventional
target cohort. Only sponsor-history contributors use the accepted256357
interventional B33history, including nondrug studies. Existing B38/B43/B46
development results were already seen; this is development-adaptive, not final
holdout validation. The complete local structured-trials skill, AGENTS,
execution/recovery rules and current state were read and applied.

Only the new [module](../src/phase_by_phase/all_trials_b48.py), dedicated
[tests](../tests/test_all_trials_b48.py), this handoff and fresh ignored b48_*
artifacts are owned by this builder. No B40/B41/B35 repair, raw download,
root-Jai/source/harness edit, B45/B47 continuation, Git push or real-data fit
was performed by this builder.

## Historical data and feature parity

All selected input files are SHA-bound before row projection: accepted B38
keys/features, B33events/cumulative history, B12first-public summary,
B11arms/interventions, raw core and the exact-version condition/collaborator/
planned-primary/planned-secondary parts. Jai's actual features/config/trialSQL/
sponsorSQL are read-only hash-bound references, not imported for execution.
B38label/date/reversal/finance fields are **never projected**.

The adapter replays accepted B33strict-asof sponsor history at each exact
first-public key and checks equality with B38counts/dates. Jai-style history
adds exactly three predictors: priorfinished=completed+stopped; firsttrial from
priorregistered=0; stoprate=(stopped+1)/(finished+2). Missing sponsor remains
unknown. This is fixed Beta(1,1), **not** Jai's smoothing5/future-pooled2015prior
or retrospectively recorded end-date filtering. Same-day/future sponsor
availability fails closed; shared historical sponsor identities are not by
themselves called leakage.

Base design retains accepted B38design. Additional exact first-version inputs
include phase ordinal, DMC, eligibility sex/healthy/parsed age/pediatric,
recorded/planned start year, collaborator/condition/planned-outcome counts,
distinct recorded DRUG names and comparator-arm flags. Unknown/unreported
values remain missing; absence of a newly counted child is not silently zero.
Counts join exact NCT/version and inherit that parent public record; cleaned
arm/intervention adapter dates must equal the selected checkpoint.

`feature_parity.json` enumerates actual mappings and gaps. MeSH tables lack
NCTversion/public-date provenance; disease areas and MeSH counts are unknown
and excluded, not fabricated. Eligibility-length/inclusion/exclusion/biomarker
text features are not computed because new NLP is out of scope. Existing
historical fields are mapped rather than duplicated as Jai aliases. The cohort
is first-public, not Jai's final-status/interventional/start-date/registration-
lag-filtered cohort; no claim of exact Jai parity is made.

## Three distinct outcomes

Only selected NCTs and public versions strictly before2024-01-01 enter status
projection. Per-part key/date scope is materialized **before** requesting status
or completion-date values. Results are never read. Undated versions are counted
using keys only, without projecting their statuses. Original first-terminal
labels/date/reversal and source fields remain separate audit columns.

1. `reference`: first later nonobsolete terminal version in public-date/version
   order. TERMINATED/WITHDRAWN=0. COMPLETED=1 only with ACTUAL completion date
   conservatively after checkpoint and not after posting: month start/end
   guards match B15/B33. Reopening or terminal-category reversal strictly before
   the observation cutoff makes the reference unknown. Labels at the cutoff
   are not available. Same-public-day terminal/ongoing or completed/stopped
   contradictions strictly before the cutoff also remain unknown. Any
   nonobsolete terminal assertion public on/before the checkpoint day, across
   all versions, blocks a fresh outcome; dates cannot order same-day versions.
2. `unknown_zero`: each split's unknown reference label becomes an explicitly
   **assumed** zero, preserving its original reason. This includes ongoing,
   unreported, invalid and reversed records; it is not confirmed stopping and
   is not Jai's cohort/target. Training observation cutoffs vary by rolling
   year; validation uses pre2024. Unequal follow-up/label drift remain explicit.
3. `three_year`: public documentation, not biological completion date, on or
   before checkpoint+pandasDateOffset(years=3), with leapday clamping. The
   anniversary must be strictly before the split cutoff. A valid completed
   label documented strictly after checkpoint and on/before anniversary is1.
   Otherwise valid mature records are0='no documented completion within window'.
   Invalid completion-date/source contradictions/reopening known by anniversary
   remain unknown; post-anniversary changes do not rewrite that historical
   documentation. Reference-unknown does not automatically make this an
   unknown-zero assumption: active assumption flags apply only to experiment2.

All checkpoint rows stay in cleaned features/fold audits; only fold-specific
unknown/immature labels are excluded from that experiment's fitting/scoring.
Candidate recorded-name/NCT overlap is audited on eligible train/validation
rows, not used as a predictor or linkage gate. No phase-specific models or
verified-drug claim is introduced.

## User-added pooled pure-phase model cohort

Before any new model score, the user authorized a second pooled model cohort:
`--cohort all|pure123` (default `all`). The cleaned data and resource tables
still contain all112938keys. `all` trains/evaluates that broad cohort;
`pure123` retains exactly68623 rows whose inherited `phase_category` is exactly
PHASE1, PHASE2 or PHASE3. This is one pooled model per feature/model/outcome
combination, not the stopped phase-specific analysis and not linked-drug
earlier-phase aggregation. Missing/mixed/Phase4/early-phase rows are excluded
only from the second model cohort, not deleted from source/cleaned artifacts.

Both full training and validation fold-key tables are filtered before any
known-label selection. Unknown counts and support gates are computed on the
selected full folds; model support thresholds do not change. The freeze binds
cohort, scope, total cleaned/selected counts, selected key hash, each fold's
support funnel and eligible train/validation key hashes. The worker requires
the independently approved cohort and matching frozen membership/key hashes.

Every model/baseline's diagnostics include
`pure123_same_saved_validation_predictions`: metrics computed directly from
the saved pure-phase validation predictions, with exact key hash. Compare
broad-trained and restricted-trained models only on matching pure validation
keys, years, outcome and model/feature group; their different-population
overall AUCs are not an apples-to-apples training comparison. This diagnostic
does not refit, alter predictions or select a favorable cohort from scores.
No earlier-phase linked results were silently added to either feature ladder.

## Gated fixed model execution

The feature ladder is historicaldesign; +threeJai-stylehistory; +B49exact
resourcevalues/coverage; +B49exact-or-probable resourcevalues/coverage. B49
tables join all112938exact B38KEYS one-to-one, with missing values preserved.
Alternative source tables are namespaced, not summed together. B49policy must
declare identity_retrospective=true, institutional_policy_only=true and
original_vintage_approved=false. The input-key hash, all output hashes,
declared numeric b49_* allowlists and independent resource manifest/code/test
bindings are required. Match-confidence/method/entity/target/outcome/date audit
metadata is forbidden in predictors. No resource artifact is required to build
or audit core data or run an independently approved core experiment.

Models are fixed logisticC1/max_iter1000/seed42; RF1000/minleaf5/sqrt/seed42/
jobs2; HGB200/lr.05/leaves15/minleaf20/L2=1/noearlystopping/seed42. All use
train-only median/missing indicators/scaling and unknown-safe onehot. Actual
synthetic missing-value fits cover every estimator. OneNCTrow needs no repeated-
target weights. Training prevalence and training phase-category-rate baselines
use identical eligible validation NCTs; unseen/missing phase falls back to
training prevalence. No undated disease baseline is invented.

Four rolling2016–19folds use Jan1training observation cuts and exclusive
2024-01-01validation outcome cutoff. Support is100training/50validation and10
each class per partition or explicitly non-estimable. Metrics include both
class ROC-AUC/AP with honest outcome labels, Brier/logloss/calibration,
200draw sponsor-cluster pointwise intervals, year/phase/study-type breakdowns,
interventional-only same-prediction diagnostics and confirmed-subset diagnostics.
Missing sponsors get separate NCT uncertainty clusters; drug-name identity is
not used as a sample-independence claim. C's reference-target subset diagnostic
is clearly not its primary3year target.

Prefit gate schema (independent B50author, never builder/self/coordinator):

```json
{
  "task": "B48_PREFIT",
  "decision": "PASS_REAL_DATA_CHECKS",
  "independent": true,
  "evaluator": "NAMED_INDEPENDENT_EVALUATOR",
  "allow_model_fits": true,
  "data_manifest_sha256": "EXACT_DATA_MANIFEST_SHA",
  "model_code_sha256": "EXACT_B48_MODULE_SHA",
  "test_code_sha256": "EXACT_B48_TEST_SHA",
  "approved_outcomes": ["reference", "unknown_zero", "three_year"],
  "approved_groups": ["design", "design+sponsor"],
  "approved_cohorts": ["all", "pure123"],
  "approved_years": [2016, 2017, 2018, 2019]
}
```

Resource execution additionally requires approved resource groups and
`resource_manifest_sha256`, `resource_code_sha256`, `resource_test_sha256`.
Every run freezes exact data/fold/group/settings/approval/code/resource bindings
**before** baseline prediction or fitting. Workers are sequential, cancellable,
two-thread; live quota is fail-closed before and every30s during fits,7%reserve,
pause at90%used,3600s per outcome/run and8GiB free-disk floor. Prior artifacts
and partial outputs are preserved, never automatically deleted. One fixed
outcome per run bounds runtime without choosing an outcome from its score.

## Executed tests and coordinator commands

Builder command:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python \
  -m pytest phase-by-phase/tests/test_all_trials_b48.py -q
```

Exit0: **33passed in3.43s**. The coordinator separately ran the same visible
version:33passed in8.11s. Tests cover calendar/leap/maturity/exact cutoff
boundaries, post-anniversary reversals, invalid/same-day contradictory sources,
already-known checkpoints, actual SQL month guards, actual adversarial Parquet
firewall (2024+and otherNCT statuses never projected), all phase/study-type
retention, Jai history missingness/smoothing/asof dates, nullable Boolean/age
designs, actual fixed3estimator missing/unseen-category fits, exact independent
gates/hash/scope rejection, train-only baselines, honest class metrics,
interventional/confirmed-subset diagnostics and sponsor uncertainty.

Coordinator's actual-data commands (not yet executed by this builder):

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -u \
  -m phase_by_phase.all_trials_b48 data --pilot-per-year 10 \
  --out phase-by-phase/data/processed/b48_data_pilot_2026-11-30_v1

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -u \
  -m phase_by_phase.all_trials_b48 data \
  --out phase-by-phase/data/processed/b48_data_full_2026-11-30_v1
```

After the actual data/code gate, one independently approved2016core pilot:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -u \
  -m phase_by_phase.all_trials_b48 models --pilot-year --scope core \
  --cohort all \
  --outcome reference --data EXACT_APPROVED_DATA_DIRECTORY \
  --approval EXACT_INDEPENDENT_DECISION_JSON \
  --out phase-by-phase/data/processed/b48_reference_pilot_models_2026-11-30_v1
```

Full commands remove `--pilot-year`, use approved full data and fresh outputs;
repeat separately for the three fixed outcomes, without score selection.
`--scope resources --resources EXACT_APPROVED_B49_DIRECTORY` adds only the
two resource groups later, avoiding unnecessary baseline-model refitting;
`--scope all` executes the entire frozen ladder when all inputs are ready.
No real-data model run or scientific/predictive acceptance is claimed here.

## Targeted timing repair 1/3 — 2026-11-30

Independent prefit review rejected the initial implementation: an initial
RECRUITING version plus a newer WITHDRAWN version on the checkpoint day and
a later valid COMPLETED version was incorrectly labeled as a fresh success.
The exact-initial-version join missed same-day terminal knowledge. The
coordinator authorized two bounded fixes: aggregate all nonobsolete terminal
assertions public on/before the checkpoint date, and make same-public-day
contradictions strictly before the reference cutoff unknown with an explicit
`contradictory_statuses_same_public_day` reason. Exact-cutoff contradictions
are not yet observed. No other label/cohort/feature/model rules changed.

The independent actual full-v1 review found no terminal-at-checkpoint cases,
but four wrongly confirmed same-day contradictions (three completed, one
stopped). Their original labels remain separate audit values; the repaired
reference must exclude them and unknown-zero must visibly mark its assumptions.
The expected reference counts, pending actual v2 replay, are55758positive,
15336negative and41844unknown. This expectation is not an executed v2 result.
All v1 artifacts are preserved and no model fitting is authorized by this fix.

Executed the focused test command above after repair: exit0,
**49passed in4.28s**. Actual SQL fixtures cover all three terminal statuses
on/before checkpoint, same-day terminal/ongoing and completed/stopped mixtures
in both version orders, obsolete and nonterminal controls, compatible stopped
statuses, exact-cutoff exclusion and visible assumed-zero/three-year unknowns.
The fixed-estimator synthetic fixtures also reran; no real-data fits ran.

Coordinator fresh replay commands (never overwrite v1):

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -u \
  -m phase_by_phase.all_trials_b48 data --pilot-per-year 10 \
  --out phase-by-phase/data/processed/b48_data_pilot_2026-11-30_v2

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -u \
  -m phase_by_phase.all_trials_b48 data \
  --out phase-by-phase/data/processed/b48_data_full_2026-11-30_v2
```

Independent review must bind the fresh data manifest and repaired source/test
hashes before any model run. The builder does not grant approval.

## Cohort-addition freeze — 2026-11-30

The prospective user addition above does not reset timing repair1/3, which
remains in place. Allv1/v2 data are immutable. Code/policy changed, so the
coordinator must make freshv3 pilot/full data artifacts using the same data
commands with output names `b48_data_pilot_2026-11-30_v3` and
`b48_data_full_2026-11-30_v3`. These replays synchronize code binding; the full
cleaned cohort/label rules and112938keys are unchanged by model-cohort choice.

Focused command above executed after the addition: exit0,
**53passed in4.66s**. New fixtures test both-partition cohort retention before
known-label selection, unknown/support funnel, no source mutation, overlap
rejection, missing/negative/duplicate/unapproved cohort gates, worker cohort/
year/key/count tampering, same-pure-validation saved-prediction metrics/key
hashes, and actual model-run freeze/support-skip without fitting. All timing
repair and fixed-estimator synthetic fixtures reran. No real-data fits ran.

Run names must distinguish both cohorts and use new directories, for example:
`b48_reference_all_pilot_models_2026-11-30_v1`,
`b48_reference_pure123_pilot_models_2026-11-30_v1`,
`b48_reference_all_core_models_2026-11-30_v1`, and
`b48_reference_pure123_core_models_2026-11-30_v1`. Use explicit `--cohort all`
or `--cohort pure123` with the existing models command and exact independently
approvedv3 data/decision. Repeat separately for each frozen outcome; resource
groups retain their separate scope and require B49 approval. No model launch
or predictive acceptance is granted by this handoff.
