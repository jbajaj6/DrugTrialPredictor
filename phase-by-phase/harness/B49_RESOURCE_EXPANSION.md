# B49 all-trial resource expansion

Status: actual v2 failed independent geographic/sector-evidence matching review;
final authorized repair3/3 passes58focused tests and awaits fresh v3 replay.
Repair2 provenance is preserved. Acquisition has never run and remains on
hold. No B49 source/feature/model
approval or expanded-coverage result is claimed yet. Independent B50 review
must bind the exact final manifests/code/tests before resource fits.

## New authorized architecture

The B48–B50 amendment authorizes retrospective current-identity exact/probable
associations on all112938 inherited B38 first-public keys, without a phase,
linkage, resource-availability or arm requirement. This is not a fourth repair
of frozen B40/B41/B43. All old modules, raw snapshots, rejected artifacts,
manifests and decisions remain read-only. In particular the earlier strict
temporal SEC rejection and nine string-CIK rejections are not rewritten.

Source input projections contain no outcomes. B38 authentication and the six
baseline proposal pins run before target reads. Cached SEC official directory,
submissions current/former names, old documented aliases and official annual
NIH/NSF fact entities feed a sponsor-first crosswalk. Existing full CompanyFacts
histories are replayed at the actual final maximum accepted checkpoint; only
new accepted CIKs without a cached body/404 can trigger HTTP. No18822candidate
blanket metadata crawl occurs.

Exact means unique case/whitespace recorded-name agreement (or an inherited
previously documented alias), **not verified historical legal identity**.
Probable is separate: canonical punctuation/terminal-legal-suffix equivalence
or SequenceMatcher ratio>=0.94, a unique best entity with second-entity margin
>=0.08, and a shared distinctive token of at least4characters present in at
most16entities within the source partition. Canonical standardizations are
limited to univ→university and ctr/centre→center. Generic/control-only names,
collisions, insufficient margins and conflicting entities stay unknown. Scores
are deterministic string similarities, not calibrated identity probabilities.
Complete retrieved candidates and every decision remain audit tables. Retrieval
uses UNIONed hash equijoins plus a bounded rare-token index, not a name-OR
Cartesian product. Actual EXPLAINs are retained; blockwise nested joins fail.

Annual institutions are partitioned by source/fiscal year; aliases never erase
the real reported IDs or combined-campus exclusion. No parent-child totals are
summed. Three source-supported exceptions were prospectively authorized before
new coverage was inspected, and all remain probable:

- M.D. Anderson Cancer Center → direct NIH578407/NSF003657; the official1988
  full-name history supports abbreviation. Never the Orlando NIH entity.
- Washington University School of Medicine → NIH9083901/NSF002520 as a current
  school-to-university **resource proxy**, not identical entities/school spending.
- Massachusetts General Hospital retains direct NIH4907701 where matched;
  only NSF Harvard002155 may be a teaching-affiliation **resource proxy**. No
  Harvard NIH substitution or direct-plus-parent sum.

Each exception verifies cached official body SHA, actual supporting excerpt,
an eligible independently reported annual boundary and no competing accepted
entity. Evidence/proxy relationship and application/rejection reason are
retained in the dedicated relationship-review table. Kimmel403 remains blocked;
no new request or alternate-domain workaround is attempted.

## Amounts, dates and missingness

Financial normalization and dated selection reuse unchanged B40 functions:
USD/us-gaap, compatible10-K/10-Q instant concepts and annual300–400day10-K
flows, end<=filed, filed strictly before each checkpoint, latest eligible
endpoint/filing and explicit same-date conflict handling. Ratios require
matching currency/endpoint and positive assets. Quarterly/YTD/non-USD/foreign
taxonomies retain their original unknown/ineligible reasons; no invented0.

Only the new adapter may accept an ASCII decimal string CIK of1–10digits if
its positive integer value exactly agrees with the requested ID. It records
the original value/type and normalization method; negatives, booleans, floats,
whitespace/sign/exponent/Unicode-digit strings and mismatches are rejected.
Thus compatible old raw bodies can create **new B49 facts**, never mutate an
old rejection or claim it had previously passed. Schema/404/unattempted remain
explicit unknown-source states.

Institution measures remain separate NIH received awards/USD and NSF R&D
expenditures/USD-thousands with original units retained in the fact source.
Predictors use separately named signed-log quantities and ages. Only the
existing qualified annual-release-policy branch is used: available_date and
source-period upper bound strictly precede checkpoint, sourceFY<trialyear,
carry any earlier eligible acquired year. Revised/current historical values
are not represented as original vintage. NSF FY2018 has no invented2018
publication date. Strict original-vintage approval remains false; no learned
NSF effect claim is authorized by sparse/no training support.

## Interface and reproduction

