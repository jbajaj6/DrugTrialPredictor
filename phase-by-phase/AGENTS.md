# Phase-by-phase execution contract

Scope: make code, tests, and documentation changes only in this directory. The repository's existing top-level pipeline and raw/processed data are read-only inputs. Do not edit or overwrite an existing raw snapshot or report.

Read `harness/EXECUTION_RULES.md`, `harness/TASK_LEDGER.md`, and `skills/structured-trials/SKILL.md` before implementation. The coordinator owns scope and the ledger; a builder owns bounded code changes; a data auditor inspects source/label provenance; an independent evaluator inspects diffs, runs checks, and reports exact failures. The builder cannot change acceptance criteria.

Read `harness/CURRENT_STATE.md` and `harness/RECOVERY_POLICY.md` before planning or recovery. Resume from verified evidence, preserve unaffected accepted artifacts, and revise only the affected route. Update the compact state at meaningful checkpoints. Engineering fixes may be local; scientific changes require a prospective recorded protocol change, and upstream errors require targeted transitive dependency invalidation. New task IDs do not reset the same approach's three-repair budget.

Current user direction (2026-11-27): prioritize trial completion and clinical phase progression; defer new significance work until strong completion/progression validation. Inexpensive local CPU/Apple-Silicon embeddings or TF-IDF are permitted under a separately recorded experiment, with train-only vocabulary/reduction and historical text provenance; MeMo/memory training, paid inference and LLM extraction are out of scope. Do not rebuild the harness. Keep the final holdout sealed during development. A synthetic pass is not a real-data pass; a real-data audit is not a successful model. Never use a trial's final status, results, enrollment, or stopping reason as its own at-launch features. Earlier-trial results require a trustworthy public availability date no later than the later trial's prediction date.

Use at most three repair rounds per bounded task, and record commands, exit codes, artifacts, and blockers in the ledger. Preserve missing values as unknown; do not convert missing p-values or results to negative outcomes. Do not claim clinical identity verification from exact drug-label matches.

Parallel resource amendment (2026-11-30): B40 owns expanded SEC/complete
development predictions; B41 owns NIH matching and higher-education R&D.
Use separate supervisor databases/caches and the ledger's disjoint file scopes;
only coordinator edits shared state/README. Scope entities and required years
first; cached separate source facts feed bounded DuckDB dated joins. Fiscal
years never substitute for publication availability. Investigate uncertain
name/affiliation matches with evidence, retaining assumed-family sensitivity
separately from verified identity; do not invent matches or double-count
parent/child funding. NIH received awards and university R&D expense are
separate measures. This does not authorize a B35 repair or holdout access.
