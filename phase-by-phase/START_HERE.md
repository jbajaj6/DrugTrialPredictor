# Start here: Leo/Giannis phase-by-phase project

This folder is the self-contained extension of the original Drug Trial Predictor.
It asks two practical, historically dated questions:

1. Given only information public at a trial's checkpoint, can we rank trials by
   whether their recorded status later shows completion or stopping?
2. Given a recorded intervention name and phase, can we rank whether a later
   same-name trial appears in the next phase?

The project also audits whether structured results can support separate
significance-style evidence questions. Those audits are not claims of clinical
efficacy, regulatory approval, or verified drug-program success.

## Recommended reading order

1. **This page** — scope, workflow, current result, and current blockers.
2. [Results and run order](results/README.md) — accepted results, run families,
   and unfinished work.
3. [Repository map](REPOSITORY_MAP.md) — where code, SQL, figures, and evidence live.
4. [Reproduction guide](REPRODUCING.md) — the shortest path to validate the work.
5. [Detailed research record](README.md) — executed experiments and methods in
   reverse chronological order.
6. [Task ledger](harness/TASK_LEDGER.md) — preregistration, acceptance criteria,
   exact commands, and independent evaluation evidence.
7. [Historical data decisions](HISTORICAL_DATA_DECISIONS.md) and the
   [cleaned-data schema](HISTORICAL_CLEANED_SCHEMA.md) — provenance and field rules.

The dated [November 19 status](STATUS.md) and [November 19 results](RESULTS.md)
are preserved snapshots of the earlier current-record pipeline. They are useful
history, but they are not the latest project summary.

## Project flow

```text
Pinned historical registry versions
        ↓
Exact first-public records and provenance-preserving cleaning
        ↓
Checkpoint-safe trial design and strictly earlier history features
        ↓
Dated development splits with train-only preprocessing
        ↓
Completion and later-registration prediction experiments
        ↓
Independent metric reconstruction, timing checks, and audit reports
```

Future outcome fields are labels only. They never become checkpoint features.
Missing data remains unknown rather than being silently converted to failure.
The 2024+ final outcome holdout remains sealed.

## Current result and status

| Area | Latest verified state | Detail |
| --- | --- | --- |
| Fixed pooled development sweep | 432 model cells independently accepted across core, earlier-evidence, resources-only, and combined inputs | [Results and run order](results/README.md) |
| B35 operations/text | Blocked under its existing repair budget | [B35 evaluation](harness/B35_INDEPENDENT_EVALUATION.md) |
| Final outcome holdout | Sealed | [Execution rules](harness/EXECUTION_RULES.md) |

## Earlier independently checked results

These are development-set findings, not final-holdout performance:

| Question | Comparison | Observed development result | Main limitation |
| --- | --- | --- | --- |
| Trial completion/stopping | Random forest, design-only vs. design plus dated sponsor history | Pooled ROC-AUC **0.651 to 0.666** on 12,326 labeled 2016–2019 validation trials | Brier score worsened from **0.1637 to 0.1641**; 8,094 other validation trials had unknown labels. |
| Later same-name next-phase registration | Histogram gradient boosting, design-only vs. earlier registration history | Broad pooled ROC-AUC **0.675 to 0.689** on 4,750 validation name/phase indices | Stricter connected-component sensitivity fell from **0.637 to 0.629**; names are not verified drug programs. |
| Free historical finance source | Filing-date-safe SEC Company Facts staging | 4,127 direct-name candidates; 2,636 had eligible cash data | Source feasibility only; no accepted performance improvement, and issuer cash is not a trial budget. |

The earlier phase-specific comparisons in this table did not reach the
aspirational 0.80 AUC threshold. The later three-year pure-phase completion
analysis is a **different target and cohort** and has AUC above 0.80; see the
[current results table](results/README.md#current-verified-checkpoint).
The earlier evaluated outputs and limitations are in the
[B33 completion evaluation](harness/B33_INDEPENDENT_EVALUATION.md),
[B34 progression evaluation](harness/B34_INDEPENDENT_EVALUATION.md), and
[B36 finance evaluation](harness/B36_INDEPENDENT_EVALUATION.md).

## Current project state

- The primary historical source is the pinned Anamnesis ClinicalTrials.gov
  version-history release identified in the detailed README.
- The accepted completion and progression comparisons are development-adaptive.
  The final holdout has not been opened.
- The B35 operations/text experiment remains blocked after its bounded repair
  rounds. The last recorded whole-suite run had **978 passing tests and two
  known B35 failures**; the later **247-pass focused suite** is a different
  check, not a new full-suite pass. See [past evaluations](evaluations/README.md).
- The two B55 paths are blocked before fit. Their status is not a model result.
- Raw and processed datasets are local and Git-ignored. Code, tests, schemas,
  task evidence, and small visualizations are repository deliverables.

## Quick validation

From `phase-by-phase/`:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m pytest -q -p no:cacheprovider tests
PYTHONDONTWRITEBYTECODE=1 ../.venv/bin/python harness/check.py
```

See [REPRODUCING.md](REPRODUCING.md) before running any large data or model job.

## Interpretation boundary

ROC-AUC measures ranking within the observed validation population. It is not
accuracy, a success probability, proof of treatment efficacy, or evidence that
the model should allocate clinical resources. Every reported model comparison
must be read with its calibration, coverage, uncertainty, chronology, and label
limitations.