Run from `phase-by-phase/` in the approved project Python/network context.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m pytest tests/test_all_trials_resources_b49.py -q -p no:cacheprovider
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m phase_by_phase.all_trials_resources_b49 plan --out data/processed/b49_plan_2026-11-30_v1
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m phase_by_phase.all_trials_resources_b49 acquire --plan data/processed/b49_plan_2026-11-30_v1 --out data/processed/b49_sources_pilot_2026-11-30_v1 --cache data/raw/b49_sec_cache_2026-11-30_v1 --max-new-downloads 5
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m phase_by_phase.all_trials_resources_b49 features --plan data/processed/b49_plan_2026-11-30_v1 --sources data/processed/b49_sources_pilot_2026-11-30_v1 --out data/processed/b49_features_pilot_2026-11-30_v1
```

After independent actual-pilot authorization, full acquisition drops only the
five-new-download pilot cap and uses fresh output directories, same immutable
new-cache records (including its404journal) and exact unchanged plan/code:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m phase_by_phase.all_trials_resources_b49 acquire --plan data/processed/b49_plan_2026-11-30_v1 --out data/processed/b49_sources_full_2026-11-30_v1 --cache data/raw/b49_sec_cache_2026-11-30_v1
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m phase_by_phase.all_trials_resources_b49 features --plan data/processed/b49_plan_2026-11-30_v1 --sources data/processed/b49_sources_full_2026-11-30_v1 --out data/processed/b49_resources_full_2026-11-30_v1
```

The coordinator executes actual plan/acquisition/features; the builder does not
self-approve or train. HTTP inherits frozen SECClient.get: identified contact,
verified TLS, official HTTPS hosts, serial<=2requests/sec, bounded requests,
stop on401/403/407/429 or network access failure. All inherited/new access-stop
files and denial journals are checked before using a fresh cache; a new cache
is not a denial workaround. Existing/new404evidence is reused rather than
retried. Acquisition enforces3600seconds, live quota monitoring and8GiBdisk;
DuckDB uses2GiB/2threads/zero spill. Additional spend$0.

Final kind `B49_resources` has exact B38 `input_keys_sha256`, code/policy/input
lineage and every output SHA. `exact_features.parquet` and
`exact_probable_features.parquet` each contain only exact KEYS plus numeric
`b49_` modelallowlisted columns. `feature_groups.exact/exact_probable` enumerate
those columns; the latter replaces the branch, not an additive double-count.
Raw source amounts/IDs, names, candidate scores, relationship metadata and
selected-fact provenance remain separate. Manifest flags explicitly declare
identity_retrospective=true, institutional_policy_only=true and
original_vintage_approved=false. Coverage comparisons retain all112938 keys
and report old158eligibleCIKs/4252numerictrials versus actual new coverage,
new histories, recovered string-CIK sources, selected facts and unknown states.

## Executed checks so far

Focused initial29tests passed exit0/3.75s; equijoin update29passed/2.91s;
latest evidence-exception implementation29passed/1.77s. Fixtures cover unique
exact, distinctive canonical probable, alias-count collapse, generic/three-
letter controls, exact conflicts, near-margin rejection, annual entity
boundaries, raw hash tampering, inherited access stops/denials, decimal-CIK
positives/negatives, strict financial same-day exclusion, replacement branches
and institution availability/combined-boundary controls. These are synthetic
checks, not actual-source acceptance. Actual commands, hashes, counts,
resource evidence and B50 dispositions will be appended as executed.

## Actual cache-only plan checkpoint

The coordinator executed plan under existing supervisor task B49_RESOURCE_PLAN,
attempt1, output `data/processed/b49_plan_2026-11-30_v1/`, log
`data/processed/b49_supervisor_2026-11-30_v1/plan_attempt1.log`. Actual plan
completed in66.7944seconds; its full B49 output-hash verification exited0.
Coordinator live quota was25%USED. Both actual retrieval EXPLAINs contain hash
joins and no BLOCKWISE_NL_JOIN. This is executed bounded retrieval, not merely a
proposal to avoid the Cartesian name scan.

| Plan result | Count |
| --- | ---: |
| Retained first-public trial keys | 112938 |
| SEC exact / probable / unknown sponsor names | 581 / 744 / 11362 |
| Accepted needed CompanyFacts CIKs | 1303 |
| Needed verified cached bodies / known404 / missing URLs | 225 / 326 / 752 |
| Verified cached submissions used | 3532 |
| Institution annual exact / probable / unknown decisions | 5333 / 1819 / 373458 |
| Evidence-exception annual rows accepted probable | 76 |

These are association/acquisition-need counts, not financial observations,
verified legal entities, false-match rates or model-ready approval. Unknown
institution decisions count sponsor×source-year partitions, not unique failed
organizations. All76evidence exceptions remain typed direct alias or proxy in
the relationship table. No new HTTP request occurred in this cache-only plan.
One pandas FutureWarning about empty/all-NA concatenation was emitted; no
runtime failure or source coercion followed.

