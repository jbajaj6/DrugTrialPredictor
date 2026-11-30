# B43 independent resource evaluation — 2026-11-30

## Final SEC disposition: expanded and combined fits BLOCKED

The completed independent actual-data replay passed engineering checks, but
**SEC expanded and combined fits are blocked** by a future-registrant
`sec_mapped` counterexample. Nine schema-rejected sources remain unknown and
candidate review is incomplete. No source completeness claim is made.
This final disposition supersedes the earlier pending SEC judgments below.

Hash-bound decision:
[decision.json](../data/processed/b43_sec_final_audit_2026-11-30_v1/decision.json),
SHA-256 `b93973e8153e2ce717fbd370629b4ba0dc72c1f3ff9a123e12c9e1e7d1f6a9cb`.
Institution policy-only results are unaffected by this SEC decision; their
separate numerical evaluation applies, with original vintage unproven and
zero NSF spending observations in the training folds.

## Initial bounded SEC repair3 review

Verdict: **PASS_SYNTHETIC for inspected source-focused controls;
BLOCKED/PARTIAL for real-source/model approval pending completed acquisition
and exact feature artifacts. No full models approved by this checkpoint.**

Read the local execution contract, structured-trials skill, execution/recovery
rules, current state, prospective B43 protocol, prior B40 failure report,
actual final B40 module and focused tests. No source code, criteria, B42 assets,
raw snapshots or earlier evaluations were changed. No HTTP, holdout projection
or model fitting was performed.

### Version and lineage evidence

- Actual module SHA-256:
  `504b94c3ad46b24e93d53c8fe0c41fe29070a21c56c0fa1adb063576f2fea928`.
- Scope: `data/processed/b40_scope_identity_repair3_2026-11-30_v2`.
- Scope manifest SHA-256:
  `e12ec75cf052c43fdffc13bad5bf19725d67e757fc1de6c9a2d5606655308261`.
- Executed `verify(scope, 'B40_scope')` and `authenticate()`; all checked
  baseline/lineage pins matched, and scope authentication matched the current
  authentication object (32 entries in its baseline mapping).
- Scope-only projections: 112,938 unique nonmissing target keys, 12,687 raw
  sponsor names; 45,957 industry rows and 4,356 industry names. Checkpoint
  range 2005-06-24 through 2019-12-30; no outcome columns were loaded for these
  counts.

### Executed checks

From the repository root:

```text
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -m pytest -q -p no:cacheprovider phase-by-phase/tests/test_sec_expansion_b40.py -k 'not actual_fixed_fit_train_only_and_forbidden_counterfactual'
```

Initial sandbox execution exited134 because the project Python framework was
blocked. The normal authorized escalation of the identical command exited0:
**30 passed, 2 deselected in 3.78s**. The two deselected fixtures fit estimators;
this source reviewer deliberately did not fit models.

A separate in-memory project-Python check exited0: required the exact code hash,
authenticated all scope/baseline pins before row reads, checked scope counts,
then independently replayed an exact official name with two disjoint former-name
windows. Targets in 2011/2014/2016 yielded mapping `[1,0,1]`; the gap had unknown
Assets and no selected fact. Selected filings were strictly before checkpoints.
This replay used synthetic USD facts only, with no network or model fitting.

### Inspection findings and remaining gates

1. The previous exact-name interval bypass is repaired in actual code:
   `reconcile_submissions` inspects candidate and already resolved CIKs, and is
   applied after inherited aliases. Disjoint intervals stay a union rather than
   a min/max envelope. Malformed or cross-CIK conflicting official intervals
   clear the mapping. Both the needed-year table and dated join use those same
   bounds.
2. A disjoint-rename import route now exists. It requires scoped names,
   direct-entity relationships, a named reviewer/rationale, exact dates,
   CIK-bound official HTTPS evidence, matching source hash and verbatim excerpt
   identifying both names. Official former-name bounds constrain imported
   windows. Token/acronym/suffix retrieval alone does not accept identity.
   These executable validations do not replace substantive review of the
   cited actual alias evidence; no actual imported alias is accepted here yet.
3. Filing, period and unit controls remain explicit: USD/us-gaap; allowed
   instant forms; annual 10-K duration300–400days; strict filing-before-target;
   conflicts unknown; ratios require positive Assets and the same endpoint and
   currency. Future restatements are not used for earlier targets. Actual
   downloaded facts and selected rows still require independent replay.
