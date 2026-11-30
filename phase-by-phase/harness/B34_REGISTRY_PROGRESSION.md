# B34 registry-name next-phase baseline — builder handoff

This is a development-adaptive **registry-continuation surrogate**, pending independent evaluation. Names remain unverified normalized recorded strings. Non-observation is not discontinuation, clinical failure, efficacy or approval. This handoff does not declare scientific readiness.

## Scope and frozen protocol

Only `src/phase_by_phase/registry_progression_b34.py`, `tests/test_registry_progression_b34.py`, this handoff and fresh ignored `data/processed/b34_*` outputs belong to this builder. Existing sources, code, harness, coordinator ledger/state/README and other builders' files were not edited. The structured-trials skill and execution/recovery/current-state instructions were read. The B34 section of the coordinator ledger supplies the estimand, source pins, support gates, chronology and models; acceptance remains with the independent evaluator. This document supplies the bounded execution record for coordinator incorporation without editing its ledger.

One index per recorded name/current pure phase (P1→P2 or P2→P3) uses the earliest first-public date in the accepted B26 graph. All index trials tied on that date contribute equally to design means, counts, missingness and ambiguity flags. Event registration must be at the next pure phase, strictly after checkpoint and **on or before the three-calendar-year anniversary**. Indices with any next/higher phase already observed at or before checkpoint are excluded. Both positive and negative labels require the full anniversary strictly before 2020-01-01. Immature indices, including those with an early positive event, retain unknown labels. Missing dates, pre-window indices and exclusion flags remain inspectable.

Training indices precede 2012-01-01 with maturity before 2015-01-01. Validation indices are 2015–2016; 2012–2014 are embargoed. Training rows for any validation name are removed, and every tied index NCT is used for shared-index-NCT purging. Broad, cleaner and connected-component sensitivities have separately saved support. The cleaner sensitivity requires all five index ambiguity flag means to equal zero; it does not redefine the broad cohort. The component sensitivity additionally removes training names connected to validation names through **any B26 name–NCT edge**. This all-era graph is used only to define conservative exclusion, never as a feature or a verified identity. Broad and component validation observations are identical.

## Authentication and temporal features

All used files are SHA-256 authenticated **before schema/row queries**. Frozen B26 manifest: `981a3820c29c0af99ee70437ab256c89e0898dc18c1c421773dd1f485956ff97`; name–trial child: `a2d4dcfa3ea1a4b7a754510cf8fc7ba740ee8284c7f3b8fee4268e67c22d8aa7`; trials: `4ebf9ed3fe5c497080ab6e510a584f20b55ed095d82c1e379b5fa7dbe1158be7`. Used conditions are pinned through that authenticated manifest. B12 guidefix manifest: `d5372be530387be471b5a70704ee68c0b7926b987ac12b28ec6bcb662ee17b68`; first-public design: `8e5e716d9d8dbe0386ef541feb93af6a25a4e53bb14aad62ebd9adc80d3b0a7a`. No manifest path is followed into upstream/raw sources. No results, significance, holdout, chemical API or external acquisition is used.

The B12 projection is explicit and joins B26 on NCT, version **and date**. It excludes enrollment, status and outcome fields. Design features are phase, year, tied index count; arm/intervention/link/alias counts; randomized, parallel, treatment, masked, industry and archive-left-truncation indicators; each mean and missingness; and the B26 unlinked, one-sided, control, shared experimental/control and combination/conflict flag means. Sponsor identity is never a model category. Missing numeric values are imputed from training medians with missingness indicators; all-empty training features remain defined. Scaling and preprocessing fit on training only.

History counts use registrations **strictly before** checkpoint: all and phase-specific trial counts, distinct earlier recorded sponsors and conditions, elapsed observed days, and missing sponsor/condition counts. Earlier sponsor names use lower/trim exact recorded first-public names, without parent-company mapping. Conditions retain the accepted limitation of exact-version provenance without an independent child-publication date. All-era name summaries, future phase/count/fanout, future aliases/conditions, label/event dates, horizon and identity strings are excluded from feature allowlists. P1 eligible histories naturally have no prior observed phases under this earliest-index/previous-higher exclusion estimand; P2 histories can contain prior P1 observations.

