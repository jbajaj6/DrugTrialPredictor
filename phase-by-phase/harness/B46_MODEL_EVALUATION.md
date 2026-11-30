# B46 independent postfit numerical evaluation

Status: **SEC postfit numerical replay PASS_REAL_DATA_CHECKS**, only within the
B46 retrospective/current-identity, partial-coverage scope below. Combined
replay is pending its completed-run notification; no combined numerical
acceptance or final combined postfit decision has been issued.

Evaluator: `institution_model_evaluator_b43`, independent of production runner,
source and B46 execution-approval authors. The scope is **user-authorized
retrospective/current-company identity, partial-coverage numerical execution**,
not strict original-asof or leakage-free historical validation. The original
strict no-fit decision remains unchanged and false. B46 is an explicit new
scientific sensitivity, not a source/identity repair or new B40 repair budget.

Read the prospective [B46 ledger](TASK_LEDGER.md),
[independent prefit gate](B46_CURRENT_IDENTITY_EVALUATION.md), actual unchanged
B40/B43 evaluators/workers/allowlists, both fresh approvals and the existing
structured-trials, execution and recovery instructions.

## Preparation

Repository-root command:

```text
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python phase-by-phase/data/processed/b46_model_review_2026-11-30_v1/audit.py prepare
```

Exit0. This projected only development metadata and existing design/sponsor/
resource predictors, not labels/outcomes, and did not open either new model
output. The exact combined metadata/predictor join retained112,938unique NCTs
with unchanged baseline columns, declared numeric resource columns, zero strict
institutional observations and `sec_mapped` retained as explicitly authorized.

The source/code/decision hashes match the prefit gate:

| Object | SHA-256 |
| --- | --- |
| B40 code | `504b94c3ad46b24e93d53c8fe0c41fe29070a21c56c0fa1adb063576f2fea928` |
| B43 code | `151fbf496c95baa160003152837451d3f29fe106f9f20d5967fe48b4065e931b` |
| Institution adapter | `785086d7ee8d01cb544b3cf01837b6ef2c952a33088d7b0df6d0d0fc98d72ab7` |
| SEC sources | `cabcf2b9cd5a38ec44b7403f4034739725e449d32defb6e37a946d377d7d53c6` |
| SEC features | `62d0981e4a94336bcf8478c02a3400a5dfdf7077167dd4025d8a718a7191e11c` |
| Institution features | `2107ca7c2e45f1602fc36b9dd39b532e0cb44a682dfb8ff871a94b6a522cd197` |
| Original strict rejection, unchanged | `b93973e8153e2ce717fbd370629b4ba0dc72c1f3ff9a123e12c9e1e7d1f6a9cb` |
| B46 SEC execution approval | `97c6beaf5d00a4643a62243fa53b806f295f58c78bf0b06b14191a195a356424` |
| B46 combined execution approval | `dba2dfbb58a177273a5ff6ca25f229b3614dc4b01e0619107848aa84798f3694` |
| Prospective B46 section | `f7ce641c227782a9ffdb1e8463985c3bcb6a6d02479b766c365e5e3660d46b5c` |

The new decisions are embedded B46 retrospective qualifiers accepted by the
unchanged legacy B40/B43 APIs. They retain `strict_original_asof_approved=false`,
`retrospective_only=true`, `source_complete=false`, acquisition and identity
review completeness false, prior development exposure and no holdout/tuning.
The runners' legacy policy experiment strings are not a historical-validity
claim and do not replace the embedded B46 qualifier.

The preparation reauthenticated source/feature output hashes and original
baseline lineage. It reuses the accepted source engineering replays bound by
these same hashes, rather than duplicating raw acquisition or asserting that
the unresolved temporal identity finding was repaired. Existing independent
prefit tests passed65; this postfit reviewer has not introduced new fits.

Independent non-fitting focused command:

```text
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -m pytest -q -p no:cacheprovider phase-by-phase/tests/test_sec_expansion_b40.py phase-by-phase/tests/test_resource_models_b43.py -k 'not actual_fixed_fit_train_only_and_forbidden_counterfactual and not actual_fixed_model_fit_train_only_numeric_missing_and_unknown_category'
```

Exit0: **61 passed, four estimator-fit cases deliberately deselected in4.33s**.
The exclusions honor this postfit review's no-fitting scope; they do not conceal
a test failure. Network-related fixtures use mocks, not actual HTTP. No B35
test is changed, skipped by a whole-suite claim, or repaired.

Independent audit implementation and fresh evidence are under
[b46_model_review_2026-11-30_v1](../data/processed/b46_model_review_2026-11-30_v1/).
The replay reuses the prior independently written metric/fold/preprocessing
checks only after authenticating their exact script SHA-256
`3a3bf653a33a24ee39b8dd6fbacf867e11eaf7454743ef320c0ef57d68301372`.

## SEC completed-run replay

The coordinator notified this evaluator only after wrapper exit0 and complete
manifest verification. Model-run duration is394.55079170898534s. Only then was
the new SEC output opened. Independent command:

```text
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python phase-by-phase/data/processed/b46_model_review_2026-11-30_v1/audit.py sec
```

Exit0 in61.59s: all16actual saved models reproduced their probabilities,
maximum absolute inference difference3.3306690738754696e-16. The audit checked
776hash bindings, all540saved subgroup records (including phase/year), all180
paired differences, and four independently reconstructed aggregate200-draw
AUC/Brier interval spotchecks. Full evidence:
[sec_evidence.json](../data/processed/b46_model_review_2026-11-30_v1/sec_evidence.json).