4. **An exact-name mapping can still be present with
   `identity_review_state=submissions_unattempted`.** The code reports review
   completeness separately, but does not itself prevent those mappings from
   entering facts/features. The final independent gate must check every mapped
   name's actual historical evidence and either resolve or exclude unreviewed
   identities before approval. Likewise, an empty blocker list or
   `acquisition_complete=true` is not identity-review completion.
5. `check_approval` binds the exact source manifest, feature manifest and code
   hash to an independent PASS_REAL_DATA_CHECKS decision. No such approval has
   been emitted by this reviewer. The acquisition was still ongoing at initial
   inspection; candidate counts, source-state completeness, actual evidence
   hashes/CIKs, selected dates/units and all-row feature preservation remain
   pending. NIH/NSF actual-data audit is also pending its builder handoff.

This is a bounded checkpoint, not a claim of expanded source coverage or model
performance. Preserve the exhausted B40/B41/B35 repair histories.

## Institutional annual-file raw pilot gate

Verdict: **PASS_REAL_DATA_CHECKS — RAW_PILOT_ONLY. Wider official-year raw
acquisition may proceed. This is not approval of normalized institution facts,
historical availability, feature joins or models.** NIH FY2006 values have a
specific unresolved source reconciliation failure described below.

Reviewed `data/raw/b43institutionraw_2026-11-30_v1/discovery_2006_2018.json`,
the actual collection code (discovery records SHA-256
`cc248abd4c7d8b51900b090c44186be35b923f74b88e08ff9bb4ca2b4603ee66`),
all five annual bodies and metadata, both NIH source pages and the NSF catalog.
Each annual URL is linked from its official companion page/catalog, not guessed.
All five metadata HTTP statuses were200; actual file sizes and independently
computed SHA-256 matched both discovery and individual metadata. Total annual
download size is52,514,631bytes. NIH bodies are readable23-column XLS files;
NSF bodies are valid ZIPs with one CSV plus SAS data. All NSF row years equal
their requested year. Cached-only checks made no HTTP requests.

| Annual file | Actual SHA-256 | Rows inspected |
| --- | --- | ---: |
| NIH2006 | `9b4de4bfaf5c2742cef91fa07d0c7bc73f82cae617f6fd5408f9cddb9547012d` | 54,382 |
| NIH2018 | `7d2fe64e2607969e11d4db0a9faf35474d3d714dea2de1bf28463b9a0bdf7613` | 57,723 |
| NSF2006 | `f3ff78fb9b0ee40ab029de8c4e793930887d7f99fcce8a6a5898333f2f82a092` | 75,202 |
| NSF2018 full | `4243fee2e0e0fb0c46a880a2d6ff2b13ee00dcd240e2c1fcd018c9b8e6e42caa` | 237,342 |
| NSF2018 short | `1d9ae78927ca1fb3603e54d350db5ce6c4eb7dc3bf9e1b0cd979b9c0102c08a1` | 7,443 |

### NIH row hierarchy, scope and reconciliation

- NIH2018 has57,723rows, no duplicate project or nonmissing-reference keys,
  no missing organization/project IDs, and numeric funding in every row.
  Funding sum **$28,320,203,882** exactly matches the companion page total;
  all nine mechanism counts and sums also match. This is fundingreceived,
  not university R&D spending. Award notice date is present56,605times; it is
  an award event, not proof of when the complete annual table became public.
- NIH2006 has54,382rows,89fully duplicate rows,1,259repeated organization/
  project pairs and2,174blank NIH references (all R&D contracts). Nonmissing
  NIH references are unique. Missing references must never become one shared
  deduplication key; repeated contract/project rows cannot safely be collapsed
  without source-specific transaction/hierarchy rules.
- Three2006source rows are structurally corrupted: Emory project
  `2U01DK056956-06`, Princeton `5K08NS048150-02`, UConn School of Medicine/
  Dentistry `1R13AR053808-01`. Their titles contain merged CSV-like fragments
  and later fields shift; FUNDING contains respectively `GEORGIA`,
  `NEW JERSEY`, `CONNECTICUT`. Preserve originals, quarantine those values,
  and report affected institutions unknown rather than reconstructing by guess.
- More importantly, the2006workbook is **not reconciled to its official
  companion page**:54,382rows and numeric funding$22,383,085,235 versus
  page55,239awards/$23,153,769,565. Difference857rows/$770,684,330 is far larger
  than the three malformed rows. Contracts are2,174workbook rows versus
  3,034page awards; multiple mechanism funding sums differ. Do not call the
  workbook a complete annual total or accept its values just by dropping bad
  rows. A scope/vintage explanation and independently checked reconciliation
  (or explicitly limited, separate sensitivity) is required for feature use.

