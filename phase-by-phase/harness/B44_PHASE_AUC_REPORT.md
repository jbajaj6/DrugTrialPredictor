# B44 phase completion / historical registration graphs

Builder handoff, 2026-11-30. **Independent evaluation pending.**

## Scope and result

Rendered accepted existing development scores only; no acquisition, training,
model selection, network request, paid service, holdout read or SEC repair.
Cost $0. Source files and prior reports are untouched. The user's clarified
request is cross-phase **completion** at all checkpoint/target permutations.
That is a separate new scientific experiment: this report does not substitute
historical same-name registration for that target. Its prominent notice says
“Phase 1 → later Phase 3 completion: not estimated — new experiment in progress.”
No fake zero bar is shown. Completion of an earlier phase is not inferred from
a later phase starting; overlapping phases are possible.

Outputs:

- [Readable page](../visualizations/phase-auc-2026-11-30-v1.html)
- [Completion PNG](../visualizations/phase-auc-2026-11-30-v1-completion.png) / [SVG](../visualizations/phase-auc-2026-11-30-v1-completion.svg)
- [Historical registration PNG](../visualizations/phase-auc-2026-11-30-v1-progression.png) / [SVG](../visualizations/phase-auc-2026-11-30-v1-progression.svg)
- [Full-precision scores / provenance](../data/processed/b44_phase_auc_report_2026-11-30_v1/scores.json)
- [Output manifest](../data/processed/b44_phase_auc_report_2026-11-30_v1/manifest.json)

The two standalone figures use standard Matplotlib paired dots, two distinct
shapes/colors, a clearly labeled 0.50–1.00 axis and random-ranking reference,
sample/positive counts, RF/HGB labels and four-decimal values. Both actual PNGs
were visually inspected after rendering. The HTML includes the full-precision
20-row table (ROC-AUC, AP, Brier, positive/negative/total support), provenance,
download links and key limitations. No browser/DOM acceptance is claimed.

## Authenticated inputs

Before JSON projection, the code verifies the accepted pinned manifest bytes,
then verifies the metric member bytes against that authenticated manifest.

| Input | SHA-256 |
| --- | --- |
| B43 manifest | `2ad34318707def58e0a8aeb6ed204c4682b260761506722833da2e952f000ce2` |
| B43 subgroups.json | `c97eee6105bde1aec29e24e0c05e8bda80e682fa574310b0a99cf57cde416c84` |
| B34 manifest | `085e2cded3bce57772229f59670c9eb9dd5ba3fd5108c919ace954f8b3190908` |
| B34 metrics.json | `329c81709687eadce77f8ef91e04a00a709bd853df660659efe4a756f33d2cbc` |

B43 completion uses aggregate/phase_category PHASE1/PHASE2/PHASE3,
design+sponsor versus design+sponsor+institution_policy_values, fixed RF/HGB:
12 rows. Pure-phase n=4,536 / 4,855 / 2,935 and completion positives=3,771 /
3,529 / 2,359. These are slices of the same broad-trained models; pooled20,128
includes mixed/missing phase and is not the sum of these pure-phase slices.
The policy/revised-vintage qualification is explicit, strict original-vintage
resource coverage0, NSF training observations0. There is no learned NSF effect
or separately trained university/company split. SEC and combined are BLOCKED.

B34 is labeled a **historical, different-question reference**: broad2015–16
validation, same recorded name next-phase registration within3calendar years,
RF1000/HGB200 design versus design_history:8rows. P1→P2 n2,412/184positives;
P2→P3 n2,338/115positives. No clinical drug identity or efficacy claim. The
connected-component sensitivity does not establish robust overall history gain.

## Commands and bounded repair record

Commands below are from the repository worktree root. The installed project
Python requires approved unsandboxed execution because the framework library
is inaccessible inside the filesystem sandbox; no network was used.

Initial diagnostics: `pwd`/`rg`/`sed` instruction and source-schema reads exited0.
The combined `ls` diagnostic noted absent phase-by-phase-local virtualenv;
`shasum` failed because the sandbox blocks its Perl library. A sandboxed
`.venv/bin/python -c ...` inspection exited134 because its Python framework
library was blocked. Approved project Python inspection exited0, found
Matplotlib/pytest installed, and computed both manifest hashes. An exploratory
`git status --short` exited128 due sandbox-blocked gitconfig/xcrun cache; no
Git mutation was attempted. These environment diagnostics are not model/data
repairs and did not alter source artifacts.

Focused initial command (exit1:24passed/2failed in0.60s):

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python \
  -m pytest phase-by-phase/tests/test_phase_auc_report_b44.py -q
```

**Repair1/3:** the narrow B34 schema initially recognized the ignored logistic
reference but not the authenticated `phase_rate`/`prevalence` references.
Read-only schema inspection listed all five existing model names. Added only
those two names to the skip allowlist; RF/HGB selection, scores, endpoints and
cohorts unchanged. No scientific change or prior artifact mutation.

Same focused command rerun exit0: **26passed in18.06s**. Checks cover manifest
tamper, member tamper before parsing, incomplete/duplicate comparisons,
unsupported phases/models/features, non-estimable/non-finite scores, cohort
count/support mismatch, actual accepted values, HTML/SVG values and pending
notice, six output hashes, output scope and refusal to overwrite existing
reports or figures. No whole-suite green claim (known unrelated B35 failures
remain outside this task).

Actual render command (exit0; no training):

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python \
  -m phase_by_phase.phase_auc_report_b44 \
  --out phase-by-phase/data/processed/b44_phase_auc_report_2026-11-30_v1 \
  --prefix phase-by-phase/visualizations/phase-auc-2026-11-30-v1
```

The render printed its full manifest, with input/output bindings below. Actual
PNG review used local image inspection for each figure, not a rerender.

## Output SHA-256

| Artifact | SHA-256 |
| --- | --- |
| Code | `87881b7c877ad5d03a0cd8a784ded8eca7a7d37633697e0f0f16e2afd1de6491` |
| scores.json | `0ab8173f36b31337f3a475f801ce743c9373b438d6637861ae3be38fc7cff501` |
| HTML | `9f3d226833fa3000587825e44a3498c7015b20dcf097a1206166b7d55c2e9b5a` |
| Completion PNG | `3b29801fbaa861d97c02938d0c5f5e499cba3027010416d3ff8c6d448ed0b0f7` |
| Completion SVG | `f6867640bc55d44a701a432ceb4209db0f89bb22c762332e8f6a6081ab2bcfb0` |
| Registration PNG | `e2f69e2109253b7ae72816abcc55d0a0518a58e1045c20faef3dadcc54ecc20d` |
| Registration SVG | `13dafb627f2b37bd26ca4e0bd57facd2d525212eb8a0794ae955a3195ca6efd7` |

Coordinator owns shared ledger/state/README; builder did not edit them. Next:
independent code/actual-value review. Cross-phase completion training remains
with the separately recorded coordinator task, not this renderer.
