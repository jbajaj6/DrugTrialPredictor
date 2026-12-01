# SQL and table joins

The Leo/Giannis extension currently keeps its DuckDB SQL **inside the Python
modules that execute it**. There are no standalone `.sql` files to run. This
folder indexes the real query locations; extracting queries into separate
files would change paths and frozen code hashes for accepted runs.

| Query area | Implemented in | Related explanation |
| --- | --- | --- |
| Historical registry replay and first-public versions | [`replay_aact.py`](../src/phase_by_phase/replay_aact.py), [`historical_adapter.py`](../src/phase_by_phase/historical_adapter.py) | [historical decisions](../HISTORICAL_DATA_DECISIONS.md) |
| Historical child-table joins | [`historical_adapter.py`](../src/phase_by_phase/historical_adapter.py) | [cleaned schema](../HISTORICAL_CLEANED_SCHEMA.md) |
| Pooled design/cohort features | [`all_trials_b48.py`](../src/phase_by_phase/all_trials_b48.py) | [all-trials table flow](../all-trials/README.md#how-the-cleaned-tables-connect) |
| Company and institutional resource joins | [`all_trials_resources_b49.py`](../src/phase_by_phase/all_trials_resources_b49.py), [`institution_resources_b41.py`](../src/phase_by_phase/institution_resources_b41.py) | [resource protocol](../harness/B49_RESOURCE_EXPANSION.md) |
| Earlier-phase evidence joins | [`prior_phase_public_b52.py`](../src/phase_by_phase/prior_phase_public_b52.py) | [B52 protocol](../harness/B52_PRIOR_PUBLIC_EVIDENCE.md) |

See the [source-code map](../src/phase_by_phase/README.md) for the surrounding
Python flow and the [results index](../results/README.md) for the order in which
these queries feed runs.
[`clean.py`](../src/phase_by_phase/clean.py) and
[`structured.py`](../src/phase_by_phase/structured.py) perform Python-side
cleaning; they are not SQL files.