### NSF selectors, units and institution boundaries

The raw long layout is not one expenditure per physical row. The safe observed
total selector is all three conditions:

```text
question == "Source" AND row == "Total" AND column == ""
```

It yields658unique2006institutions,646unique2018full institutions and265unique
2018short institutions, with no duplicate institution/year keys and no
nonnumeric selected totals. Full and short2018institution ID sets are disjoint.
Broad `row == "Total"` selects unrelated externally financed, personnel,
clinical-trial and medical-school measures; never sum these together.

Selected unscaled sums are47,758,700(2006),79,027,030(2018full),150,382(2018short).
**Units are not independently proven by these CSV headers/catalog alone.**
Obtain the official data dictionary/questionnaire evidence before applying any
thousands-to-dollars conversion. Preserve status flags:27/16/9selected rows are
imputed (`i`) respectively; imputed is not observed and is not missing/zero.
The2006file uses `fice`,2018uses `inst_id` and additionally supplies NCSES/IPEDS
identifiers. Preserve leading zeroes. Fourteen2006total rows have nonzero
`fice_combined` grouping IDs; do not replace distinct campuses with an inferred
parent or add parent and campus totals. The official catalog identifies1972–
2009as the earlier survey:2006S&E scope and later all-field HERD scope require
explicit metric-period documentation before treating them as one feature.

### Availability and vintage are not established by fiscal year

The cached NIH2018page explicitly says frozen10/12/2018/released12/31/2018;
its workbook HTTP Last-Modified is20Sep2023. This does not prove bytes changed,
but does not authenticate an original2018vintage either. Do not substitute
award dates, fiscal year or HTTP modification time for public availability.
Strict original-vintage features remain unapproved; documented release-policy/
current-vintage sensitivity must remain separate. The NSF catalog explicitly
reports corrections to2010–16CSV/SAS data on25July2019, confirming that revision
history matters. A frozen historical dataset label alone does not establish
that current bytes were available at a historical checkpoint.

Executed cached-raw project-Python checks: final full-file schema/hash/duplicate/
selector check exited0; separate companion-page hash and campus/full-short
boundary check exited0. An initial audit command exited1 because the reviewer
attempted a pandas sum on mixed-type2006FUNDING; the corrected command used
explicit numeric coercion and reported all three failures above rather than
silently hiding them. XLS reading used the isolated cached xlrd2.0.2 dependency.
No builder parser/feature tests or model fits were accepted by this raw gate.

Coordinator and institutional builder were notified of raw-acquisition approval
and the specific downstream exclusions. Continue raw acquisition prospectively
by required years, with each year's schema/count/sum checks; this gate does not
license modern values in strict as-of models or resolve unknown identities.

## Supplemental direct SEC alias adjudication

Saved one direct legal-suffix-only alias in ignored
`data/processed/b43_sec_alias_review_2026-11-30_v1/reviews.json`, SHA-256
`1e1c359406ffea003abae996946dd83923d075b9e4cf84868da095e03076d73e`.
Regeneron Pharmaceuticals maps to CIK872589 only for the official recorded
`REGENERON PHARMACEUTICALS INC` interval1995-07-26–2019-06-19. It covers146of157
scoped rows; later rows remain outside the adjudicated interval. Exact source
bytes/excerpt/dates are bound in the JSON. The unchanged B40 reviewed-alias
importer validated it through a cached-only client, exit0/noHTTP. No acquired
company/parent/subsidiary inference was made. AbbVie/Amgen/other candidates
remain unresolved pending historical filing evidence. Alias adjudication is
not overall source or model approval.

## B43 model-runner prefit code and synthetic review

Verdict: **PASS_SYNTHETIC; actual institution and combined prefit approvals
remain pending completed, independently checked feature artifacts.**

Actual runner SHA-256 is the requested
`151fbf496c95baa160003152837451d3f29fe106f9f20d5967fe48b4065e931b`;
runner tests SHA-256
`b964e44b96153a7eaf43058f5ccf853d85c14010d0e82557d730687db9f99316`.
At this check the institution adapter SHA-256 was
`1be039771774121bad0465c17006b64a416883e1b5374f097fe6339eb66c1b25`;
its focused tests SHA-256
`69d8a48ec4847bc75db2d8b0953cdf9a9478d47e7fd760e2dcb021713468f18f`.

Executed from the repository root with normal authorized project-Python
escalation:

