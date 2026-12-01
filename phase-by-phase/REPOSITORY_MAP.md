# Repository map

The project keeps source code, data, results, SQL-query guidance, figures, and
past evaluations in distinct navigable areas. Accepted source/output paths
remain in place because saved manifests and reviews refer to exact files.

```text
phase-by-phase/
├── START_HERE.md              grader-facing overview and reading order
├── README.md                  detailed reverse-chronological research record
├── results/README.md          current metrics, run order, unfinished work
├── sql/README.md              DuckDB query locations (embedded in Python)
├── evaluations/README.md      index to past checks and independent reviews
├── REPRODUCING.md             validation and reproduction commands
├── ORGANIZATION_REPORT.md     what this cleanup changed and preserved
├── STATUS.md / RESULTS.md     preserved November 19 pipeline snapshots
├── *_SCHEMA.md                historical input and output contracts
├── src/phase_by_phase/        implementation modules and source-code map
├── tests/                     unit, integration, chronology, and leakage tests
├── harness/                   task ledger, protocols, audits, and evaluations
├── skills/structured-trials/  local scientific execution rules
├── visualizations/            figure index, code/, rendered figures and pages
└── data/                      local raw/processed/run outputs; Git-ignored
```

## Where to look by question

| Question | Best starting point |
| --- | --- |
| What is the project trying to predict? | [START_HERE.md](START_HERE.md) |
| What has actually been demonstrated? | [results/README.md](results/README.md) |
| In what order did the runs occur? | [results/README.md](results/README.md#run-order-and-where-to-find-it) |
| Where is the implementation? | [source-code map](src/phase_by_phase/README.md) |
| Where are the SQL queries? | [SQL index](sql/README.md) |
| Which code creates each figure? | [visualization index](visualizations/README.md) |
| Where are past test and model reviews? | [evaluation index](evaluations/README.md) |
| How was historical leakage controlled? | [HISTORICAL_DATA_DECISIONS.md](HISTORICAL_DATA_DECISIONS.md) |
| What do cleaned fields mean? | [HISTORICAL_CLEANED_SCHEMA.md](HISTORICAL_CLEANED_SCHEMA.md) |
| What do structured result fields mean? | [HISTORICAL_RESULTS_SCHEMA.md](HISTORICAL_RESULTS_SCHEMA.md) |
| Which task was preregistered and independently checked? | [harness/TASK_LEDGER.md](harness/TASK_LEDGER.md) |
| How do I verify the checkout? | [REPRODUCING.md](REPRODUCING.md) |
| What changed during repository cleanup? | [ORGANIZATION_REPORT.md](ORGANIZATION_REPORT.md) |

## Source-code guide

The modules remain flat under `src/phase_by_phase/` because imports,
reproduction commands, saved manifests, and audit reports already reference
those paths. The [module-by-role table](src/phase_by_phase/README.md) is the
shortest route to the relevant code. Main roles are:

- **Acquisition and provenance:** `acquire.py`, `download.py`, `fetch_details.py`,
  and `historical_source_manifest.py`.
- **Cleaning and staging:** `clean.py`, `organize.py`, `historical_adapter.py`,
  `historical_results_adapter.py`, `historical_design_summary.py`, and
  schema/audit helpers.
- **Completion and progression:** general modeling modules plus bounded `bNN`
  experiment modules such as `completion_sponsor_b33.py`,
  `registry_progression_b34.py`, and `broad_completion_finance_b38.py`.
- **Structured evidence audits:** result cleaning, grading, linkage, endpoint,
  and coverage modules. These are evidence-quality checks, not efficacy models.
- **Reporting:** evaluation, report, and checkpoint-figure modules.

Many implementation modules have a corresponding or related file in `tests/`.
The `bNN` suffix links bounded experiments to similarly numbered documents in
`harness/` and entries in the task ledger.

## Harness and evidence guide

The harness is the project's audit trail:

- `EXECUTION_RULES.md` defines task assignment and evaluation rules.
- `TASK_LEDGER.md` records prospective scope, acceptance criteria, commands,
  outcomes, and repair rounds.
- `CURRENT_STATE.md` records the recoverable execution checkpoint.
- `RECOVERY_POLICY.md` prevents unbounded repair loops.
- `B*_BUILDER_PROMPT.md`, `B*.md`, and `B*_INDEPENDENT_EVALUATION.md` connect a
  task request to its implementation handoff and independent review.

For a shorter route through past checks, use the
[evaluation index](evaluations/README.md). Current metrics and run order are in
[results](results/README.md).

## Why accepted files were not moved

Moving source, tests, data, or harness reports would add grading risk without
changing the science. Existing manifests and documentation contain exact paths;
tests import the current package layout; and the experiment identifiers connect
files across the repository. The organization layer therefore clarifies the
flow while preserving every accepted functional path. Three previously
untracked visualization builders were grouped under `visualizations/code/`;
they still write their existing output filenames in `visualizations/`.
