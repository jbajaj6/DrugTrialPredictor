# B43 resource report independent evaluation

## Initial verdict: FAIL (synthetic fixtures, 2026-11-30)

Scope: independent review of the coordinator-authored
[resource report](../src/phase_by_phase/resource_report_b43.py), not the
institutional model runner authored by this evaluator. Only the new
[report tests](../tests/test_resource_report_b43.py) and this evaluation were
edited. No source/feature/model gate, frozen B42 viewer/screenshots, real model,
holdout, HTTP request or existing report artifact was modified.

Executed from the repository root with the installed Python framework accessible:

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider phase-by-phase/tests/test_resource_report_b43.py
```

Initial fixture version: **exit 1; 6 passed, 3 failed in 2.92 seconds**.
Final initial-review fixture version uses an actual-format output-hashed B40
freeze and also checks fixed model validation size: **exit 1; 6 passed,
4 failed in 3.50 seconds**. Fixtures use only four synthetic source rows and a
mocked report `TOTAL`; the metric fixture retains the actual fixed validation
size of 20,128. These are not real-data model/source acceptance checks.

## Reproduced defects

1. `test_existing_json_sidecar_must_not_be_overwritten`: an existing JSON
   sidecar is overwritten when the corresponding HTML path is fresh. Both
   outputs must be checked before writing to preserve prior evidence.
2. `test_stale_model_feature_binding_must_be_rejected`: an internally
   authenticated B40 model freeze with the wrong `features_sha256` is accepted
   and labeled as the supplied expanded run. Hashing only aggregate metrics is
   insufficient. Authenticate the freeze and bind its source/features (and
   the B43 institutional/combined dependencies for that route) to the currently
   supplied artifacts before presenting scores as those comparisons.
3. `test_metric_validation_n_must_match_fixed_comparison_claim`: a metric row
   with `n=20127` is displayed even though the page claims identical 20,128
   validation trials. Reject inconsistent metric sizes or avoid the fixed
   comparison claim for unsupported artifacts; do not silently substitute an
   expected size.
4. `test_missing_coverage_count_remains_unknown_not_crash_or_zero`: an
   authenticated coverage entry `Assets: null` crashes at `100*count/TOTAL`.
   Missing counts must remain unavailable, with no zero-valued coverage bar.

The coordinator separately identified the misleading label “eligible
cash/assets” for the displayed `Assets` count; this evaluator did not edit it.

## Passed checks

Tiny measured SEC fixture counts distinguish mapped rows, usable rows,
downloaded companies and companies with eligible values. Institutional
coverage counts retain an observed zero as observed and do not turn missing
resource values into zero. Source/feature lineage mismatches, modified members,
wrong source-table row totals and existing HTML output are rejected. Missing
model artifacts receive an explicit absence message, not fabricated scores.
The report reads actual `old.metrics`/B43 output keys (`auc_completion`,
`ap_stopping`, `brier`, `n`) correctly. HTML table/model fields and manifest
text escape executable markup. NIH awards and university R&D expenditure are
explicitly separated.

No real-data report verdict or rendered-browser acceptance is claimed. After
coordinator repairs, rerun these focused tests; after actual source/model
artifacts exist, independently inspect the complete report's counts, hashes,
matched metrics and rendered layout. Repair/test updates must be appended,
preserving this initial result.

## Repair1/2 re-evaluation: PASS_SYNTHETIC (2026-11-30)

The coordinator, not this evaluator, repaired the report implementation.
Independent rerun of the original ten checks exited **0: 10 passed in 2.26
seconds**. Inspection confirmed authenticated model freeze bindings to the
current SEC source/features, institutional feature manifest, and (when present)
the current combined SEC dependencies. This matches the actual B40/B43 freeze
schemas; an institution-only B43 freeze does not require nonexistent SEC
bindings. Model metric `n` is explicitly required to equal **20,128** before
the report can display it as the fixed validation comparison.

Five additional checks exercised institution-only and combined B43 policy-only
freeze artifacts plus changed institution/SEC-source/SEC-feature bindings. The
coordinator's presentation repair suppressed the unknown-count bar, clearly
marked unmeasured coverage, and qualified policy/revised-vintage interpretation.
The final independent command (same command above) exited **0: 15 passed in
1.91 seconds**. An earlier expanded rerun also exited 0, 15 passed in 2.20
seconds, before adding the explicit strict-no-fit prose assertion.

The final policy-only fixtures verify that strict value coverage is zero,
policy coverage is two (including an observed zero), no strict metric row is
fabricated, and the page explicitly states “no new strict model is fitted”
and “policy scores are not strict historical validation.” Revised annual files
are no longer globally described as excluded: the report explains that the
policy sensitivity cannot eliminate revision leakage. Future SEC filing
exclusion remains separately stated. Both pre-existing HTML and JSON outputs
are now preserved. The assets comparison row is correctly named “eligible
assets data.” A read-only inspection of inherited B38 counts confirms the
pilot's assets count is indeed 2,636 (the cash count happens to be identical).

Exact reviewed files:

| File | SHA256 |
| --- | --- |
| Report module | `a48ddff3dc6265d32341271f12d08bb5a1e35ef17e020edc1ae28964b5489f95` |
| Report tests | `abea52b5892823fc75cc8fb1623f6554de276bb729c0a43ec20574585cd68500` |

This verdict supersedes the initial synthetic failure **only for these repaired
report checks**. It does not approve source acquisition, model gates, real
metrics, full 112,938-row report inputs or browser-rendered layout. Those still
require actual artifact inspection after the model runs. No report output was
created in the repository by this review; fixture HTML/JSON files were confined
to pytest temporary directories. No model/source implementation was edited.

## Optional institutional facts completeness addition (2026-11-30)

This is a new narrow report-completeness feature, not another failed-gate
repair. The coordinator added optional `--institution-facts`, with an exact
feature-to-facts manifest binding and authenticated `collection_counts.json`.
Independent focused command, unchanged from above: **exit 0, 19 passed in 2.15
seconds**. Four added fixture checks cover accepted/rejected year and byte
counts, per-measure coverage and unit labels, rejection of changed facts
lineage/count-file hashes, and no invented download accounting when the
optional facts directory is absent. Unknown amounts remain unavailable;
measured zero coverage remains zero. No additional model/source code was edited.

Read-only actual institutional interface checks also exited **0**. These called
`inspect_institution` on the actual feature directory and `load` on the
feature-bound assembly's `collection_counts.json`, checked all eight required
collection keys, and authenticated the actual `resource_facts.parquet` hash
before selecting distinct `(metric, reported_unit)` values. No labels, fitting,
HTTP or report generation were involved.

| Actual measured input | Verified value |
| --- | --- |
| Retained institutional trial rows | 112,938 |
| Strict / policy rows with a resource value | 0 / 18,795 |
| Annual downloaded bytes | 126,132,926 |
| Downloaded NIH years | 16 |
| Downloaded NSF files / years | 23 / 16 |
| Retained facts | 100,243 |
| NIH rejected source years | 2007 and 2016 |
| NIH accepted years | 2003–06, 2008–15, 2017–18 |
| NSF retained years | 2003–18 |

The displayed units match the actual hash-authenticated facts: `nih_awards`
uses awards (displayed as Award count), `nih_funding_usd` uses USD, and all five
NSF R&D measures use USD thousands. The report's per-metric counts preserve
the actual zero-coverage NSF columns rather than hiding them.

Exact new input/review bindings:

| Artifact | SHA256 |
| --- | --- |
| `b43institutionprocessed_features_2026-11-30_v1/manifest.json` | `2107ca7c2e45f1602fc36b9dd39b532e0cb44a682dfb8ff871a94b6a522cd197` |
| `b43institutionprocessed_assembly_2026-11-30_v1/manifest.json` | `13480b3772aa8291d4467073d44af068114e82d6cebbf8118c5faac203e0e732` |
| Updated report module | `5bd667a707028b74468151ce848d4518923788be42168ab2d348befd2ef4f2f4` |
| Updated report tests | `a91697b3be841a57dac7d8532e14d4d02fe298c07e44f134a8302a302e285417` |

Verdict remains **PASS_SYNTHETIC**, with these bounded actual institutional
report-input checks additionally verified. This is not an independent source
scientific gate, model-result acceptance, complete real-page verdict or browser
layout review. Real page inspection remains pending SEC/model artifacts.

## Bound safety-audit panel and final report repair3/3 (2026-11-30)

The coordinator added optional `--audit-evidence` with exact current SEC
source/feature manifest bindings, an escaped blocker panel, and original audit
JSON/hash preserved in the report sidecar. Incomplete SEC acquisition also
produces an explicit warning independently of whether audit evidence is supplied;
compatible Company Facts responses are not labeled raw downloads or permission
to fit.

Independent added fixtures initially exposed one actual bypass: supplying a
SEC-dependent combined B43 artifact through the institutional-model option
could display combined scores while the bound audit prohibited SEC models.
The exact focused command above exited **1: 27 passed, 1 failed in 3.14
seconds**. This was reported to the coordinator without modifying the report
implementation. The coordinator recorded and applied **report repair3/3**:
SEC-dependent combined freezes now receive and obey the audit's SEC prohibition.
No repair budget was reset; no further implementation repair is authorized
under this report task if another required check fails.

Final independent focused command exited **0: 29 passed in 2.97 seconds**.
The two current-format B43 regressions verify that a combined freeze is rejected
under `sec_models_approved=false`, while the independent pure institutional
policy artifact remains displayable with that same audit. Additional tests
verify wrong source/feature bindings fail closed, SEC approval must literally
be `true` (not false/null/string), explicitly approved bound SEC results remain
displayable, no output is written on a blocked SEC score request, escaped
warning and blocker content cannot execute markup, the exact original audit
JSON and SHA are retained, and incomplete-source warnings do not imply model
permission. All earlier source/unit/count/freeze/cohort/safety tests still pass.

| Final reviewed artifact | SHA256 |
| --- | --- |
| Report module | `2bf8429c24b3481209b2c181ce703ea58d769154e063a68aeda5869772eddc21` |
| Report tests | `297423f812bf668c26a74fc9546e17f6e7e1856f688fd1f4926ea4ba70875a84` |

Final engineering verdict: **PASS_SYNTHETIC** for these exact versions. Actual
institutional interface checks above remain valid as bounded evidence; this
does not independently approve future SEC/combined scores or the final real
page. No real report was created or inspected during this fixture review, and
the source/model implementations, gates and B42 assets were not edited.

## Final actual HTML/JSON review: PASS_REAL_DATA_REPORT_CHECKS (2026-11-30)

The coordinator generated the real report using unchanged repair3 code. This
evaluator then performed read-only checks of the actual HTML, JSON sidecar,
five input manifests, final independent SEC decision, and authenticated model
metric/freeze artifacts. The Python check exited **0**. It recomputed the SEC
and institutional coverage summaries, authenticated every recorded manifest
and audit-evidence hash, parsed all 30 HTML table rows, and matched all six
displayed institutional result rows against the authenticated full-precision
aggregate metrics. No report regeneration, source/model edit, model fitting,
HTTP request, holdout access or browser-layout review occurred.

| Actual output/evidence | SHA256 |
| --- | --- |
| `resource-expansion-2026-11-30.html` | `74d300a78b610d824afc9d25fecc4bd75204eccc17597acc29a7816fc52fe563` |
| `resource-expansion-2026-11-30.json` | `60a5e0124addbd1124142f276fab9dcd36cc6b12cee49679983dba382ea7f5bb` |
| Final independent SEC decision | `b93973e8153e2ce717fbd370629b4ba0dc72c1f3ff9a123e12c9e1e7d1f6a9cb` |

Verified displayed counts include 112,938 retained trials; 221 compatible SEC
Company Facts responses (339 no-source 404 and nine schema-rejected unknown
responses separately accounted for); 14,059 provisional `sec_mapped` flags;
4,252 rows with any eligible SEC financial value from 158 CIKs; 4,251 assets
rows and 2,424 R&D-expense rows. These SEC figures describe the saved partial
artifacts, **not accepted temporal entity identities or an approved SEC model**.
The audit explicitly identifies 13 invalid pre-incorporation mapping flags,
incomplete candidate review and the blocked SEC/combined model gate. The page
includes that exact bound decision, a prominent blocked summary, and no SEC or
combined model score rows.

Institutional coverage remains strict **0**, policy **18,795**. All seven
per-metric counts/units, collection bytes, accepted/rejected source years and
source gaps agree with the actual authenticated artifacts. Six displayed
model rows are the inherited baseline plus policy coverage and policy values
for RF/HGB; each has exactly **20,128** validation rows. Rounded HTML values
match these full-precision metrics:

| Model / inputs | Completion AUC | Stopping AP | Brier |
| --- | ---: | ---: | ---: |
| HGB baseline | 0.6719861913 | 0.3378748984 | 0.1635144203 |
| HGB policy coverage | 0.6723788405 | 0.3381993940 | 0.1635850293 |
| HGB policy values | 0.6723673202 | 0.3379612657 | 0.1634791384 |
| RF baseline | 0.6697432378 | 0.3373458177 | 0.1636269415 |
| RF policy coverage | 0.6688559963 | 0.3368367766 | 0.1638395726 |
| RF policy values | 0.6698871154 | 0.3385511408 | 0.1630951705 |

An additional read-only Python/DuckDB check exited **0**, authenticating each
saved RF policy-values training-input hash before projecting only NSF value
and observed-flag columns (no label projection). For 2016/17/18/19, known
training rows were 32,041 / 36,971 / 42,972 / 48,795. In **every fold**, all
five NSF value columns had zero nonmissing values and every NSF observed flag
summed to zero. Consequently these results do not establish a learned
university-R&D/NSF predictive contribution. NSF validation coverage is not
training support. This limitation appears in the bound audit detail and must
also be stated plainly in the user-facing result summary.

The report accurately states that strict institutional models were not fitted
and policy scores are not strict historical validation. Current revised annual
files and release assumptions still permit revision leakage. The numerical
changes are small: HGB policy values have slightly **lower** AUC than coverage
alone, while both policy-values models have lower Brier than baseline. No
statistical significance, causal funding effect, 0.80 attainment or final-test
performance is established by this page.

This is a pass for **actual report accuracy and lineage**, preserving the SEC
scientific gate's **BLOCKED** disposition and the separate accepted
institution-only policy numerical evaluation. It is not source/model
self-approval or a browser-rendered layout verdict; the coordinator owns the
separate visual inspection. No code was changed during this final review.