```text
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -m pytest -q -p no:cacheprovider phase-by-phase/tests/test_resource_models_b43.py phase-by-phase/tests/test_institution_collection_b43.py
```

Exit0: **41passed in3.98s**. Unlike the initial SEC source-only checkpoint,
this explicitly requested runner review included two synthetic120-row fixed
estimator fits. No real-data model fit, outcome projection or HTTP occurred.
A separate hash/parameter inspection exited0 and verified seed42,
RF1000trees/minleaf5/njobs2; HGB200iterations/lr.05/leaves15/minleaf20/L2=1/
early_stoppingFalse. Synthetic tests exercise unseen validation categories,
train-only medians and all-missing resource columns.

Inspected actual runner, complete tests and prospective B43 ledger protocol:

- Frozen B38 baseline lineage and saved RF/HGB baseline predictions are
  authenticated. New institution joins require the exact target key and row
  count; source identities/labels are not imported as predictors. Development
  target cohort must remain112,938uniqueNCTs. Each fold's known validation
  keys/labels and training keys/labels must equal the saved B38 comparator;
  each final comparison must contain exactly20,128unique validationNCTs.
- Protected design/label/metadata names, nonnumeric/infinite predictors,
  overlapping coverage/value lists and strict/policy mixing are rejected.
  Strict branches with no observed dated values are explicitly skipped as
  non-informative/not-estimable; zero values remain observed. Policy sensitivity
  requires explicit `annual_release_policy_revised_vintage` permission.
- Approval requires a named independent reviewer and exact institution
  manifest, institution code and model code hashes. Combined runs additionally
  bind SEC source/feature manifests, SEC code and explicit combined approval.
  Missing or mutated bindings fail closed. Hash authentication and source-to-
  feature linkage precede real row projection and fitting. This gate does not
  independently establish source semantics; the reviewer must verify actual
  dated facts/identities and ancestry before issuing the bound decision.
- Fixed groups/settings/lineage are frozen before any new fit/score. Worker
  rechecks approval/freeze and training/validation feature hashes. Imputation,
  scaling and one-hot encoding fit only training rows. Live quota monitoring
  and the3600-second cap remain cancellable. No tuning/holdout route exists.
- Inherited fold logic masks training labels unavailable before Jan1 and
  validation labels unavailable before2024. Metrics include AUC/AP for both
  classes, Brier, logloss and calibration; paired development uncertainty uses
  the inherited200sponsor-cluster draws on matched NCTs/labels. Prior B38
  development exposure is disclosed; intervals are not pristine final-test
  or multiplicity-adjusted claims.

Current source adapter inspection confirms NSF FY2018availability isunknown,
not2018merely because its fiscal year is2018. Only FY2010–16receive the
conservative2018-12-31prior-release-year bound from the catalog correction
notice; revised-vintage qualification remains explicit. Dated joins require
available_date strictly before checkpoint, sourceFY before checkpoint year,
and period end before checkpoint. Strict additionally requires verified
original vintage, so currently unproven source bytes must not populate it.
The builder's new NIH organization-table route and actual39filewide acquisition
still require independent actual-data review; the earlier Worldwide2006XLS
failure is preserved, not retroactively accepted.

## Final institutional actual-data gate — policy only

Verdict: **PASS_REAL_DATA_CHECKS for the exact institutional annual-policy/
revised-vintage sensitivity. Institutional-only frozen full development fits
are approved. Strict original-vintage fits, SEC and combined fits are NOT
approved by this decision.** This is a source/feature gate, not model-performance
acceptance, complete NIH coverage or evidence of learned NSF value.

### Exact accepted bindings

| Item | SHA-256 |
| --- | --- |
| Frozen institution code | `785086d7ee8d01cb544b3cf01837b6ef2c952a33088d7b0df6d0d0fc98d72ab7` |
| Model code | `151fbf496c95baa160003152837451d3f29fe106f9f20d5967fe48b4065e931b` |
| Assembled facts manifest | `13480b3772aa8291d4467073d44af068114e82d6cebbf8118c5faac203e0e732` |
| Final features manifest | `2107ca7c2e45f1602fc36b9dd39b532e0cb44a682dfb8ff871a94b6a522cd197` |
| Wide parquet | `0e2ce61280fe131ace85ce6ed187dc62f422112805ba1779fa403aab60d76e63` |
| Independent audit script | `f3a5cdb150c41bc5b9d46885dc12a07e933b19aa402f938b0d66f36c2a4381b7` |
| Reviewer decision JSON | `ee11b1d137e4c6d888841c9a14dbcb97a5d407c7923c8046a096366596abaecd` |

