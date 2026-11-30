# B46 independent retrospective/current-identity execution gate

2026-11-30 evaluator: `resource_reviewer_b43`, independent of both frozen
production model authors.

## Decision

**PASS_REAL_DATA_CHECKS for execution of the newly authorized retrospective,
current-identity, partial-coverage sensitivity only. Strict original-asof
approval remains FALSE.** No model score or predictive improvement is approved
by this prefit evaluation. The original strict
[no-fit decision](../data/processed/b43_sec_final_audit_2026-11-30_v1/decision.json)
is unchanged, SHA-256
`b93973e8153e2ce717fbd370629b4ba0dc72c1f3ff9a123e12c9e1e7d1f6a9cb`.

Separate new immutable decisions accepted by the unchanged approval APIs:

| Scope | Decision | SHA-256 |
| --- | --- | --- |
| SEC sensitivity | [sec_approval.json](../data/processed/b46_current_identity_approval_2026-11-30_v1/sec_approval.json) | `97c6beaf5d00a4643a62243fa53b806f295f58c78bf0b06b14191a195a356424` |
| Combined sensitivity | [combined_approval.json](../data/processed/b46_current_identity_approval_2026-11-30_v1/combined_approval.json) | `dba2dfbb58a177273a5ff6ca25f229b3614dc4b01e0619107848aa84798f3694` |

The legacy APIs require `task=B40` or `task=B43` and
`verdict=PASS_REAL_DATA_CHECKS`. Those fields express an engineering execution
gate under the **new** `experiment=B46_current_identity`, not a strict historical
pass. Each complete decision is embedded in the unchanged runner's freeze,
including `strict_original_asof_approved=false`, `retrospective_only=true`,
`source_complete=false`, user amendment, prior exposure and limitations.
No approval gate, production policy, source identity or date parser was edited.

## Prospective amendment and scope

Read the current local instructions, complete structured-trials skill,
execution/recovery rules and state, then the prospective B46
[ledger amendment](./TASK_LEDGER.md). The user explicitly instructed to ignore
the current-company mapping concern and run. This is a scientific change of
estimand to retrospective/current-company identity, not a claim that the
strict temporal finding was wrong or a fourth engineering repair.
The amendment was recorded after existing B38/B43 institutional development
scores were known and before expanded SEC or combined scores. The new
experiment is therefore development-adaptive, not pristine preregistration.

The exact amended section, extracted after the `## B46:` delimiter and before
`## B45:`, had SHA-256
`f7ce641c227782a9ffdb1e8463985c3bcb6a6d02479b766c365e5e3660d46b5c`
at the successful check. The coordinator recorded prefix-compatible fresh
outputs before launch: the frozen B40/B43 `fresh` guards require direct
`b40_*`/`b43_*` directories, so no guard relaxation is needed.

- SEC output: `data/processed/b40_b46_current_identity_models_2026-11-30_v1`.
- Combined output: `data/processed/b43_b46_current_identity_combined_models_2026-11-30_v1`.
- Fixed RF1000/HGB200, rolling 2016–19, unchanged 112,938 development rows and
  exactly 20,128 known validation NCTs; train-only preprocessing and inherited
  baseline probabilities. No tuning, best-score selection or final-holdout use.
- Financial fact filing/period/unit eligibility guards remain unchanged.
  Retrospective identity does not license future financial facts, future target
  designs or trial outcomes as predictors.
- Quota, supervisor, runtime and $0 safeguards remain in force. This gate does
  not waive the coordinator's runtime/quota checks or authorize acquisition.

## Exact bindings and executed checks

| Artifact | SHA-256 |
| --- | --- |
| Frozen B40 code | `504b94c3ad46b24e93d53c8fe0c41fe29070a21c56c0fa1adb063576f2fea928` |
| Frozen B43 model code | `151fbf496c95baa160003152837451d3f29fe106f9f20d5967fe48b4065e931b` |
| Frozen institution adapter | `785086d7ee8d01cb544b3cf01837b6ef2c952a33088d7b0df6d0d0fc98d72ab7` |
| SEC source manifest | `cabcf2b9cd5a38ec44b7403f4034739725e449d32defb6e37a946d377d7d53c6` |
| SEC feature manifest | `62d0981e4a94336bcf8478c02a3400a5dfdf7077167dd4025d8a718a7191e11c` |
| Institution feature manifest | `2107ca7c2e45f1602fc36b9dd39b532e0cb44a682dfb8ff871a94b6a522cd197` |

Actual frozen code, tests, approval APIs, feature allowlists, worker freeze,
preprocessing and evaluator paths were independently inspected. The existing
[SEC real-data replay](./b43_independent_sec_audit.py) had already authenticated
3,763 used bodies and reproduced all mappings, needs, 36,557 normalized facts,
selected facts and 112,938 wide rows. Its engineering evidence and the separate
institution replay remain applicable because exact source/code/feature hashes
are unchanged; B46 does not repair or rejoin them.

Focused synthetic checks, repository-root command, exit 0:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -m pytest -q phase-by-phase/tests/test_sec_expansion_b40.py phase-by-phase/tests/test_resource_models_b43.py
```

Result: **65 passed in 6.77s**. These include actual fixed-estimator synthetic
fits, train-only transforms, forbidden-column counterfactuals, source/date
guards, exact-key joins and approval mutation rejection. They are not a real
model score or a whole-project green-suite claim.

Fresh read-only [B46 approval check](./b46_independent_approval_check.py), exit 0:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python phase-by-phase/harness/b46_independent_approval_check.py
```

