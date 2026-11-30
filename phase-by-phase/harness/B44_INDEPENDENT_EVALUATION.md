# B44 phase-score presentation independent evaluation

**Final verdict: PASS_REAL_DATA_CHECKS for presentation of these exact accepted
development outputs.** No new model, cross-phase completion endpoint, efficacy,
strict financial identity or final-holdout acceptance is implied. Browser layout
is separately inspected by the coordinator.

## Initial source preparation

Read the prospective B44 ledger, B34 independent evaluation and B43
institution-only model evaluation. A read-only Python extraction exited0,
authenticating the two source metric files against their manifests and
selecting exactly 12 completion rows and eight registry-transition rows.
No model training, network, holdout projection or implementation edit occurred.

| Frozen presentation source | SHA256 |
| --- | --- |
| B43 institutional model manifest | `2ad34318707def58e0a8aeb6ed204c4682b260761506722833da2e952f000ce2` |
| B43 completion subgroup metrics | `c97eee6105bde1aec29e24e0c05e8bda80e682fa574310b0a99cf57cde416c84` |
| B34 full registry-progression manifest | `085e2cded3bce57772229f59670c9eb9dd5ba3fd5108c919ace954f8b3190908` |
| B34 registry-progression metrics | `329c81709687eadce77f8ef91e04a00a709bd853df660659efe4a756f33d2cbc` |

Completion denominators are P1 **4,536**, P2 **4,855**, P3 **2,935**. These
are within-phase validation subsets of broad-trained models, not separate
phase fits. Registry-transition denominators are P1→P2 **2,412** and P2→P3
**2,338**, respectively 184 and 115 positives, from the different B34 target,
dates and recorded-name cohort. P1→P3 remains not estimated, not zero.

At this initial checkpoint, presentation acceptance remained pending the
builder handoff. The completed checks below supersede that pending status.

## Independent code, test and actual-artifact checks

Reviewed the complete new renderer, focused test file and builder handoff.
Only this evaluation and its fresh ignored audit evidence were edited; no
builder code, tests, source/output artifacts or acceptance criteria changed.
The renderer uses a closed projection of pinned metric JSON, not predictions
or new training. It authenticates both manifest bytes and member bytes before
parsing, validates exact expected comparison keys/support and finite metrics,
retains full precision, writes only fresh dedicated B44 paths, and refuses
to overwrite any prior output or figure. The disclosed reference-model skip
repair leaves RF/HGB scores and cohort definitions unchanged.

Independent focused command from the repository root:

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider phase-by-phase/tests/test_phase_auc_report_b44.py
```

**Exit0: 26 passed in 18.47 seconds.** These checks cover source/member tamper,
incomplete or duplicate comparisons, invalid score/support/model/phase fields,
exact accepted projections, no overwrite, output scopes and fixture rendering.
They fit no model. The plot-rendering test uses a temporary output tree, not
the real page's existing artifacts.

A separate inline project-Python checker exited **0**, independently selecting
the original metric rows without calling the renderer's projection functions.
It authenticated the code hash, both pinned manifests/members and all six
real output hashes. All **120 numeric cells** (AUC, AP, Brier, n, positives,
negatives across 20 rows) exactly match source values. An independent HTML
parser recovered the exact full-precision 20 table rows in saved order; an
XML parser confirmed corresponding four-decimal SVG values and labeled axis
range. P1→P3 completion has JSON `auc: null`, explicitly “not estimated,” and
no zero-valued score or invented cohort.

Complete compact evidence: [audit evidence](../data/processed/b44_phase_auc_independent_review_2026-11-30_v1/evidence.json).

| Final reviewed object | SHA256 |
| --- | --- |
| Renderer code | `87881b7c877ad5d03a0cd8a784ded8eca7a7d37633697e0f0f16e2afd1de6491` |
| Output manifest | `1b828817e692fc6a84e7aaacd1379aee2c2d246732662da8b0bf6e1f9da6dadd` |
| Full-precision scores | `0ab8173f36b31337f3a475f801ce743c9373b438d6637861ae3be38fc7cff501` |
| HTML | `9f3d226833fa3000587825e44a3498c7015b20dcf097a1206166b7d55c2e9b5a` |
| Completion PNG | `3b29801fbaa861d97c02938d0c5f5e499cba3027010416d3ff8c6d448ed0b0f7` |
| Historical registration PNG | `e2f69e2109253b7ae72816abcc55d0a0518a58e1045c20faef3dadcc54ecc20d` |

## PNG/SVG and interpretation inspection

Viewed both actual PNGs directly, without regeneration. Both are 2,196×1,170
pixels, with readable title, subtitle, counts, legend, exact rounded values,
axis/reference and footnotes. The title's first nonwhite row is35 for both:
neither title is cropped. Dots use distinct shapes as well as color; plotted
positions agree with the values, and the 0.50–1.00 axis range is explicit.
There is no zero bar for unestimated P1→P3. The SVGs retain text rather than
only converted paths, and their numerical labels match the pinned values.

The completion figure prominently calls its rows pure-phase evaluation of
broad-trained models. It does not claim phase-specific refits or divide the
population into company-only versus university-only training sets. Institutional
values are labeled policy/revised-vintage, strict coverage0 and NSF training
values0 are explicit, and no learned NSF-spending effect is asserted. These
rows are the historical B43 baseline/institution-policy comparison, not the
newly authorized separate current-identity SEC sensitivity.

The registration figure is clearly titled **Historical: next-phase registration
by name**, labeled B34/broad2015–16/three-calendar-year horizon, and explicitly
distinguished from the requested cross-phase **completion** forecast. The HTML
explains unverified recorded-name identity, negative-label limits, component
sensitivity, different dates/cohorts and development-adaptive interpretation.
It does not equate later Phase3 registration with Phase2 completion or efficacy.
No AUC is represented as percent correct, significance or clinical benefit.

The user's newly clarified six-cell completion matrix (P1→P1/P2/P3,
P2→P2/P3, P3→P3) is a separate scientific task. B44's current own-trial
completion chart and historical registration reference are accurate existing
scores, **not an assertion that the new six-cell matrix has been trained or
answered**. The pending notice must remain visible until separately reviewed
cross-phase completion outputs exist.

No further B44 repair is requested by this independent review. No network,
model fitting, selection, source mutation, B35 recovery or sealed final-holdout
projection occurred. Coordinator browser-layout review and shared-state
acceptance remain separate responsibilities.
