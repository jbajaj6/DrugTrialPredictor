# Leo/Giannis final-run code

This folder contains the **source used by the accepted historical extension**.
The 25 Python files are byte-identical copies from archive commit
[`169212a`](https://github.com/jbajaj6/DrugTrialPredictor/commit/169212a0e85c702816b5faff010aa2bde79511d6).
Their location changed for this preview; the accepted models were **not refit**
from this folder. Original manifests and protocols remain on the
[research archive branch](https://github.com/jbajaj6/DrugTrialPredictor/tree/leo/giannis-research-archive/phase-by-phase).

## Read the code in run order

| Step | Purpose | Main files in `src/phase_by_phase/` |
| ---: | --- | --- |
| 1 | Acquire and pin source versions | `acquire.py`, `historical_source_manifest.py`, `replay_aact.py` |
| 2 | Clean and join historical tables | `historical_adapter.py`, `historical_results_adapter.py`, `historical_design_summary.py`, `clean.py`, `structured.py` |
| 3 | Build cohort and sponsor history | `build_broad_cohort.py`, `completion_sponsor_b33.py`, `broad_completion_finance_b38.py` |
| 4 | Fit core pooled completion models | `all_trials_b48.py` |
| 5 | Stage organization resources | `sec_finance_b36.py`, `sec_expansion_b40.py`, `institution_resources_b41.py`, `institution_collection_b43.py`, `all_trials_resources_b49.py` |
| 6 | Add prior public phase evidence | `drug_level_candidates.py`, `prior_phase_public_b52.py` |
| 7 | Run fixed resource/prior comparisons | `prior_phase_models_b53.py` |
| 8 | Render reviewed views | `checkpoint_report_b37.py`, `phase_auc_report_b44.py`, `resource_report_b43.py` |

`audit_jai_parity.py` is included because cohort building imports it.
Four of the five existing files in `tests/` are frozen inputs to the model gates;
they are copies, **not new tests**. The four files in `harness/` support the
safety gate and hash-bound source checks. No B35, B54, or B55 experimental code
is in this set.

## Inputs and execution

- From the repository root, install Jai's package plus the Leo dependencies:

  ```bash
  python3 -m venv .venv
  .venv/bin/python -m pip install -e . -r requirements.txt -r "leo's code/requirements.txt"
  PYTHONPATH="leo's code/src" .venv/bin/python -m pytest -c "leo's code/pytest.ini" "leo's code/tests" -q
  ```

- Put authorized pinned inputs/caches under `leo's code/data/`. Large data and
  fitted models are **not** distributed in Git.
- The code refers to Jai's unchanged root `src/dtp/` and `sql/` files.
- The Leo test command uses `leo's code/pytest.ini` so it does not depend on
  the inherited root config's archived `phase-by-phase/` test path.
- **Exact replay requires the archive checkout**, its pinned input paths,
  saved manifests, and task-specific approval files. Use the archived command
  and gate for each stage; this preview is a code review package, not a
  self-contained model rerun. A code import does not reproduce a historical run.

See [results](../results/README.md) and [evaluation](../results/EVALUATION.md).