| SEC object | SHA-256 |
| --- | --- |
| Complete run manifest | `a89be19252e323bc2c2a337b5e5e080bbbe75dbf3f219387af136aebf955484e` |
| Freeze | `b8af1e27328726c4de6e639500f3b6a2032941f201f87e681fd4c14dbf19bf24` |
| Independent replay script | `9825b6ac3500eefa0e3ba1f5be07ea6e7de9ba16b1a1590f78c7a7285aa689d6` |
| Independent SEC evidence | `880b1662e0c281a6edcbfb5d9c3674f413816fe6dcf124b7f3fa53249a3ed34e` |

Verified exact112,938inputs and unchanged inherited design/sponsor/label
columns; all2016–19training and validation keys/labels independently reproduce
the frozen B38 folds, including unknown labels and strict training-label
availability. Every model/group has the same20,128unique known validation NCTs
(15,749completed,4,379stopped); inherited baseline probabilities are unchanged.
Training projections are exact declared predictors plus label; validation
projections omit label. No NCT/date/CIK/mapping-state/outcome/evaluation metadata
is selected as a predictor; `sec_mapped` is intentionally retained by B46.

Each saved model has the frozen RF1000/minleaf5/seed42/twojobs/`sqrt` sampling
or HGB200/lr.05/leaves15/minleaf20/L2=1/seed42/noearlystopping settings.
Training-only medians, all-missing handling, missing indicators, scaling
means/variances and categorical levels reproduce manually from training data.
All saved cell and aggregate AUC/AP for both classes, Brier, logloss and ten
calibration bins reproduce independently. No model training occurred in this
review. The unchanged B40 worker does not implement B43's repeated worker-side
freeze recheck; this audit authenticates its actual completed inputs, code,
freeze, fitted state and outputs rather than claiming that stronger mechanism.

| Model | Inputs added to design+sponsor | AUC | Completion AP | Stopping AP | Brier | Log loss |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| RF | None, inherited baseline | .669743 | .872721 | .337346 | .163627 | .501065 |
| RF | SEC coverage | .669202 | .872392 | .336857 | .163882 | .501722 |
| RF | SEC coverage+values | .668940 | .872646 | .336369 | .163288 | .500402 |
| HGB | None, inherited baseline | .671986 | .874592 | .337875 | .163514 | .500658 |
| HGB | SEC coverage | .672211 | .874948 | .337771 | .163565 | .500780 |
| HGB | SEC coverage+values | .670770 | .874542 | .337099 | .163351 | .500269 |

Values-minus-coverage AUC deltas are−.000261for RF (pointwise95%interval
−.001679to+.001201) and−.001441for HGB (−.003176to+.000168). Thus this sensitivity
does not establish a ranking gain. Brier deltas are−.000594for RF
(−.000931to−.000219) and−.000214for HGB (−.000540to+.000132). Intervals use
4,859first-public sponsor-name clusters, missing-name singleton trials and200
valid paired draws, not verified drug clusters or multiplicity-adjusted tests.
All35saved quota observations are below90%used (maximum17%); the model run is
under its3600s cap. No additional expenditure, tuning or holdout use is claimed.

## Combined attempt history — not an accepted result

After the completed SEC replay, the coordinator reported that combined v1
exited1 after three completed cells because `old.monitor_usage` received an
AppServer rate-limit-request failure. The coordinator verified no owned model
process remained; a fresh monitor read succeeded at18%used. The monitor was
not disabled or bypassed. This is a monitoring/execution failure, not a poor
score, source repair, or permission to relax criteria.

The incomplete combined v1 output is preserved and has not been opened as an
accepted score artifact by this evaluator. A fresh independently bound retry
approval and fresh output are required; no accepted SEC cell needs rerunning.
The SEC replay script and evidence remain immutable. Any retry-specific
combined audit will use a fresh review-script version and record its exact
approval, output, code and script hashes. Final combined numerical acceptance
remains pending a completed retry and independent replay.

Retry1 preparation subsequently passed, exit0, under the unchanged prospective
B46 section. The independent retry-only approval is
[combined_retry1_approval.json](../data/processed/b46_current_identity_approval_2026-11-30_v1/combined_retry1_approval.json),
SHA-256 `4ad7f17a8adb19df541b9ee48d8523021f27af44b686b7cddd624a6d35025646`.
Its permitted output is the fresh combined v2 directory. The separate
[retry review script](../data/processed/b46_model_review_2026-11-30_v2/audit.py)
was derived through a reviewed diff: only approval/output routing and reuse of
the completed immutable SEC evidence changed; numerical criteria are identical.
Its `prepare` stage again opened no new model output or outcome columns. This
is preparation, not acceptance of the running retry or its scores.

## Required interpretation limits

- All13known pre2021 BioSplice mapping counterexamples remain under the
  explicit retrospective amendment. Original historical company identity and
  legal/CIK continuity are not proved by current-directory matching.
- 15,290candidate metadata remain unattempted and nine strict-schema sources
  remain unknown. Source coverage is partial, not complete or maximal.
  Filing/period/unit guards for accepted financial values are unchanged;
  retrospective identity does not authorize future financial values or target
  designs/results as predictors.
- Institution features are annual-policy/revised-vintage sensitivity only.
  Strict original vintage is unproved; NIH2007/2016 remain excluded, and NSF
  has zero observed spending values in every training fold. No learned NSF
  effect or trial-budget/causal-funding conclusion follows.
- The combined runner necessarily repeats16accepted institution-only cells.
  They must match their prior deterministic inputs/probabilities within bounded
  floating tolerance and are not independent scientific replications or new
  discovery evidence. Do not choose whichever repeated score looks better.
- All scores remain development-adaptive; no pristine preregistration,
  multiplicity-adjusted confirmation, clinical efficacy, prospective deployment
  validity or final-holdout result is claimed.

No supervisor acceptance is changed by this report. The coordinator owns shared
state and acceptance after completed artifacts pass the independent replay.