| Frozen object | SHA-256 |
| --- | --- |
| B49 plan manifest | `c7261be43c4a51231265b5d6c9987291345f8ae52e6d1b0799470edef6fcc477` |
| B49 product code | `7f7b38088127dcb27596484c5c401945feef8d2bc83485df2a8fc90f8d2d75c8` |
| B49 focused tests | `57bf9c82f0a8f28879542fae44a6434b2a137dcaac4b2108133db75774edae3e` |
| Unchanged B40 module | `504b94c3ad46b24e93d53c8fe0c41fe29070a21c56c0fa1adb063576f2fea928` |

Product/test files are frozen during coordinator execution. Scoped
`git diff --check` exited0. One sandboxed `shasum` diagnostic aborted134 because
the macOS Perl runtime was blocked; corrected standard-library hash diagnostics
exited0. This diagnostic did not change outputs or consume a product repair.
No acquisition/model gate is self-issued.

## Independent v1 rejection and targeted repair1/3

Before any new HTTP acquisition, B50 found an unsupported association: sponsor
Zhu Weiming (OTHER; targets NCT01820247/NCT02044952/NCT04160325) was accepted
probable to personal filer ZHOU WEIMING/CIK1975386 at similarity0.956522 on shared
given-name token Weiming. Multiple exact personal-filer labels (Lin Chen,
Jun Zhang, Wang Hua, Ming Zhao, Yang Tao, Jing Chen, Jing Liu, Jian Li and
Jun Wang) demonstrated that this is a general source-type/context problem,
not merely a typo threshold issue. V1 plan/manifest/candidates and its evidence
are preserved; no downloaded source or model ever used those associations.

The coordinator authorized repair1: exact **and** probable matches now require
organizational context from an official organizational/legal/institution label
for the same entity ID, including other official aliases for that same CIK.
Bare personal/noncorporate labels without such context are unknown with reason
`no_official_organizational_context_person_or_noncorporate_unknown`; all
candidates remain retained. Context label, supporting URL and body SHA are
explicit audit fields. Context cannot be borrowed from a similarly named
different CIK. No OTHER-class blanket ban or broad near-spelling ban is added.
The user explicitly permits sensible typo/alias probable matches; all frozen
0.94similarity/0.08margin/DF16distinctiveness thresholds remain unchanged.

Bare corporate brands such as Amgen/Pfizer can retain context from their same
CIK official organizational aliases; sensible corporate typos remain probable.
Lifespan→LIFESPAN INC and Renovo→ReNovo, Inc. remain name-only, unverified
associations, not proven false or independently validated entities. All
accepted crosswalks carry a name-only/cross-domain collision risk qualification;
source-supported institution exceptions retain their distinct alias/proxy risk.
Current identity is retrospective, not historical legal proof.

Repair1 latest focused command (same test command above): exit0,
**42passed/3.25seconds**. New negative fixtures cover the actual typo and nine
personal exact examples; positive fixtures cover same-CIK organizational alias
context and sensible company typo; another fixture rejects borrowing context
from a different CIK. Product/test files are frozen before fresh v2 execution:

| Repair1 frozen object | SHA-256 |
| --- | --- |
| B49 product code | `ebd51c205881835163bc507f5b06ca1a634ed4d82567be81d163c49e78c73e57` |
| B49 focused tests | `3977243c7aa1cd373ccab6b805a74d575c2d64fc9d9ecca986ef3d586cecd692` |

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m phase_by_phase.all_trials_resources_b49 plan --out data/processed/b49_plan_2026-11-30_v2
```

All subsequent pilot/full commands must use this freshly reviewed v2 plan and
fresh output directories, never reuse the rejected v1 plan with new code.
Independent actual repaired-plan/pilot approval remains required before HTTP.

## Executed v2 and authorized audit-lineage repair2/3

Coordinator v2 plan exited0 (wrapper149.269seconds), preserved manifest SHA
`096de107cc41e05535d863c40360d3184f5073c4a6c477dd01b95a020b0b2fd6`.
All112938keys remain. SEC554exact/738probable/11395unknown,1270neededCIKs:
222cached bodies,305known404 and743missing URLs. Institution annual decisions
are5217exact/1788probable. These still are association/source-need counts, not
observed amounts or approval. B50 reviews repaired context separately.

Before any acquisition, independent review confirmed an audit-lineage gap:
inherited journal SHA alone did not bind new404response states, and new
success metadata did not expose raw body/metadata file paths and metadata SHA.
The coordinator authorized this audit-only completion as **repair2/3**, not a
hidden preflight change. Product edits began only after v2 manifest was written;
all v1/v2 outputs remain unchanged.

Repair2 preserves the exact same HTTP client, access guards, rate, acquisition
scope and matcher thresholds. Successful fresh responses now verify actual URL,
body bytes/body-file SHA and on-disk metadata, exposing body file, metadata file
and metadata SHA in the used-source inventory. Immutable inherited requests and
fresh before/after request journals are copied into the fresh source output.
The final fresh journal must extend its initial prefix; inherited bytes cannot
change during isolated acquisition. Every404state must match a real404record
for its exact URL in a pinned snapshot and receives snapshot path/SHA, line
number, exact record-line SHA and HTTP404status. Missing404evidence fails closed.
Unattempted/schema-unknown states do not acquire invented404 evidence. Final
source-state files are written once after these bindings; separate provisional
progress files preserve interrupted execution evidence without masquerading as
final bound states.

Latest focused command exit0: **46passed/2.74seconds**. Added fixtures verify
success paths/hashes, body tampering and metadata-URL mismatch rejection,
actual immutable404record binding, changed404→200 rejection and no promotion
of unattempted sources. New frozen code/test hashes:

| Repair2 frozen object | SHA-256 |
| --- | --- |
| B49 product code | `f260cacd1df89b975d374850f28b63aed02ec428d1a561ef5d3dca6762f2aabd` |
| B49 focused tests | `fa67524cbcc812b7da2e4634ae6b6121c6b3d47f3a30439d512d4de8041667c4` |

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m phase_by_phase.all_trials_resources_b49 plan --out data/processed/b49_plan_2026-11-30_v3
```

