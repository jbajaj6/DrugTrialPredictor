# Reproducing and validating the project

Use the smallest validation level that answers your question. The full raw
historical dataset and trained outputs are intentionally not committed to Git.

## 1. Environment

For a fresh clone, create the repository-level virtual environment from the
repository root, install the extension's declared dependencies, and then enter
the extension directory:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r phase-by-phase/requirements.txt
.venv/bin/python -m pip install duckdb==1.5.5
cd phase-by-phase
```

DuckDB is installed explicitly because the historical modules import it but the
legacy `requirements.txt` does not yet declare it. Version `1.5.5` matches the
observed coordinator environment. An existing prepared checkout can begin with
`cd phase-by-phase`.

The observed coordinator environment is recorded in
[harness/ENVIRONMENT_2026-11-27.json](harness/ENVIRONMENT_2026-11-27.json).
That record improves traceability but is not a complete bit-for-bit lockfile.

## 2. Fast structural validation

```bash
PYTHONDONTWRITEBYTECODE=1 ../.venv/bin/python harness/check.py
```

This checks the required harness, skill, dependency, source, and test files and
reports their hashes.

## 3. Full automated test suite

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m pytest -q -p no:cacheprovider tests
```

At the start of the organization-only task on 2026-11-30, the exact baseline
was **760 passed, 2 failed, 5 warnings**. Both failures are the already documented
B35 `checkpoint_audit` helper-name collision. The cleanup does not repair code,
change tests, or treat those failures as passes.
Later recorded whole-suite evidence is **978 passed, two known B35 failures**.
The **247-pass focused** B48/B49/B52/B53/recovery suite is separate; it is not
a whole-suite pass. See [current results](results/README.md) and
[past evaluations](evaluations/README.md) for the associated checkpoints.

## 4. Data requirements

The following directories are local and Git-ignored:

- `data/raw/` — source downloads, including the pinned Anamnesis release.
- `data/processed/` — cleaned tables, features, metrics, and trained artifacts.
- `data/runs/` — run-specific intermediate outputs.

The repository can be read and its unit tests can be reviewed without those
large files. Full historical replays require the exact source and output paths
specified by the relevant task handoff in `harness/`.

## 5. Reproducing a particular experiment

Do not infer a command from a module name. Locate the experiment number in
[harness/TASK_LEDGER.md](harness/TASK_LEDGER.md), then use the exact command,
input path, source hash, seed, and output path recorded in its builder handoff
and independent evaluation. This preserves the distinction between:

- a preregistered task,
- a builder's implementation or run,
- an independently accepted result, and
- a blocked or rejected attempt.

Never open the sealed final holdout merely to reproduce a development result.

## 6. Documentation link check

The organization report records the result of a standard-library path check over
relative Markdown file links. Generated local data links can legitimately be
absent from a fresh Git clone; repository documentation and source links must
resolve.

For the current navigation use [results and run order](results/README.md),
[source-code map](src/phase_by_phase/README.md), [SQL index](sql/README.md),
[visualization index](visualizations/README.md), and
[past evaluations](evaluations/README.md). The three standalone presentation
builders live in `visualizations/code/`; they write figures into the existing
`visualizations/` output location and do not fit models.

## 7. Reading results responsibly

Use [START_HERE.md](START_HERE.md) for the current summary and [README.md](README.md)
for detailed experiment history. The dated [STATUS.md](STATUS.md) and
[RESULTS.md](RESULTS.md) describe the earlier November 19 current-record pipeline,
not the newest historical-version development experiments.