## Models and artifacts

Models are unweighted training prevalence, phase rate, logistic regression, RF 1,000 trees/minimum leaf 5, and HGB 200 iterations/learning rate .05/15 leaves/minimum leaf 20/L2 1. Seed is 42; HGB early stopping is disabled. The paired primary comparisons use design versus design plus history on exactly matched validation rows. The fixed pilot draws at most 1,000 training/500 validation rows per cohort with seed 42 without stratification or label-based selection; the full run uses all eligible supported rows. No tuning follows pilot scores.

Support requires 100 training rows, 50 validation rows and ten observations of each class in each split. These gates apply to pooled scores and each displayed transition; unsupported transitions get counts and null scores. Saved predictions independently determine AUC, AP, Brier, log loss, ten fixed calibration bins and design-plus-history minus design differences. The paired bootstrap resamples recorded-name clusters, 200 fixed-seed draws, retaining both transitions of a name together. Single-class resamples do not receive invented AUC/AP values; valid draw counts are saved. These intervals do not correct adaptive development selection or establish molecular identity.

Each model output directory contains:

- `connected_history.parquet`: all B26 name–trial registrations, including names that never advance, plus exact design provenance/missingness.
- `index_support.parquet`, `already_higher.parquet`, `label_events.parquet`, `labels.parquet`: all tied supporting source keys, already-higher exclusion evidence and separate event/label evidence, with mature/censored flags.
- `history_lineage.parquet`, `history_features.parquet`, `features.parquet`: strictly earlier contributing source keys, latest history date and explicit numeric feature table.
- `split_membership.parquet`, `model_membership.parquet`, `support.json`, `coverage.json`: exclusions/purges, exact sampled/full train/validation membership, phase/class support and denominator accounting.
- Per-cohort and combined `predictions.parquet`, `metrics.json`, `calibration.json`, `paired_comparisons.json`: probabilities and recomputable score/uncertainty evidence.
- `source_authentication.json`, `report.json`, `manifest.json`: used input hashes, code/test hashes, settings, features, model definitions, caveats and all content-output hashes.

The local DuckDB cap is 2 GiB, two threads and no spill; BLAS/OpenMP and RF use two threads. The task runs under the existing supervisor's 3,600-second/$0/7%-reserve gate (10% conservative boundary), within the user's eight-hour overall authorization. The command recorder bounds a subprocess to 3,500 seconds. A nested quota probe failed during App Server initialization; the existing supervisor remains responsible for its live 30-second fail-closed monitoring. Its read-only task state was confirmed `running`, max_seconds 3600, projected_percent 4. No paid inference is used.

## Executed checks, failures and repair accounting

Commands ran from `phase-by-phase/` through `../.venv/bin/python data/processed/b34_execution_2026-11-27_v1/run_command.py <log-name> <command...>`. The recorder sets `PYTHONPATH=src`, disables bytecode and limits numerical-library threads to two. Exact argument arrays, exit codes, timings and log paths are in `data/processed/b34_execution_2026-11-27_v1/commands.jsonl`.

| Command after recorder prefix | Log name | Observed result |
| --- | --- | --- |
| `../.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_registry_progression_b34.py` | `focused_initial` | Exit 0; 18 passed in 8.08s, including actual frozen-model fits. |
| Same focused command after hardening | `focused_final` | Exit 0; 19 passed in 14.50s. |
| `../.venv/bin/python -m pytest -q -p no:cacheprovider tests` | `full_tests_initial` | Exit 0; 682 passed, five existing DuckDB deprecation warnings, 88.07s. |
| Same full-suite command on final B34 code | `full_tests_final` | Exit 0; 698 passed, five existing warnings, 84.64s. Other builders' concurrently added tests explain the changing project count. |
| `../.venv/bin/python harness/check.py` | `harness_initial`, `harness_final` | Both exit 0/PASS. |
| `../.venv/bin/python -m phase_by_phase.registry_progression_b34 --pilot --out data/processed/b34_pilot_2026-11-27_v1` | `pilot_initial` | Exit 0; 30.67s. Preserved initial pilot. |
| Same module with `--pilot --out data/processed/b34_pilot_2026-11-27_v2` | `pilot_final` | Exit 0; 43.70s. Final code, identical scientific specification. |