Facts: `data/processed/b43institutionprocessed_assembly_2026-11-30_v1`.
Features: `data/processed/b43institutionprocessed_features_2026-11-30_v1`.
Decision: `data/processed/b43_institution_policy_approval_2026-11-30_v1/approval.json`.
The decision is a named independent, hash-bound local gate record, not a
public-key cryptographic signature. Unchanged `check_approval` accepted its
institutional-only bindings, exit0. It explicitly denies combined/strict fits
and permits only `annual_release_policy_revised_vintage`.

### Executed actual-data verification

```text
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python phase-by-phase/harness/b43_independent_institution_audit.py
```

Final run exited0. The script makes no HTTP requests, projects no trial outcome
columns and fits no models. It verified all assembled/parent/feature artifact
hashes,51cached raw-body hashes and byte sizes, all recorded raw metadata hashes,
the live code pins, source/feature lineage and inherited baseline authentication.
The assembled100,243numeric facts have unique `(source,entity,year,metric)` grain
and finite values. All unaffected parent99,190facts match exactly; the added
1,053NSF2016facts reproduce through the unchanged parser from both verified
annual archives. Column-order normalization in this comparison does not alter
any data or criteria.

Independent raw-HTML extraction of every accepted NIH year's direct
`#orgtable` reproduced its actual positive source IDs and every entity's funding/
award total, and reconciled annual funding and award counts against independent
`#locationsortable` controls. No grouped `#mainorgtable` was used. All23NSF ZIPs
were independently opened; exact Source/Total/blank-column totals, identifiers,
numeric values, money units and availability states matched saved facts. The
audit retained strict UTF-8/cp1252 source decoding, never lossy replacement.

The exact112,938keys/order equal the authenticated B38 metadata-only projection.
The wide table contains only those keys and declared numeric resource columns.
Independent case/whitespace-only annual-source name matching reproduced all
5,383accepted annual identity records across579raw sponsor names; ambiguous
annual IDs, parent/family/teaching-affiliation candidates and boundary-ineligible
campuses were not promoted. Independent bounded dated SQL reproduced all
38,514selected facts and every wide value, age and observed flag. Selected
availability dates and conservative period-end bounds are strictly earlier
than each checkpoint, with sourceFY earlier than prediction year. No rejected
NIH2007/2016fact or undated NSFyear entered the selected rows.

Final focused tests, same two files/command as above, exited0:
**42passed in3.34s**. The independent audit's first two preliminary executions
stopped on reviewer-harness assumptions (supplemental JSON was a list; parsed
2016column order differed). These were corrected only in the reviewer harness;
no source code, source facts, acceptance criteria or earlier artifacts changed.

### Source gaps and interpretation limits

- Acquired annual source scope is2003–18:16NIHpages and23NSFarchives across
  16years,126,132,926bytes. Normalized NIH facts cover **14years**, not16:
  2007failed direct-organization/location totals and2016has27negative source
  identifiers rejected by the exhausted positive-ID parser. Both remain
  excluded, with only eligible older facts carried forward. This does not
  repair/reset B41 or permit a fourth parser repair.
- The fresh direct-organization route is not the rejected Worldwide2006project
  workbook route. Accepted2006direct/location funding is$23,153,960,680 with
  55,239awards; the separate funding-mechanism tab is$191,115lower. This internal
  discrepancy is retained as a source flag, not silently reconciled by changing
  totals. The malformed and incomplete project workbook remains unaccepted.
- Strict source-vintage proof is absent: all strict coverage iszero and all
  strict values missing. The runner must skip that non-informative branch.
  NIH2003–15release dates use an explicitly labeled FYDec31policy assumption;
  accepted2017/2018have exact displayed release dates2017-12-20/2018-12-31.
  Current historical values are not asserted to be original historical bytes.
- Independent complete-page reading of the official NSF guide, PDFpages3/8/23,
  confirms HERD monetary values in USDthousands, historical-series corrections/
  retro-imputation, pre2010S&E versus2010+all-field scope, and combined-ID
  semantics. Guide body SHA-256:
  `1bf3a68d369f71ca1a923477bda9bab2e97a816dae178b1a06218c6fd4485f84`.
  This supersedes only the earlier raw-pilot units uncertainty. Values remain
  in reported thousands; NIH USD and awards counts remain distinct features.
  NSFactual institution period end staysunknown, with a separately labeled
  conservative calendar-year upper bound used for eligibility.