Subsequent pilot/full commands must bind v3 plan (not v1/v2), fresh output
directories and this exact code. All prior command blocks remain an honest
history, not permission to use rejected old plans. No HTTP or fits occurred
during either repair. Independent actual v3 plan/acquisition approval pending.

## Final authorized matching repair3/3

B50 actual v2 inspection found Western Michigan University→Eastern Michigan
University (NSF002259 and NIH2281901), similarity0.962963 with margins0.090236
and0.111111: explicitly opposing geography without affiliation evidence. It
also found AXIM Biotechnologies→AM Biotechnologies and ZZ Biotech→Z Biotech
whose only shared retrieved term was a generic sector word. These are source
association failures, not evidence that thresholds should be tuned for coverage.
The coordinator authorized **final repair3/3** before any HTTP acquisition.
V1/v2 remain preserved; repair2 immutable source/journal bindings are unchanged.

Generalized controls, not named-entity blacklists:

- Normalize explicit cardinal/intercardinal adjectives (eastern→east,
  western→west, northern→north, southern→south and corresponding compounds).
  Conflicting nonempty directional qualifiers reject the candidate label.
- Different explicit institution campus/at qualifiers, or different nongeneric
  branch tails following a shared institution stem, reject the candidate.
  A single-character typo in one qualifier token is not treated as affirmative
  geographic contradiction; unchanged similarity/margin controls still apply.
- Biotech/biotechnologies/biotechnology, bioscience(s), diagnostic(s), biologic(s),
  pharma/medtech and related sector-only terms cannot be distinctive evidence.
  Geographic direction words are also not rare-entity evidence.

Candidate-level conflict flags and all retrieved alternatives remain in audit
tables. A genuinely exact, nonconflicting official alias for the same ID can
support a match despite another label's conflict; no cross-entity or parent
override is inferred. The three separately evidence-bound institutional
exceptions remain direct alias/proxy relationships, not spelling-only legal
identity assertions. Similarity0.94/margin0.08/DF16 remain unchanged.

Final focused command exit0: **58passed/11.96seconds**, covering actual
Western/Eastern NIH/NSF counterexamples, generalized north/south/intercardinal
and campus conflicts, AXIM/AM and ZZ/Z sector-only negatives, sensible corporate
typos, same-entity official aliases and the prior source/timing/context checks.
The first repair3 test attempt had57passes/1failure: a newly written positive
Biotechnologies/Biotechnology fixture did not meet the unchanged0.94similarity
threshold. The positive fixture was corrected to Diagnostic/Diagnostics; no
production threshold was weakened or source failure hidden.

| Final frozen object | SHA-256 |
| --- | --- |
| B49 product code | `7eedba05a3509350c16690be75f8cf2bd5c095ed4667620b14dbb0fb19336296` |
| B49 focused tests | `78c21c116883034156297e61afd569085dc270a340fbf7f93ab5e0679fd4af1f` |
| Unchanged B40 module | `504b94c3ad46b24e93d53c8fe0c41fe29070a21c56c0fa1adb063576f2fea928` |

Only after B50 records v2 rejection does the coordinator run the fresh v3
command above with these final hashes. No v3 plan or source acquisition was
executed by the builder. All three targeted repairs are consumed. Any remaining
real-data failure after final evaluation blocks this resource route with its
precise evidence; it does not authorize a fourth repair or budget reset.