The synthetic tests cover calendar/leap-day and inclusive horizon boundaries; early positives still censored without full follow-up; next/higher phase before or tied with checkpoint; multiple tied index and event registrations; no self/same-day history; future registration/sponsor/condition/flag additions leaving earlier features unchanged; exact design version availability; missing dates and missing designs remaining unknown; ambiguity flags retained in the broad denominator; source-version bleed rejection; shared candidate names and index NCTs; transitive bipartite components; embargo/date splits; authentication failure before any query; tampered child pins; actual logistic/RF1000/HGB200 fits with missing/all-empty training columns; matched predictions; calibration/paired bootstrap reproducibility; and unsupported transition score suppression.

**One conservative engineering hardening round is charged; two repairs remain.** After the initial passing pilot, final code added explicit sampled/full model membership, transition-level support suppression, machine-readable transition coverage and fail-closed split-overlap assertions. No source, target, cohort, folds, feature set or model settings changed. The initial pilot remains preserved; there was no production test or model failure.

Two separate source-checker runs (`pilot_inspection`, `pilot_inspection_diagnostic`) exited 1 because the checker compared a Python date read from saved Parquet with a pandas Timestamp read from DuckDB. The diagnostic log identifies the same calendar dates. Normalizing checker dates corrects this checker defect; no production code or artifact was changed for it. These failures are not hidden or counted as scientific redesign. Additional diagnostic-only failures: nonexistent local `pyproject.toml` (exit 1), nested quota probe timeout (exit 1), and sandbox denial of `ps` (exit 1). No permission escalation was attempted. Details are retained in `execution_notes.json` and the supervisor session log.

The builder's separate algorithmic audit (`inspect_artifacts.py` in the execution directory) authenticates source pins, reconstructs all indices, labels, event/support/history source-key sets and numeric features from the accepted sources; reconstructs components independently with SciPy's sparse graph; verifies exact model memberships and support; and recomputes every displayed metric/calibration bin and paired point difference from predictions. Its passing result is a builder check, not an independent evaluator verdict. Arrow's sandboxed hardware-query warnings, if present in replay logs, do not themselves indicate a failed data check.

## Full eligible model results

The actual full run exited 0 in **71.83 seconds** (69.06 seconds reported internally). It writes `data/processed/b34_full_2026-11-27_v1`; no prior run was overwritten. All three cohorts and both transitions meet the frozen support gate. No settings were changed after observing these scores.

| Cohort / transition | Train n (positive) | Validation n (positive) |
| --- | ---: | ---: |
| broad / pooled | 12,675 (1,316) | 4,750 (299) |
| broad / 1 | 4,816 (574) | 2,412 (184) |
| broad / 2 | 7,859 (742) | 2,338 (115) |
| cleaner / pooled | 3,288 (270) | 2,103 (149) |
| cleaner / 1 | 1,407 (170) | 1,073 (86) |
| cleaner / 2 | 1,881 (100) | 1,030 (63) |
| component / pooled | 8,955 (382) | 4,750 (299) |
| component / 1 | 3,596 (198) | 2,412 (184) |
| component / 2 | 5,359 (184) | 2,338 (115) |

B26 supplies 111,060 name–trial records and 42,844 candidate names across all three phases. The 36,080 P1/P2 indices include 24,416 mature eligible rows, 7,921 rows assigned the censored exclusion and 3,743 assigned already-higher phase. Flags are retained independently, so censored and already-higher can overlap: the total censored flag count is 8657. There are 6,941 embargoed eligible indices, 12,725 chronological candidate training indices and 4,750 validation indices. Name purging removes 50 training indices; shared-index-NCT purging removes zero in this unique-NCT/first-public-date source. The component rule removes 3,770 chronological training indices in total (including any overlap with the name purge), leaving 8,955. Exact first-public design joins are available for all 111,060 connected name–trial records.