- NSF FY2010–16policy values use the conservative2018-12-31prior-release bound.
  NSF2017/2018and pre2010availability remain unknown. Therefore NSF2018cannot
  enter2018predictions, and no pre2010S&E value enters these fits.
- **There is no observed NSF value in any training fold.** All534NSFall-R&D
  observed rows (518medical-school observations are a subset/overlapping
  distinct metric, not an amount to add) occur in2019validation. This cannot
  demonstrate a learned NSF spending effect or validate a separate university
  spending model. The permitted institutional comparison is principally a
  NIH resource sensitivity, with NSF support limits prominently disclosed.

Checkpoint support counts below use all eligible target rows, not known-label
training/validation counts; no outcome reads were needed:

| Fold | NIH train | NIH validation | NSF train | NSF validation |
| --- | ---: | ---: | ---: | ---: |
| 2016 | 12,518 | 1,504 | 0 | 0 |
| 2017 | 14,022 | 1,519 | 0 | 0 |
| 2018 | 15,541 | 1,589 | 0 | 0 |
| 2019 | 17,130 | 1,601 | 0 | 534 |

Overall policy coverage is18,795rows: NIH18,731,NSFall-R&D534; overlapping
coverage is not additive. Unmatched names remain unknown. No source fact is
a trial budget, clinical drug identity or proof that funding causes completion.
No sealed holdout, real-data fit or tuning was performed in this evaluation.

## Prospective SEC staged-execution recovery judgment

Before any source assembly/data approval, coordinator proposed composing the
unchanged final B40 functions around immutable scoped/cache inputs, prioritizing
metadata for resolved CIKs rather than spending the3000-second metadata window
on all18,822fuzzy candidates. **Conditionally eligible as execution-orchestration
recovery, not a fourth parser/matching repair; no actual SEC data approval is
issued by this judgment.** Record rationale, scope, caps and the preserved
exhausted B40 history prospectively in the coordinator ledger.

Required conditions: unchanged module/POLICY/candidate thresholds/identity/date
rules; complete unchanged candidate generation and resolution; exact inherited-
alias/review ordering; reconciliation against all cached candidate submissions
and verified submissions for every final accepted CIK; recomputed needed CIK/
years; all needed CompanyFacts fetched serially only after the current worker
ends; unchanged fact normalization and feature-stage replay. New evidence may
naturally change a mapping/window through those frozen functions, never through
manual exceptions or family inference. Missing competitor reviews remain
unknown, not completed negative investigations.

A fresh immutable source manifest must bind the assembly script itself, scope/
authentication, index, reviews and every used submissions/facts byte. Merely
stamping the original module's code hash on an undocumented orchestration would
misrepresent lineage. Report candidate/review counts and
identity_review_complete=false distinctly from financial acquisition completion.
Use each final CIK's actual maximum checkpoint and retain all eligible earlier
periods; do not change period/unit/fiscal-year criteria. Exact independent
frozen-function replay of mapping, intervals, needs, facts and dated features
must pass before source/model approval.

No concurrent cache writers/fetchers, SEC access-stop evasion, old-output
mutation, relaxed timing, new identity rule, repair-budget reset, holdout access
or additional spending is permitted. Existing worker/task wall-clock/quota
bounds remain in force; orchestration is not an authorization to extend them.
If these requirements cannot be evidenced, retain the original source attempt
and use cache priming plus unchanged acquisition replay instead.

### Prospective orchestration code inspection and temporal hold

Inspected complete `harness/assemble_sec_sources_b43.py` and its tests before
network execution. Script SHA-256
`5a98df7dcc1058a1762251113973da2504f0c2307dfe57f9ea1783c53f4b2d90`;
tests SHA-256
`ab6dd12759c23a6d340d0c682827c52b2e33aeaadf6ab5a8b5113f3f9c64f853`.
Executed staged tests plus unchanged B40focused tests: exit0,
**36passed in6.52s**. No blocking orchestration-order/cache-lineage error was
found; acquisition-only execution was allowed, never SEC/combined model fitting.
The script preserves all-candidate generation, imported seeds, exact inherited-
alias/reconcile/review ordering, all initially cached candidate submissions,
metadata-completion fixed point, final dated CIK needs and one CompanyFacts
normalization per needed CIK. Dead-worker check, cache lock, access-stop/prior-
denial checks, quota/disk/wall caps and incomplete identity states are present.

**Temporal SEC feature approval remains on hold even if source_complete is
true.** `sec_mapped` is in both coverage and values feature sets and depends on
current official entity resolution, not availability of an earlier financial
filing. No inference from absent XBRL data or the minimum of a truncated recent
filing array establishes first-ever SEC coverage.