It authenticated all manifest output files, original lineage and exact frozen
code; verified the old strict decision byte-for-byte; executed both unchanged
approval APIs; checked the amendment and fresh output names; projected only
development metadata/design/sponsor/resource columns; and verified the full
112,938-row combined exact-key join and numeric predictor firewall. It did not
read label/outcome columns, issue HTTP or fit models. The complete branch set
is baseline plus institution-policy coverage/values and combined-policy
coverage/values. The zero-observation strict institutional branch remains
noninformative/not estimable and is skipped, not falsely approved.

The unchanged B40 runner produces 16 new SEC cells. The unchanged combined
runner produces 32 cells, including 16 fixed institutional cells already run
in B43. These repeats are implementation-required reruns, **not independent
scientific replications or additional discovery evidence**. No valid unchanged
runner option skips only the institutional cells. Retain and compare identical
settings without selecting whichever run scores better. Independent postfit
artifact/probability/metric review is still required before numerical results
are accepted.

## Limitations that every result must retain

All 13 pre-2021 BioSplice `sec_mapped=1` counterexamples remain despite positive
official SEC incorporation-year 2021 evidence. No predecessor continuity is
newly inferred. The changed protocol permits this known retrospective identity
information; it does not remove leakage from an original-asof interpretation.

The nine strict-schema CompanyFacts sources remain unknown, without coercion
or accepted facts from rejected bodies. Of 18,822 candidate CIKs, 15,290 metadata
remain unattempted. Source/acquisition/identity-review completeness is false;
this is not maximum or complete SEC coverage. The compatible-source/404/schema
state counts remain 221/339/9.

Institution original vintage remains unproven: combined fits use only the
explicit annual-release-policy revised-vintage sensitivity. NIH2007/2016 source
gaps remain; NSF spending has zero training-fold observations. No learned NSF
spending effect, complete NIH-year normalization, clinical efficacy, financial
causality, strict leakage-free historical validity or prospective deployment
validity may be claimed. The structured-trials skill's scientific-amendment
rule determined this separation and preservation of the original strict fail.

## Execution recovery: combined retry 1, unchanged science and monitoring

The first combined attempt stopped with exit 1 after three completed cells
and a fourth in flight. Independently inspected the actual
[failure log](../data/processed/b46_supervisor_2026-11-30_v1/combined_attempt1.log),
SHA-256 `c87ca60d454ce0667a67d8c9d0f6acd68abce286401bbe9bd5f6af6df4700da5`.
The unchanged periodic quota check raised
`supervisor.GateError: App Server rate-limit request failed` during the fourth
2016 random-forest combined-policy-values cell. The preceding 30-second
`TimeoutExpired` was the ordinary worker-poll interval, not the one-hour cap
or evidence of a failed estimator. The monitor failed closed as intended;
this log does not establish quota exhaustion or a source/model defect.

A read-only supervisor database query confirmed task
`B46_RETROSPECTIVE_COMBINED_MODELS`, attempt number 1, status `failed`, exit code
1. Directory inspection found exactly three completed cell manifests and no
top-level completion manifest. A narrowly filtered process check found no
remaining B46 model worker. No partial scores were inspected for this recovery.
The prior attempt freeze SHA-256 is
`17d2da38a7bfdf2c237e3b55eb9ea6f915d931ab6cd3ca09ad4aa6c0c9137385`;
prior usage log SHA-256 is
`e1221b3cb4a194e372da96b550a2a9ac7a6ba00ad4b5c071f3d7f248d82f1b86`.

Coordinator then saved an actual successful unchanged reader/reserve check
(exit 0), independently inspected at
[recovered usage evidence](../data/processed/b46_supervisor_2026-11-30_v1/recovered_usage_read_retry1.json):
18.0 percent **used**, 10,080-minute weekly window,
`checked_at=1796074668.486722`, `resets_at=1796669404.0`.
SHA-256 `4172ceb492586946fe08b20bf40cdb5ee6a9ca36e7b537890d8d192ccc5ed9ca`.
Reviewer made no quota/network request. This recovered observation is bound
evidence of resumed reader availability, not a waiver of a fresh live gate at
launch or later periodic checks. Any new monitoring failure must still stop
the run; no monitor-disabling or fail-open change is approved.

Applying the structured-trials skill and state-aware recovery rule, approve
only **execution retry 1/3** with no code, data, cohort, model, feature or
scientific-criteria change. This does not reset exhausted B40/B41/B35 repair
budgets. The unchanged runner has no cell-resume API, so it must use fresh
`data/processed/b43_b46_current_identity_combined_models_2026-11-30_v2`.
Preserve the failed v1, its freeze, all three completed cells, logs, old
approvals and original strict no-fit decision. Repeated fixed cells are forced
execution reruns, never independent replications or permission to select the
better score. Project-wide runtime, $0, reserve, supervisor and live monitoring
rules remain unchanged. The user's requested Git checkpoint precedes the new
execution and is coordinator-owned; this reviewer did not commit or push.

New immutable [combined retry1 approval](../data/processed/b46_current_identity_approval_2026-11-30_v1/combined_retry1_approval.json),
SHA-256 `4ad7f17a8adb19df541b9ee48d8523021f27af44b686b7cddd624a6d35025646`,
was accepted by unchanged `resource_models_b43.check_approval` (exit 0).
That read-only check also verified the failure-log and recovered-usage hashes,
exact recovered usage fields, unused v2 path, retrospective-only/strict-false
scope, enabled monitoring and byte-identical original strict decision. Live
B43/B40 code hashes remained exactly as in the bindings table. No production
code change occurred, so rerunning unchanged estimator tests or replaying the
entire source collection was unnecessary for this execution-only retry.

The retry decision retains all original source/institution/code hashes and
known 13 future-entity flags, nine schema-unknown sources, 15,290 unattempted
candidate metadata, unproven institutional vintage and zero NSF training-value
support. Numerical acceptance still requires an independent postfit review;
strict original-asof approval and source completeness remain FALSE.
