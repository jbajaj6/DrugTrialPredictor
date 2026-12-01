# Leo/Giannis source-code map

Modules stay at their original paths because saved run manifests, commands,
imports, and independent evaluations refer to them. The `bNN` suffix connects
a module to task `BNN` in the [ledger](../../harness/TASK_LEDGER.md). Start with
the role below, then follow the matching task evidence.

| Code role | Main modules | Output or next step |
| --- | --- | --- |
| Acquire and pin sources | [`acquire.py`](acquire.py), [`download.py`](download.py), [`historical_source_manifest.py`](historical_source_manifest.py) | Pinned raw sources |
| Replay and clean | [`replay_aact.py`](replay_aact.py), [`historical_adapter.py`](historical_adapter.py), [`clean.py`](clean.py), [`structured.py`](structured.py) | Cleaned tables and schemas |
| Build pooled cohort and design features | [`build_broad_cohort.py`](build_broad_cohort.py), [`all_trials_b48.py`](all_trials_b48.py) | B48 core runs |
| Add organization resources | [`institution_resources_b41.py`](institution_resources_b41.py), [`sec_expansion_b40.py`](sec_expansion_b40.py), [`all_trials_resources_b49.py`](all_trials_resources_b49.py) | B49 inputs |
| Add earlier-phase evidence | [`prior_phase_public_b52.py`](prior_phase_public_b52.py) | B52 inputs |
| Fit fixed extension comparisons | [`prior_phase_models_b53.py`](prior_phase_models_b53.py), [`resource_models_b43.py`](resource_models_b43.py) | B53 and earlier resource runs |
| Evaluate and report | [`evaluate.py`](evaluate.py), [`report.py`](report.py), [`completion_matrix_report_b47.py`](completion_matrix_report_b47.py) | Results and figures |
| Optional / unfinished work | [`completion_operations_b35.py`](completion_operations_b35.py), [`cross_phase_completion_b45.py`](cross_phase_completion_b45.py) | Check the [current status](../../results/README.md#separate-or-unfinished-work) first |

The [SQL index](../../sql/README.md) points to embedded DuckDB queries. The
[visualization index](../../visualizations/README.md) maps figure builders to
outputs. The [reproduction guide](../../REPRODUCING.md) gives commands; this
page does not authorize a model run or final-holdout access.