Broad-cohort validation scores (P1→P2: 184/2,412 positives; P2→P3: 115/2,338; pooled: 299/4,750):

| Model / features | AUC pooled | AUC P1→P2 | AUC P2→P3 | AP pooled | Brier pooled | Log loss pooled |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| prevalence / baseline | 0.50000 | 0.50000 | 0.50000 | 0.06295 | 0.06066 | 0.24530 |
| phase_rate / baseline | 0.55741 | 0.50000 | 0.50000 | 0.07116 | 0.06074 | 0.24547 |
| logistic / design | 0.56043 | 0.52449 | 0.58661 | 0.07553 | 0.06091 | 0.27336 |
| logistic / design_history | 0.56859 | 0.52472 | 0.61111 | 0.07541 | 0.06093 | 0.27397 |
| rf1000 / design | 0.65689 | 0.67225 | 0.60862 | 0.12846 | 0.05798 | 0.22700 |
| rf1000 / design_history | 0.66504 | 0.67281 | 0.63003 | 0.13092 | 0.05782 | 0.22592 |
| hgb200 / design | 0.67459 | 0.69574 | 0.61835 | 0.12702 | 0.05800 | 0.22569 |
| hgb200 / design_history | 0.68901 | 0.69787 | 0.65395 | 0.13317 | 0.05775 | 0.22368 |

Sensitivity scores are separate comparisons; cleaner validation uses a smaller population. Component sensitivity preserves the broad validation observations.

| Cohort / model / features | AUC pooled | AUC P1→P2 | AUC P2→P3 | AP pooled | Brier pooled |
| --- | ---: | ---: | ---: | ---: | ---: |
| cleaner / logistic / design | 0.65533 | 0.67063 | 0.63243 | 0.12529 | 0.06549 |
| cleaner / logistic / design_history | 0.65576 | 0.67027 | 0.63394 | 0.11969 | 0.06597 |
| cleaner / rf1000 / design | 0.68566 | 0.70537 | 0.65317 | 0.13045 | 0.06479 |
| cleaner / rf1000 / design_history | 0.68206 | 0.70410 | 0.64183 | 0.12298 | 0.06500 |
| cleaner / hgb200 / design | 0.65393 | 0.66991 | 0.61673 | 0.11652 | 0.06848 |
| cleaner / hgb200 / design_history | 0.64040 | 0.67087 | 0.57989 | 0.11043 | 0.06957 |
| component / logistic / design | 0.63150 | 0.61893 | 0.61622 | 0.10656 | 0.06037 |
| component / logistic / design_history | 0.62678 | 0.61958 | 0.59483 | 0.10686 | 0.06098 |
| component / rf1000 / design | 0.64141 | 0.64981 | 0.59999 | 0.11276 | 0.05871 |
| component / rf1000 / design_history | 0.64483 | 0.64891 | 0.60965 | 0.11446 | 0.05868 |
| component / hgb200 / design | 0.63747 | 0.65077 | 0.59338 | 0.10881 | 0.05943 |
| component / hgb200 / design_history | 0.62914 | 0.64659 | 0.57366 | 0.10795 | 0.05948 |

Primary broad paired AUC differences, history minus design, with fixed 200-draw recorded-name-cluster percentile intervals:

| Model | Transition | AUC difference | 95% interval | Valid draws |
| --- | --- | ---: | --- | ---: |
| logistic | pooled | +0.00816 | [+0.00049, +0.01701] | 200 |
| logistic | 1 | +0.00023 | [-0.00086, +0.00140] | 200 |
| logistic | 2 | +0.02450 | [+0.00574, +0.04639] | 200 |
| rf1000 | pooled | +0.00815 | [-0.00301, +0.02064] | 200 |
| rf1000 | 1 | +0.00056 | [-0.00390, +0.00484] | 200 |
| rf1000 | 2 | +0.02142 | [-0.01691, +0.05595] | 200 |
| hgb200 | pooled | +0.01442 | [+0.00407, +0.02754] | 200 |
| hgb200 | 1 | +0.00212 | [-0.00420, +0.00954] | 200 |
| hgb200 | 2 | +0.03560 | [+0.00690, +0.06443] | 200 |

