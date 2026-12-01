# B55 text feature run: Giannis handoff

**Branch:** `leo/giannis-research-archive`

**Status:** code and 112,938-row feature cache built; three attempts stopped at the live usage gate before any model fit. No B55 model score exists.

## What is in Git

- `src/phase_by_phase/extension_b55.py`: fixed, local 32-column text hash plus eight regimen cues; one HGB comparison against the accepted B53 resource baseline.
- `tests/test_extension_b55.py`: focused checks for this adapter.
- `harness/B55_RESOURCE_REGIMEN_INDEPENDENT_EVALUATION.md`: independent prefit review and exact hashes.
- `harness/B55_PREFIT_DECISION.json`: byte-for-byte copy of the independent approval. Place it at the path below before running.

The text representation is **non-neural hashing**, not pretrained embeddings. It requires no embedding API.

## Local data Giannis needs

The repository ignores `phase-by-phase/data/`. A Git pull alone cannot run the model. Obtain the authenticated local artifacts, preserving bytes and relative paths:

- `data/processed/b48_data_full_2026-11-30_v3/`
- `data/processed/b49_resources_full_2026-11-30_v1/`
- `data/processed/b53_reference_all_resource_baseline_models_2026-11-30_v1/`
- `data/processed/b50_b53_numerical_review_2026-11-30_v1/`
- `data/processed/b55_features_regimen_2026-12-01_v2/`
- B11 source artifacts at the path referenced by `all_trials_b48.B11` (the cache check reads its manifest even when using the existing cache).

Copy `harness/B55_PREFIT_DECISION.json` to `data/processed/b55_prefit_full_regimen_resource_2026-12-01_v1/decision.json`. Exact hash checks in the code will reject altered code, tests, cache, approval or baseline artifacts. Do not regenerate an approval merely to satisfy these checks.

## Run

From `phase-by-phase/`, with its requirements installed:

```bash
PYTHONPATH=src ../.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_extension_b55.py
PYTHONPATH=src ../.venv/bin/python -m phase_by_phase.extension_b55 evaluate \
  --features data/processed/b55_features_regimen_2026-12-01_v2 \
  --out data/processed/b55_resource_regimen_text_full_giannis_v1 \
  --approval data/processed/b55_prefit_full_regimen_resource_2026-12-01_v1/decision.json
```

Use an installed Python interpreter if `../.venv/bin/python` differs on Giannis's machine. The new `--out` path must not already exist. If the live supervisor usage check times out, record the error and stop; do not bypass the guard. Keep the final holdout sealed. If the fit finishes, preserve the output directory and request an independent numerical review before calling the result accepted.