An authenticated actual-key replay of frozen code
`504b94c3ad46b24e93d53c8fe0c41fe29070a21c56c0fa1adb063576f2fea928`
found CIK1848940, `Biosplice Therapeutics, Inc.`, resolves exact/unbounded with
`submissions_checked_no_former_bounds`; cached submissions SHA-256
`625c082902a557509bffefc08ed27ec67a486bc1c29a9b8a077d24a54bb88c04`.
`dated_join` emitted `sec_mapped=1` for all13actual development targets dated
2014-03-26–2019-04-26, including NCT02095548version0. Empty synthetic facts were
used only to isolate that mapping flag; no absence-of-real-finance conclusion
was drawn. A primary SEC FormD search result reports year of incorporation2021:
https://www.sec.gov/Archives/edgar/data/1848940/000184894022000001/xslFormDX08/primary_doc.xml
The decisive filing bytes are queued through the coordinator's sole SEC client
after the running stage; no reviewer direct SEC HTTP was issued. Until those
bytes/hash and meaning are independently verified, this is a strong pending
counterexample, not a final hash-bound temporal FAIL verdict.

### Narrow upstream sponsor-vintage trace, not blanket invalidation

The modeled Biosplice name is literal in authenticated upstream core data,
not introduced by a B12/B38join. NCT02095548version0 has public date and first
post date2014-03-26, `is_obsolete=false`, and that same sponsor name in raw
core part00003(SHA-256
`c90aa38d77e6b55343293a91d736488d0a98afd41aa9653c9313de341a508f0c`).
B12exact key/date/name/source-file equality passed. All seven pre2024versions
0–6 for this NCT retain that name through2014–15. All13scoped targets select
version0with the same literal name. Authenticated `history_metadata` original
sponsor fields are null and `original_lead_sponsor_same=true` for these13rows;
it supplies no alternate Samumed name. Its two file hashes matched inventory:
`58be7c007663778eb0e35120cdfce997eb36558225231eef305072148e1425e2`
and `f454cbb215e94453a5c56d6d2842dbfd1ce20f5bca28c9ae6348979e05dade27`.

This establishes a possible upstream normalized-name/vintage dependency issue,
not its full extent or a local join defect. A verified contemporary registry
record and source-schema semantics are needed before adjudicating original
sponsor identity. Do not blanket-invalidate B33/B38 or unrelated design fields
from this case alone. Preserve their artifacts and distinguish retrospective
entity harmonization from historically public names. Only metadata columns for
these development IDs were projected; no outcomes/holdout were read. The first
trace command hit a reviewer-only Timestamp/date comparison error; explicit
date normalization produced the successful exact-source replay.

Coordinator's bounded official-registry UI observation is saved in
`data/processed/b43_registry_sponsor_ui_2026-11-30_v1/evidence.json`; this reviewer
read that saved evidence record, not the browser directly. It records
https://clinicaltrials.gov/study/NCT02095548?tab=history&a=1 with title
`Record History | ver. 1: 2014-03-24 | NCT02095548 | ClinicalTrials.gov`, and
the actual historical Sponsor/Collaborators section (not merely its current
header) showing Biosplice Therapeutics, Inc. Thus today's official history UI
also agrees with the archive's literal name. This further resolves the local
join concern, but does not prove the name was public in2014 or establish legal
continuity/CIKavailability. The upstream historical-name-normalization limit
remains separate from the pending SECfuture-registrant counterexample.

### Orchestrator repair1/3: isolated source-schema rejection

Coordinator reported stagedv1exit1 after143CompanyFacts responses: requested
CIK1400118 returned JSON `cik` as string`"0001400118"`, not the frozen required
integer. Raw body SHA-256
`b196862062bc5d3e4f2659f9880d0140a1d40367033eb37ba4c56ea7e86590c8`
is preserved; this is not an access-stop event. No data from that body is
accepted here and no type coercion or B40repair is authorized.

Prospective judgment: a freshv2orchestrator may record this individual source
`schema_rejected_unknown`, keep source_complete/acquisition_complete=false,
retain all target/identity rows, and continue other independent needed CIKs.
This is repair1/3for the genuinely new execution orchestrator, not a reset of
B40's exhausted identity/parser budget. Pin the earlier script/failure and
rejected source body/metadata. Per-source JSON/schema rejection handling must
be narrow; access stops/denials, quota/disk/wall limits, source hash/authentication
failures, identity reconciliation errors and global parser defects must still
propagate. Add focused continuation and propagation checks before executing.
The temporal `sec_mapped` gate remains unresolved and no SEC/combined fits are
approved by this execution-recovery judgment.