The 0.80 development aspiration is not met. Pooled discrimination includes phase differences, so per-transition results above are essential. P1 has no eligible strictly earlier phase registrations under this estimand; small P1 differences between feature groups can arise from joint pooled fitting and tree feature subsampling, rather than new within-P1 history information. The source window, left truncation, alias drift, outside-registry activity, recorded-control/shared/combination ambiguity, and unresolved name/program identity limit interpretation. No final holdout was accessed and no model was retuned after these results. Full calibration, per-transition AP/Brier/log loss and all 108 paired metric intervals remain in machine-readable artifacts.

## Replay evidence and handoff boundary

Full-run manifest SHA-256: `085e2cded3bce57772229f59670c9eb9dd5ba3fd5108c919ace954f8b3190908`. Module SHA-256: `a88c86cf1af821cb32d997e44bd02213ac20ff339536a3c9ab0af90188e6287e`; focused tests SHA-256: `f22b2d8f95fc8537cbf4ed887b6cf4de5054f7539d7b377c2901ed3c977d9790`. Full content-output hashes and six source/manifest pins are saved in that manifest. The execution directory retains exact command arrays, errors, the frozen B34 protocol text/hash and separate audit scripts.

Pilot-to-full source-stage replay (`stage_replay`, exit 0, 4.86s) matched all values in nine tables: connected history, index support, labels, label events, already-higher evidence, history lineage, history features, model features and split membership. Seven were byte-identical. Index support and history lineage differed only in physical order within export sort ties; canonical source-key comparisons matched every row. No source row was selected or discarded based on that ordering.

Separate bootstrap replays used only saved predictions and reproduced all 108 metric intervals for each final pilot/full run (`pilot_bootstrap`: exit 0, 24.74s; `full_bootstrap`: exit 0, 32.16s), with 200 name-cluster draws per comparison. These checks include the fixed random stream, matched names/rows, percentile bounds and valid-draw counts.

Final full-source reconstruction (`full_inspection`) exited **0 in 139.87s**: all **36,080 labels**, **1,731,840 feature values**, supporting/event/history key sets, source/output hashes, independent sparse-graph exclusions, model membership/support, **72 metric rows**, calibration bins and paired point differences matched. It checked **92,824 prediction rows**. The final pilot reconstruction (`pilot_inspection_dates_fixed`) likewise exited 0 in 162.67s, checking the same source/feature universe and its 12,000 pilot prediction rows.

The supplementary row-level check (`prediction_labels`) exited 0 in 1.07s: every prediction and training-membership label/name/phase matches the corresponding independently reconstructed eligible source index; checkpoints match, probabilities are finite/in-range, keys are unique and model/feature-group validation sets match within each cohort.

Exact final commands after the recorder prefix:

```text
../.venv/bin/python -m phase_by_phase.registry_progression_b34 --out data/processed/b34_full_2026-11-27_v1
../.venv/bin/python data/processed/b34_execution_2026-11-27_v1/inspect_artifacts.py data/processed/b34_full_2026-11-27_v1
../.venv/bin/python data/processed/b34_execution_2026-11-27_v1/recompute_bootstrap.py data/processed/b34_full_2026-11-27_v1
../.venv/bin/python data/processed/b34_execution_2026-11-27_v1/compare_stages.py data/processed/b34_pilot_2026-11-27_v2 data/processed/b34_full_2026-11-27_v1
../.venv/bin/python data/processed/b34_execution_2026-11-27_v1/verify_prediction_labels.py data/processed/b34_full_2026-11-27_v1
```

**Bounded builder handoff is complete; independent acceptance is pending.** There is no unresolved implementation/check failure in this handoff. Recorded scientific limits and the unmet 0.80 aspiration remain. Original pilot and failed checker logs are preserved. One engineering hardening round is charged; the source/estimand/features/folds/model specification was never relaxed. The final artifact index and hashes are in `data/processed/b34_execution_2026-11-27_v1/final_handoff_manifest.json`. Coordinator ledger/state/README updates and the independent accept/reject verdict are outside this builder's file ownership.
