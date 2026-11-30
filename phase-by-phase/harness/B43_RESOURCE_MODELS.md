# B43 institutional and combined resource model runner

This is a new development-adaptive comparison under the recorded B43 protocol,
not a B35/B40/B41 repair. It does not acquire sources or open the sealed 2024+
holdout. The source/feature builder and an independent source reviewer must
finish before the coordinator starts real fits. No real model run is claimed
by this handoff.

## Fixed comparison

[Runner](../src/phase_by_phase/resource_models_b43.py) authenticates the frozen
B38 baseline proposal, feature rows, original lineage, complete development
predictions, and every inherited design+sponsor model/training-key artifact.
It retains all 112,938 exact NCT/version/date rows, including mixed/missing
phases and missing arms. It reuses the actual inherited RF/HGB baseline
probabilities; it never refits or selects the baseline. All new cells use the
same 20,128 known validation IDs and exact frozen per-fold training keys.

The four rolling years are 2016–19. B33 `fold_rows` enforces strict January 1
training-label availability and validation labels known before 2024. The
unchanged estimators are RF 1,000 trees/minimum leaf 5/seed 42/two jobs and HGB
200 iterations/learning rate .05/15 leaves/minimum leaf 20/L2 1/seed 42/no
early stopping. Median imputation with missing indicators, scaling and
one-hot encoding are fitted only on the training fold. There is no tuning.

Institution coverage-only and coverage+values are separate for strict and
annual-release-policy/revised-vintage branches. A branch with no non-null
resource-value predictors is explicitly non-informative and receives **no new
fits**, including no empty coverage fit. Observed zero remains observed.
The policy branch is opt-in in the external decision. Combined SEC+institution
coverage and values require bindings approving both source families. B40's
separate SEC-only 16-cell comparison is not modified or duplicated.

Every completed cell saves training keys, projected train/validation inputs,
serialized model, probabilities, prediction keys and metrics. Overall and
year/phase/coverage/missingness subgroups include AUC/AP for both classes,
Brier, log loss and calibration. Fixed-seed 200-draw sponsor-cluster paired
pointwise intervals compare each arm against baseline and values against its
coverage control; these are development uncertainty, not adjusted confirmatory
inference. No strict-versus-policy score is used to choose a model.

## Institutional artifact interface and independent gate

The institutional artifact directory must contain a `manifest.json` with:

```json
{
  "code_sha256": "SHA256_OF_LIVE_INSTITUTION_BUILDER",
  "output_sha256": {"institution_wide.parquet": "SHA256"},
  "wide_file": "institution_wide.parquet",
  "feature_groups": {
    "strict_coverage": ["inst_strict_observed"],
    "strict_values": ["inst_strict_value"],
    "policy_coverage": ["inst_policy_observed"],
    "policy_values": ["inst_policy_value"]
  }
}
```

The four numeric column lists are explicit, with coverage/values disjoint and
strict/policy columns separate. Value lists contain *additional* predictors,
not repeated coverage columns. Key/label/design fields cannot be imported as
resource predictors. The wide file must retain the entire exact baseline key
set, without duplicates or extra rows. All output files must be direct local
members, hash bound; the entire original manifest, including acquisition and
source dependencies, is preserved in the model freeze.

The independent reviewer, not the builder, supplies a JSON decision:

```json
{
  "task": "B43",
  "verdict": "PASS_REAL_DATA_CHECKS",
  "independent": true,
  "evaluator": "NAMED_INDEPENDENT_REVIEWER",
  "full_models_approved": true,
  "institution_manifest_sha256": "SHA256",
  "institution_code_sha256": "SHA256",
  "model_code_sha256": "SHA256",
  "permitted_sensitivities": ["annual_release_policy_revised_vintage"]
}
```

Use an empty sensitivity list to prohibit policy fits. Combined fits further
require `combined_models_approved: true`, `sec_source_manifest_sha256`,
`sec_feature_manifest_sha256` and `sec_code_sha256`, all matching the exact
B40 source/feature manifests and live B40 code. Merely supplying a SEC
directory does not authorize its use. Source review must establish timing,
historical vintage, institution identity, boundaries and funding-versus-expense
interpretation; the model runner cannot establish them from numeric values.

The runner writes the immutable freeze (settings, declared/active groups,
source manifests, baseline pins, code hashes, exact approval hash and skipped
branches) before any new fit or scientific score. Each worker rechecks its
freeze, approval and projected-input hashes. Parent processes check the
existing live weekly-quota reader before and during fits, preserve the 7%
reserve, pause at 90% used and terminate workers on reader failure or the
3,600-second task cap. The coordinator must also respect the parent task's
eight-hour total window. Outputs must be a fresh ignored `data/processed/b43_*`
directory; previous runs cannot be overwritten. Workers never access source
outcomes or perform HTTP requests.

## Coordinator commands

From the repository root, after independent gate approval (replace capitalized
arguments with actual existing artifact paths):

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -m phase_by_phase.resource_models_b43 models \
  --institution INSTITUTION_FEATURE_DIRECTORY \
  --approval INDEPENDENT_APPROVAL_JSON \
  --out phase-by-phase/data/processed/b43_institution_models_FRESH_RUN
```

Append `--sec-features SEC_FEATURE_DIRECTORY --sec-sources SEC_SOURCE_DIRECTORY`
for the separately approved combined comparison. The institutional builder
defaults to `src/phase_by_phase/institution_collection_b43.py` relative to the
phase-by-phase project root; an explicit `--institution-code` is available if
the reviewed artifact was produced by another exact code file.

## Executed builder checks

Initial local Python invocation was blocked by sandbox framework access
(`dyld: Library not loaded ... Python`, exit 134); no test/model ran in that
attempt. With the installed framework accessible, the exact command
`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider
phase-by-phase/tests/test_resource_models_b43.py` exited **0: 32 passed in
4.54 seconds**. Both frozen estimators were actually fitted on small synthetic
data, including an entirely missing resource column and a validation-only
category. These are synthetic engineering checks, not source acceptance or
evidence of real predictive improvement. Other checks cover exact keys,
unchanged missing-phase/no-arm retention, temporal label boundaries, zero
versus missing, strict/policy separation, malformed/changed/self approvals,
SEC-specific approval, source hashes, safe artifact members and no overwrite.

Final label-firewall tightening additionally rejects a fold-time `label`
column even when absent from the inherited pre-fold table. The final combined
command `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p
no:cacheprovider phase-by-phase/tests/test_resource_models_b43.py
phase-by-phase/tests/test_broad_completion_finance_b38.py` exited **0: 58 passed
in 5.91 seconds** (33 B43 and 25 inherited B38 checks). The read-only command
`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -c
'from phase_by_phase import resource_models_b43 as r; a=r.authenticate();
print({"authenticated_baseline_files":len(a["baseline"]),
"authenticated_original_files":len(a["original"]["sha256"])})'` exited **0**,
authenticating **32 frozen baseline artifacts and 17 original lineage hashes**.
This hash check does not fit a model or approve newly acquired resources.

The coordinator owns shared state/ledger updates and must record the actual
independent review, final command, exit, fresh output path, checksum and observed
model result. This file does not approve its own source/model gate.
