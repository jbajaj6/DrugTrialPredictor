# B37 independent presentation evaluation — 2026-11-27

**Verdict: PASS_PRESENTATION_CHECKS.** This is a deterministic reporting audit of previously accepted development aggregates, not a new model, final-holdout evaluation, or clinical-readiness finding. I made no changes to model code, source data, or builder outputs.

## Checks performed

- Reviewed [renderer](../src/phase_by_phase/checkpoint_report_b37.py), [focused tests](../tests/test_checkpoint_report_b37.py), [v2 report](../data/processed/b37_report_2026-11-27_v2/report.json), its manifest and two published figures. The renderer reads only authenticated B33/B34 aggregate JSON; there is no model fit or trial-row read path.
- `../.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_checkpoint_report_b37.py` from `phase-by-phase/`: **exit 0; 3 passed in 0.37s**.
- An independent in-memory audit authenticated the B33 and B34 manifest hashes and aggregate-content hashes, then reselected every pair from those aggregates: **11/11 exact comparisons** (8 completion phase × model pairs; 3 progression cohorts), with one row per before/after group and identical support counts within each pair. All v2 output hashes matched its manifest, and both published PNG files were byte-identical to the v2 output. Audit **exit 0**.
- Visually inspected [completion figure](../visualizations/completion-checkpoint.png) and [progression figure](../visualizations/progression-checkpoint.png). The v2 completion title is no longer clipped. Phase/cohort labels, sample counts, point markers, legends, direction of AUC/Brier, numeric progression labels and the 0.80 aspiration line are readable. The figures clearly say AUC is not accuracy and same-name progression is a registry surrogate, not verified drug advancement.

## Interpretation and remaining limits

The completion figure compares **matched development-validation populations** for design versus design plus sponsor history; its AUC and Brier values are not percentages of correct predictions. The progression figure compares HGB200 design versus design plus earlier same-name registrations; the cleaner and connected-component sensitivities show lower history AUC than design alone. These are already accepted aggregate estimates, not new performance claims. The report appropriately states the missing final holdout, observed-label selection, and unverified name/program identity limits. The original v1 title clipping was fixed in the v2 layout-only repair; no scientific data or model settings were changed by this audit.
