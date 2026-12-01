# Results and run order

Start here for **current Leo/Giannis development results**. The detailed
experiment record is in [all-trials](../all-trials/README.md); exact acceptance
and recovery evidence is indexed in [past evaluations](../evaluations/README.md).
Saved datasets and model outputs live under Git-ignored `data/processed/` and
`data/runs/`. Their original paths are preserved because manifests and reviews
bind those paths and hashes. This page does not create new model results.

## Current verified checkpoint

The fixed pooled development sweep has **432 independently accepted model
cells**: 144 core, 72 earlier-evidence, 144 resources-only, and 72 combined.
These are development results; the 2024+ outcome holdout remains sealed.
The [final B50 evaluation](../harness/B50_ALL_TRIALS_EVALUATION.md) and
[current state](../harness/CURRENT_STATE.md) give the exact evidence.

| Three-year completion ROC-AUC | Broad RF | Broad boosting | Pure Phase 1/2/3 RF | Pure Phase 1/2/3 boosting |
| --- | ---: | ---: | ---: | ---: |
| Design + sponsor history | .7881 | .7854 | .8412 | .8411 |
| + earlier-phase evidence | .7871 | .7858 | .8409 | .8406 |
| + organization resources instead | .7843 | .7838 | .8391 | .8405 |
| + resources and earlier evidence | .7833 | .7857 | .8384 | .8409 |

Values are copied from the [accepted all-trials result table](../all-trials/README.md#final-three-year-completion-results). Compare rows within the same cohort and outcome. The table is a short navigation view, not a new evaluation.

## Run order and where to find it

| Order | Run family | Purpose | Code | Evidence / status |
| ---: | --- | --- | --- | --- |
| 1 | Historical replay and cleaning | Pin first-public trial records and cleaned rows | [source guide](../src/phase_by_phase/README.md) | [historical decisions](../HISTORICAL_DATA_DECISIONS.md) |
| 2 | B48 core | Design and sponsor-history pooled completion models | [`all_trials_b48.py`](../src/phase_by_phase/all_trials_b48.py) | [all-trials results](../all-trials/README.md#verified-core-results-design--sponsor-history) |
| 3 | B49 resources | Stage company and institutional resource features | [`all_trials_resources_b49.py`](../src/phase_by_phase/all_trials_resources_b49.py) | [B50 review](../harness/B50_ALL_TRIALS_EVALUATION.md) |
| 4 | B52 earlier evidence | Build strictly earlier-phase evidence columns | [`prior_phase_public_b52.py`](../src/phase_by_phase/prior_phase_public_b52.py) | [B52 protocol](../harness/B52_PRIOR_PUBLIC_EVIDENCE.md) |
| 5 | B53 extensions | Compare earlier evidence, resources, and combined inputs | [`prior_phase_models_b53.py`](../src/phase_by_phase/prior_phase_models_b53.py) | [accepted checkpoint](../all-trials/README.md#current-checkpoint--november-30) |
| 6 | B50 independent review | Replay saved predictions, hashes, and metrics | [evaluation index](../evaluations/README.md) | [final review](../harness/B50_ALL_TRIALS_EVALUATION.md) |

Run IDs and exact commands remain in the [task ledger](../harness/TASK_LEDGER.md)
and per-task evaluations. The [reproduction guide](../REPRODUCING.md) explains
which commands are safe to run and which require pinned data and approval.

## Separate or unfinished work

| Work | Status | Where to read |
| --- | --- | --- |
| B45 phase-specific completion | Some completed cells have independent evidence; the full six-cell matrix is not established as a finished final result | [B45 evaluation](../harness/B45_INDEPENDENT_EVALUATION.md) |
| B35 operations/text | Blocked under its existing repair budget | [B35 evaluation](../harness/B35_INDEPENDENT_EVALUATION.md) |

Older results and interrupted attempts remain in the [detailed research
record](../README.md) and [task ledger](../harness/TASK_LEDGER.md). A historical
entry saying “running” is not evidence that a process is running now.
