# B43 institutional actual-model independent evaluation — 2026-11-30

Verdict: **PASS_REAL_DATA_CHECKS for numerical execution of the exact approved
institution-only annual-policy/revised-vintage development experiment.** This
is not approval of strict original-vintage, SEC, combined, learned NSF-spending,
or universally leakage-free historical prediction claims. The coordinator's
parallel investigation of inherited historical sponsor-name provenance remains
an unresolved upstream qualification; this numerical pass does not resolve it.

Reviewer: `institution_model_evaluator_b43`, independent of the runner/source
authors and prefit source approval. No source/runner/test/criteria changes,
new model training, HTTP, paid request, B35 repair, or sealed 2024+ outcome
projection occurred. Shared state and supervisor acceptance remain the
coordinator's responsibility; this report does not self-accept a supervisor task.

## Frozen run and evidence

Reviewed the local execution contract, structured-trials skill, execution and
recovery policies, current state, prospective ledger protocol, actual runner
and inherited fold/metric/model code, source/feature handoffs and independent
source gate. Reused that accepted source gate only after authenticating its
decision, audit script, code, feature/fact manifests and bytes.

Model artifacts: [institution run](../data/processed/b43_institution_models_2026-11-30_v1/).
Independent replay: [audit.py](../data/processed/b43_model_review_2026-11-30_v1/audit.py).
Complete results and 342 checked hashes: [evidence.json](../data/processed/b43_model_review_2026-11-30_v1/evidence.json).

| Object | SHA-256 |
| --- | --- |
| Runner code | `151fbf496c95baa160003152837451d3f29fe106f9f20d5967fe48b4065e931b` |
| Institution code | `785086d7ee8d01cb544b3cf01837b6ef2c952a33088d7b0df6d0d0fc98d72ab7` |
| Source facts manifest | `13480b3772aa8291d4467073d44af068114e82d6cebbf8118c5faac203e0e732` |
| Institution features manifest | `2107ca7c2e45f1602fc36b9dd39b532e0cb44a682dfb8ff871a94b6a522cd197` |
| Independent source approval | `ee11b1d137e4c6d888841c9a14dbcb97a5d407c7923c8046a096366596abaecd` |
| Model run manifest | `2ad34318707def58e0a8aeb6ed204c4682b260761506722833da2e952f000ce2` |
| Model freeze | `878d29fec6e39493b985fc2366480ef190e70caeed2018b348d5ea0d18c07b3a` |
| Pooled predictions | `904b39c696cc8056d7fee2ed5f03c1321eb4c0e7ac5a4ef8b2bc5145d6945fb6` |
| Aggregate metrics | `30870755774442fab04a52c77585e397fda92a24591c397fd10bfeb7a4526d21` |
| Subgroups | `c97eee6105bde1aec29e24e0c05e8bda80e682fa574310b0a99cf57cde416c84` |
| Paired intervals | `7640bfe5781a175f5331626f9304b11155009da61371415b55df6d3ec428ca5f` |
| Independent replay script | `3a3bf653a33a24ee39b8dd6fbacf867e11eaf7454743ef320c0ef57d68301372` |
| Independent replay evidence | `00d21ddf0babe15165f805ea6ce07a8f83203d5ddb287ba629fc17261e2067d7` |

## Executed checks

From the repository root, using authorized project-Python framework access:

```text
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -m pytest -q -p no:cacheprovider phase-by-phase/tests/test_resource_models_b43.py phase-by-phase/tests/test_institution_collection_b43.py phase-by-phase/tests/test_broad_completion_finance_b38.py
```

Exit **0: 67 passed in 8.15 seconds**. These include synthetic estimator fits;
the independent actual-data audit below performs inference only, not training.
The earlier coordinator whole suite remains 895 passed/two known B35 failures;
this reviewer did not repair, skip, rerun, or reclassify those failures.

```text
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python phase-by-phase/data/processed/b43_model_review_2026-11-30_v1/audit.py
```

Final exit **0 in 38.53 seconds**. Two earlier executions of that reviewer
script exited1 on reviewer assumptions only: (1) sklearn's default `np.nan`
imputation sentinel preserves Python `None` as a categorical level, rather
than replacing all pandas-missing values; (2) cell prediction column insertion
order differs from pooled concatenation order. The review script was corrected
to reproduce the sentinel semantics and require identical column sets with
aligned order. No product code, source, artifact or acceptance criterion changed.

