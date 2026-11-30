# Repository organization report

Date: 2026-11-30  
Scope: documentation and navigation only

## Goal

Make the `leo/giannis` project understandable to a grader without changing any
model, feature, label, test, data file, experiment outcome, or functional path.
The main repository's separation of code, tests, data, and reporting was used as
the structural guide.

## Before

- The top-level README was a detailed 2,000-line research record with the newest
  results first, but no short reading path for a new reviewer.
- The separate status and results documents still accurately described the
  November 19 pipeline, yet could be mistaken for the latest project state.
- Source, tests, data, evidence, and visualizations were already separated, but
  their relationships were not summarized in one place.
- Exact harness paths and experiment-number links made physical file moves risky.

## Organization changes

- Added `START_HERE.md` as the concise grader-facing overview.
- Added `REPOSITORY_MAP.md` to explain directories, module roles, and the harness.
- Added `REPRODUCING.md` with tiered validation and experiment replay guidance.
- Added a navigation block to the detailed `README.md` instead of rewriting its
  scientific history.
- Added historical-snapshot notices to `STATUS.md` and `RESULTS.md`.
- Added ORG1 scope, acceptance criteria, and evidence to the task ledger.

## Intentionally unchanged

- No Python source or test was edited by ORG1.
- No source, test, data, harness, or visualization file was moved or renamed.
- No raw or processed dataset was added to Git.
- No scientific result, accepted metric, label, feature, repair cap, or final
  holdout rule was changed.
- Existing modified and untracked research work in the copy was preserved.

## Verification

Pre-edit baseline:

- Full suite: **760 passed, 2 failed, 5 warnings**. The two failures are the
  pre-existing blocked B35 helper-name collision.
- Harness: **PASS**.

Post-edit verification:

- Full suite: **760 passed, the same 2 B35 failures, 5 warnings** in 73.83 seconds.
- Harness: **PASS**.
- Relative Markdown file links: **322 checked, 0 missing**.
- Git whitespace validation: **PASS**.
- Independent organization review: the structure, reading order, result limits,
  snapshot notices, and unchanged-path decision passed. Its five documentation
  corrections were applied: real module names, exact test working directory,
  non-premature version-control wording, completed verification evidence, and
  dated test-count wording. Fresh-clone environment setup was also added, with
  the observed DuckDB version made explicit because the legacy requirements file
  does not declare that imported dependency.

The final commit, push, and branch-synchronization evidence will be added after
those operations complete.