## Final completed SEC source/feature replay and temporal FAIL

The read-only [independent SEC audit](./b43_independent_sec_audit.py) completed
with exit 0. Its SHA-256 is
`530453b8bd0e55339da8c37daf43a8b884b243298000f2a2803cbaa4b6ca2d2d`.
Command, run from the repository root:

```text
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python phase-by-phase/harness/b43_independent_sec_audit.py
```

It verified 3,763 used body/metadata pairs and the authenticated source,
scope, feature and temporal-proof manifests; regenerated the full candidate
map; reproduced the frozen initial-resolution/inherited-alias/submissions/
reviewed-alias sequence; and exactly reproduced mapping, needed CIK-years,
all compatible source normalization, all selected facts and all SEC wide
columns. The 112,938 unique target rows and baseline design/sponsor columns
were unchanged. Every selected fact passed the strict filed-before-checkpoint
guard, USD/us-gaap checks and eligible-state check. No outcomes, holdout,
network requests or model fits were used. A reviewer-only relative-path
resolution assumption was corrected before this successful replay; no
production implementation was edited. The only successful-run warning was
a pandas future concat-dtype warning, not a failed assertion.

Final source manifest SHA-256:
`cabcf2b9cd5a38ec44b7403f4034739725e449d32defb6e37a946d377d7d53c6`.
Final feature manifest SHA-256:
`62d0981e4a94336bcf8478c02a3400a5dfdf7077167dd4025d8a718a7191e11c`.
Frozen B40 code remained
`504b94c3ad46b24e93d53c8fe0c41fe29070a21c56c0fa1adb063576f2fea928`;
actual staged execution script was
`1bd94415af829b25ae7864df7edf9f4d039954dbaba2e3d833fdb3f04b785f35`.

Actual partial collection: 603 resolved raw names/599 CIKs; 3,532 verified
submissions; all 569 needed CompanyFacts URLs accounted as 221 compatible,
339 authentic 404 and 9 strict schema-rejected unknown. There are 36,557
normalized facts, 21,896 eligible facts from 158 CIKs, and 19,246 selected
trial/concept facts. In the actual wide table 14,059 trials are SEC-mapped.
The 18,822 candidate-CIK queue still has 15,290 metadata unattempted.
Accepted metadata completeness does not imply candidate review completeness.
`source_complete`, `acquisition_complete` and `identity_review_complete`
are correctly false. The nine rejected bodies supplied no accepted facts;
the frozen strict schema gate was not coerced. This is engineering acceptance
of an authenticated partial source collection, not model-input approval.

The final temporal finding uses positive official evidence. Independently
parsed [official Form D](https://www.sec.gov/Archives/edgar/data/1848940/000184894022000001/primary_doc.xml)
identifies BioSplice Therapeutics, Inc., CIK 1848940, entity type Corporation,
year of incorporation 2021, previous issuer/EDGAR names None. Raw XML SHA-256:
`8d3fc930f9712ff9e971fa3ddd87da53d94d8d252f05ea9ca813ea3fb39390b4`;
proof manifest:
`87a9f9bd78fc3924c424e2f36e7a59db7d15e24c01910eb184766ed66ba47140`.
Actual final mapping SHA-256:
`9d58ecd8c8b8642ca4f7cbadc3ed6098a483cc8bf764c0c6b9961c093d8a824c`.

The actual exact-name mapping has no date bounds and assigns this legal CIK
to all 13 Biosplice version-0 trial keys from 2014-03-26 through 2019-04-26.
The actual final feature table gives all 13 `sec_mapped=1`, despite all their
financial-concept observed flags being zero. No supported legal predecessor
continuity authorizes this preincorporation assignment. This is not an
inference from absent XBRL or from a recent-filing minimum. Because
`sec_mapped` is a predictor in both SEC feature families and combined
families, the temporal-identity gate fails even without observed dollar
values on these rows. Stop the exhausted B40 model path: no fourth repair,
silent flag deletion or renamed feature task is authorized by this review.

The upstream sponsor-literal/UI trace above remains a separate source-vintage
limitation, not proof of blanket baseline invalidity. Retain the existing
baseline and institution artifacts. Formal final disposition and complete
counterexample keys are in the hash-bound
[decision.json](../data/processed/b43_sec_final_audit_2026-11-30_v1/decision.json).