An additional bounded read-only project-Python completeness/hash inspection
exited0: the root manifest enumerates exactly all **176** output files, with
exactly **16** cell directories, all institution-policy cells, and no strict or
combined cell directories. Each cell's own manifest and root bindings match.

The replay independently verified:

- Frozen code, policy, approval and all baseline lineage pins; source assembly,
  parent and feature outputs; 51 cached raw-body hashes/sizes and the recorded
  raw metadata hashes. Source approval is a named hash-bound local decision,
  not a public-key digital signature.
- Exact key/order equality for all **112,938** inherited NCT/version/date rows;
  no phase or missing-arm exclusion. The wide input contains only exact keys
  and declared numeric resource features. Strict coverage is zero and strict
  values are missing: its sole skipped status is non-informative/not-estimable.
- Independent reconstruction of the 2016–19 calendar folds and availability
  mask, retaining unknown labels. Training keys/labels exactly match each
  original B38 RF/HGB comparator. Baseline probabilities equal the original
  saved B38 probabilities, with no baseline refit. Every one of six pooled
  comparison groups contains the same **20,128 unique known-label NCTs**.
- All 16 cell feature projections exactly equal their source-fold projections;
  validation projections contain no label. No label/date/ID/source-identity/
  evaluation metadata field is a model predictor. Saved fitted preprocessing
  statistics, missing indicators, scaling means/variances and categories match
  training-only calculations, including all-missing resource columns.
- RF has 1,000 fitted trees, minimum leaf5, seed42, `sqrt` feature sampling,
  no class weighting and two jobs. HGB has 200 fitted iterations, learning
  rate.05, 15 leaves, minimum leaf20, L2=1, seed42 and no early stopping.
  No tuning or holdout route is present in the inspected executed path.
- Actual serialized-model `predict_proba` replay for every cell matches saved
  probabilities with maximum absolute difference **2.220446049250313e-16**.
  Saved arrays, local prediction files and pooled probabilities agree.
- Independent AUC/AP for completion and stopping, Brier, log loss and all ten
  calibration bins match all cell/aggregate metrics. All **534** saved subgroup
  records, including phase, year-by-phase, coverage and missingness, reproduce.
- All **180** saved paired metric differences reproduce on exact matched
  NCTs/labels. Independent complete fixed-seed 200-draw sponsor-cluster replay
  reproduces the four aggregate values-minus-coverage AUC/Brier interval
  spotchecks (RF and HGB), with 4,859 clusters and 200 valid draws each.

Run manifest duration is **327.961556 seconds**; coordinator reported launch
exit0. The saved 33 quota observations have maximum 9% used, below the 90%
conservative cutoff. This audit neither retrained nor extended that model run.

## Recomputed development results

All rows below use 20,128 matched known validation labels: 15,749 completed,
4,379 stopped. AUC shown is completion AUC; stopping AUC is equal to numerical
precision. Detailed stopping AP and calibration remain in the bound evidence.

| Model | Predictors added to design+sponsor | AUC | AP completion | AP stopping | Brier | Log loss |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| RF | None, inherited baseline | .669743 | .872721 | .337346 | .163627 | .501065 |
| RF | Institution policy coverage | .668856 | .872175 | .336837 | .163840 | .501684 |
| RF | Institution policy coverage+values | .669887 | .872434 | .338551 | .163095 | .500054 |
| HGB | None, inherited baseline | .671986 | .874592 | .337875 | .163514 | .500658 |
| HGB | Institution policy coverage | .672379 | .874799 | .338199 | .163585 | .500901 |
| HGB | Institution policy coverage+values | .672367 | .874727 | .337961 | .163479 | .500662 |

Values-minus-coverage RF AUC delta is +.001031 (pointwise95% interval
−.001118 to +.002626); HGB delta is −.000012 (−.001888 to +.001386).
Neither demonstrates a clear ranking gain. RF Brier improves by .000744
(delta −.000744, interval −.001204 to −.000314); HGB Brier delta is −.000106
(−.000416 to +.000222). These are development-adaptive, pointwise sponsor-name
cluster intervals, not multiplicity-adjusted confirmatory or drug-cluster
inference. No model reaches the .80 AUC aspiration, and no selection was made.

