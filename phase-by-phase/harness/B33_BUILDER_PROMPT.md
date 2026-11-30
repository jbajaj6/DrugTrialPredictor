# B33: run broad completion prediction with historical sponsor experience

Read AGENTS.md, structured-trials skill, execution/recovery rules, CURRENT_STATE
and the frozen B33 ledger section. New user priority is completion/progression;
do not spend this task on efficacy labels or rebuild accepted cleaning/harness.

Own new standalone `src/phase_by_phase/completion_sponsor_b33.py` (and bounded
helpers if needed), focused tests and `harness/B33_COMPLETION_SPONSOR.md`.
Do not edit coordinator ledger/README/state, prior code, raw or old outputs.
Inputs and exact pins/cohort/splits/models are in B33 ledger. Authenticate before
rows. Reuse B15 completion-only projection and B12 sponsor/design metadata;
never project significance or access results-child/2024+ outcome values.

Build historically as-of sponsor registration/completed/stopped/workload
features using efficient public-status event deltas and strict-before
availability, self-exclusion, fixed first-public sponsor identity and explicit
missingness. Later status reversals must update counts, not retrospectively
erase old known history. Preserve provenance and test same-day, future change,
self, missing sponsor, no-arm rows and actual fitting. Do not require complete
drug linkage. Follow exact frozen B33 policy; disclose any blocker rather than
silently change scientific semantics.

Run the actual code yourself: pilot, then full supported 2016–19 completion
comparisons, design vs +sponsor on identical NCTs, per-phase and pooled if
feasible. Save dated feature rows, per-trial predictions, trained models if
bounded, all counts/calibration/AUC/AP/Brier/log loss and paired intervals,
experiment table, timings and hashes. No invented 0.80; baseline scores may
be modest. Fixed forest 1000/HGB200, no parameter search; cap threads and memory.
Keep stages resumable with authenticated cache reuse and new output dirs.

Execute focused/full/harness and real checks. Inspect outputs; record exact
commands/exits, failures and ≤3 repairs in handoff. Independent evaluator will
decide acceptance. Additional expenditure $0, no paid/API reasoning inference.
Finish within supervisor bound, checkpoint partial verified stages if time is
short rather than mark incomplete work complete.