## Source and interpretation boundaries

| Fold | Known training | Unknown training | Known validation | Unknown validation | NIH-observed known training | NSF-observed known training | NSF-observed known validation |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2016 | 32,041 | 45,757 | 5,588 | 3,043 | 4,930 | 0 | 0 |
| 2017 | 36,971 | 49,458 | 5,410 | 3,244 | 5,897 | 0 | 0 |
| 2018 | 42,972 | 52,111 | 4,885 | 4,029 | 7,138 | 0 | 0 |
| 2019 | 48,795 | 55,202 | 4,245 | 4,696 | 8,205 | 0 | 267 |

The accepted source gate contains 100,243 facts and 18,795 policy-observed target
rows (NIH18,731; NSF all-R&D534; overlapping coverage is not additive). NSF's
534 all-label rows occur only in 2019 validation, including 267 known labels;
there is **no observed NSF value in any training fold**. A learned NSF spending
effect or separate validated university-spending model cannot be claimed. The
comparison is principally a NIH resource sensitivity; adding constant/missing
columns is not proof of learning their real-world values.

NIH2007/2016 remain excluded by the source gate; its 14 accepted NIH years are
not complete 16-year coverage. Eligible older facts may carry forward. NIH
received funding in USD, award counts, and NSF R&D expense in USDthousands are
separate quantities, not trial budgets or causal funding effects. University,
campus, hospital and teaching affiliations are not inferred as one institution;
unmatched/ambiguous sponsors stay unknown.

Current historical source revisions and older annual-release-policy assumptions
remain explicit. Strict original-vintage proof is absent. Saved interval
precision and execution reproducibility do not make these original-as-of data.

Separately, the coordinator notified this evaluator of an ongoing provenance
investigation: a current Biosplice name appears on a pre2019 inherited target,
and the original historical sponsor field is being checked for later rename or
backfill. No upstream invalidation had been established when this report was
written. Historical sponsor-name provenance is therefore pending, not silently
assumed safe. If that investigation proves an upstream error, apply targeted
transitive invalidation to the affected sponsor features/comparisons; preserve
these immutable numerical artifacts and do not promote this execution pass to
an unqualified historical-validity acceptance.

### Bounded provenance clarification after the numerical review

The independent data review subsequently traced the literal Biosplice sponsor
name to authenticated raw core records for all 13 scoped development targets,
not a name introduced by the B12/B38 or institutional joins. Its authenticated
`history_metadata` trace found null alternate original-sponsor fields and
`original_lead_sponsor_same=true` for those 13 records. See the
[independent resource review](B43_RESOURCE_INDEPENDENT_EVALUATION.md#narrow-upstream-sponsor-vintage-trace-not-blanket-invalidation)
for exact raw and metadata hashes and the bounded source trace.

The coordinator also inspected the first historical version of the
[official NCT02095548 registry history](https://clinicaltrials.gov/study/NCT02095548?tab=history&a=1).
The saved [UI evidence record](../data/processed/b43_registry_sponsor_ui_2026-11-30_v1/evidence.json),
read by this evaluator, records the version title dated 2014-03-24 and the
actual historical Sponsor/Collaborators section naming Biosplice Therapeutics,
Inc., not merely a current-page sponsor header. This is the coordinator's
external UI observation, not an additional browser observation by this evaluator.
Today's official history rendering therefore agrees with the archive's literal
name and supports the finding that this is not a local join defect.

Neither that current rendering nor `original_lead_sponsor_same` proves that
the name was publicly available in 2014, rules out upstream historical-name
normalization, or establishes historical corporate/legal-entity or CIK
continuity. The original-as-of qualification remains unresolved. There is no
blanket B33/B38 invalidation on this name alone. The institution-policy-only
numerical PASS remains unchanged; strict, SEC and combined models are not
approved by this clarification. The separate SEC temporal-registration question
remains pending hash-bound evidence through the coordinator's sole SEC client.
No source edit, model rerun or new outcome read was performed for this addendum.
