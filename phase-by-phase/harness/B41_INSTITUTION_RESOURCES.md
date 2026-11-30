# B41 institution resources — execution handoff

Status: work in progress; no acceptance or real-source coverage claimed.
Only B41 module, tests, this handoff and fresh ignored b41 outputs are owned.
Shared ledger/state/README, B40 and B35 remain untouched. Coordinator should
copy the execution evidence below into the shared ledger; this builder cannot.

## Prospective implementation rules

No model. Authenticate all six NIH/SEC expansion baseline pins before any target
projection. Use only seven target identity/sponsor/phase columns; never project
completion labels or source outcomes. Store resource sidecars keyed by exact
NCT/version/checkpoint; inherited baseline remains byte-identical. Scope uses
2 GiB, two DuckDB threads and zero allowed spill. Acquisition window is the two
prior fiscal years for each cohort prediction year, unioned before requests;
this does not assert publication timing and earlier carry below the 2003 floor
is an explicit gap. NIH and NSF facts remain separate, with unconverted reported
units, source fiscal periods, raw row keys, source hashes and revision flags.

Strict features require exact documented publication and proven original
vintage; policy sensitivity permits documented annual release bounds and
explicitly flagged current revised values. Both exclude same-day release,
future source period and current prediction FY totals. Annual-year evidence
uses December 31 as latest possible bound. Name similarity only retrieves
candidates; evidence and historical validity are required to accept identity.
Family features are separate channels, never hospital-plus-parent sums.

## Execution record (2026-11-30)

- Read AGENTS, structured-trials, execution/state/recovery, B41 prompt,
  parallel contract and top ledger amendment. No shared document edits.
- Baseline authentication: six SHA-256 pins matched, exit 0. Metadata schema
  inspection only, no label-value query. Python 3.12.6 / DuckDB 1.5.5.
- Actual direct NIH request, urllib/certifi/25-second bound, exit 0 for the
  diagnostic wrapper but request failed `URLError(gaierror(8, 'nodename nor
  servname provided, or not known'))` after 0.03724 seconds. Exact URL, filters,
  request headers and timestamp preserved in
  `data/raw/b41_access_2026-11-30_v1/request.json`. No successful body or response
  headers existed. No retries, CLI alternatives or paid fallback.
- Initial focused command: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src
  ../.venv/bin/python -m pytest tests/test_institution_resources_b41.py -q
  -p no:cacheprovider`, exit 0, 37 passed in 1.40 seconds.
- Initial scope command: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src
  ../.venv/bin/python -m phase_by_phase.institution_resources_b41 scope --out
  data/processed/b41_scope_2026-11-30_v1`, exit 1: DuckDB BinderException,
  `Unexpected prepared parameter. This type of statement can't be prepared!`
  Empty v1 directory preserved. Repair 1/3: replace parameterized CREATE VIEW
  with DuckDB relation projection; no scientific change or upstream invalidation.
- Independent evaluator launch failed before starting: thread-store error
  `failed to load model context ... invalid thread-store request: no rollout
  found`. No independent verdict exists. B41 cannot self-accept.

Further results, hashes and root-run commands will be recorded below.

## Observed delivery and gaps

**BLOCKED/PARTIAL. No successful NIH/HERD acquisition, no independent acceptance,
no model and no claim of full or nonempty resource coverage.** Direct CLI HTTPS
failed DNS resolution. A second evaluator-launch attempt failed with the same
thread-store error before any reviewer ran. No network retries or alternative
CLIs were used. The source pilot imports the original failed request as evidence
instead of issuing another request. Both pilot and blocked replay intentionally
return exit **2**, not a success code for resource acquisition.

| Executed artifact | Observed count |
| --- | ---: |
| Retained exact NCT/version/checkpoint rows, each policy | 112,938 |
| Raw sponsor names (not verified organizations) | 12,687 |
| Distinct sponsor/date/year scope rows | 98,146 |
| Sponsor/class/prediction-year/source-FY/source needs | 133,892 |
| Required acquisition FY window | 2003–2018 |
| NIH funding/award fact rows downloaded | 0 |
| HERD/Academic R&D fact rows downloaded | 0 |
| Verified annual source-entity matches | 0 |
| Numeric strict resource features / policy resource features | 0 / 0 |
| Access-failed trial rows, each policy | 112,938 |
| Exact-key differences from inherited targets, each policy | 0 |
| Prediction-year/class/phase/match/assumption/basis funnel cells, each policy | 529 |
| Official-history research candidates | 4 |

The research candidates concern four raw sponsor names covering 2,722 target
rows. This is **review-queue scope, not verified resource coverage**. They record
MD Anderson's institutional-name history, MGH's Harvard teaching affiliation,
Kimmel's Johns Hopkins component relationship, and Washington University's
medical school. Raw names, retrieval canonical names, local *candidate* keys,
official evidence URLs, relationship explanations and unresolved validity are
saved. No NIH IPF, annual catalog key or historical reporting boundary was
invented. MGH/Harvard is explicitly an assumed-family candidate pending dated
boundary evidence; hospital awards must remain separate.

All retained rows remain access-failed in both policies, including these sponsor
classes: OTHER 60,180; INDUSTRY 45,957; NIH 2,540; OTHER_GOV 1,890; NETWORK 1,377;
FED 644; INDIV 248; UNKNOWN 101; AMBIG 1. Phase totals remain MIXED_OTHER 39,911;
PHASE2 29,704; PHASE3 19,576; PHASE1 19,343; MISSING_PHASE 4,404. No class/phase is
filtered out. The by-year tables retain all 2005–2019 checkpoints.

The two-prior-FY acquisition scope covers conservative lagged annual releases
and one earlier carry. It does not establish an exhaustive original-vintage
archive or justify same-FY values. Earlier eligible years below FY2003 and any
same-calendar-year release that might be individually documentable are explicit
scope gaps, not zero funding. No full needed-year replay was attempted because
source acquisition/pilot review did not pass. FY2006 is only the proposed pilot.

## Files and grains

- `data/raw/b41_access_2026-11-30_v1/request.json`: original actual request,
  query filters, request headers, UTC time, elapsed time and exact DNS error.
  No response/body/header evidence existed; none is fabricated.
- `data/processed/b41_scope_2026-11-30_v2/`: six authenticated baseline hashes,
  `target_keys.parquet` (the seven-column projection), `sponsor_scope.parquet`,
  `sponsor_date_needs.parquet`, `entity_year_needs.parquet`, counts and manifest.
  The empty failed scope-v1 directory is preserved.
- `data/raw/b41_source_pilot_2026-11-30_v1/`: frozen copied access-failure record
  and acquisition manifest pointing to the scope manifest. This is an access
  cache, not a downloaded annual source cache.
- `data/processed/b41_blocked_features_2026-11-30_v2/`: preferred resource
  sidecars, empty NIH/HERD fact and identity/affiliation schemas, identity-review
  queue, separate strict/policy trial features and coverage funnels. Successful
  row retention is not a real-source feature pass. Earlier v1 is preserved.
- `data/processed/b41_execution_evidence_2026-11-30_v1/`: official-source research
  candidates/findings, baseline reauthentication, code snapshot, initial test
  collection failure, harness check and exact-key check. Its fixture snapshot
  was renamed to `focused_fixtures.py.txt` after pytest collected the original
  `test_*.py` filename. The old manifest describes the pre-rename checkpoint;
  use the final validation index for the relocation and later-added logs.
- `data/processed/b41_validation_2026-11-30_v1/`: final test log, bounded replay
  log/resource metrics and final hash index. Existing scope/raw/feature manifests
  are verified independently; the superseded snapshot-name entry is not used as
  evidence of a successful source stage.

Normalized fact grain is `(source, entity_key, source_fy, metric, source_row_key)`.
Duplicate source organization/location rows remain separate and become ambiguous
before aggregation; no website totals are silently summed. Eligible facts require
an unambiguous entity/FY/metric. NIH funding and award counts are distinct metrics.
HERD medical-school, life/health-field, total and funding-source metrics need
separate reviewed column definitions. The parser never substitutes one for another.

Trial feature grain is exact target key × source/entity/metric × channel. A trial
without any eligible fact still has a row. Channels are `direct`,
`university_family` and `assumed_university_family`; no channel values are summed.
The assumed channel is value-ineligible under strict policy. Resource sidecars
reference the unchanged inherited baseline rather than copying labels/design.

## Column and provenance guide

| Columns | Meaning and guard |
| --- | --- |
| `nct_id`, `first_public_nct_version`, `first_public_date` | Exact authenticated inherited key/checkpoint, retained without filtering |
| `lead_sponsor_name`, `sponsor_key`, `lead_sponsor_class`, `phase_category` | Inherited grouping metadata only; no labels/status/results projected |
| `raw_name`, `canonical_name`, `entity_key`, `nih_ipf` | Raw sponsor, retrieval normalization, local source key, real NIH IPF only if evidenced; similarity cannot verify identity |
| `source_name`, `city`, `state`, `country`, `source_row_json` | Source spelling/location and raw row; shared name/city does not prove one institution |
| `match_method`, `confidence`, `evidence_url`, `evidence_sha256`, `valid_from`, `valid_to` | Reviewed method, document lineage and historical interval; overlapping verified aliases are rejected |
| `institution_level`, `rollup` | Direct/source-reported boundary vs parent/ambiguous duplication; unresolved rows never become aggregates |
| `source_fy`, `source_period_start`, `source_period_end` | Fiscal label and actual period; NIH federal FY is explicit, institution-specific HERD dates remain unknown unless present |
| `available_date`, `available_year`, `date_basis`, `availability_evidence_url` | Exact release or explicitly assumed annual-release latest date; never FY-as-publication-date or Last-Modified-as-release |
| `vintage_state`, `revision_flag`, `imputation_flag` | Current downloaded historical series remain unverified/revision-prone; source flags retained |
| `metric`, `value`, `reported_unit`, `funding_source`, `field`, `mechanism`, `arra_excluded` | NIH awards received vs NSF R&D expenditure, separate measures and unconverted reported units (`USD`, `USD_thousands`, `awards`) |
| `source_url`, `raw_sha256`, `source_row_key` | Source/filter URL, exact cached bytes and source table/member/row locator |
| `resource_state` | Observed, explicitly reported confirmed-zero, unknown, unmatched, no eligible fact, or access-failed; absence never creates zero |
| `source_age_years` | Prediction calendar year minus carried eligible source FY, not precise elapsed fiscal-period age |
| `feature_policy`, `channel`, `affiliation_assumption`, `resource_source` | Keep strict/policy and direct/family/assumed views separate |

Strict joins require `documented_exact_release`, proven original vintage and a
release strictly before the checkpoint's calendar date. Current revised historic
files cannot enter strict simply because their fiscal label is old. The source
cleaner never automatically upgrades them to original vintage. Policy joins can
use `annual_release_policy` only with document-backed release-year evidence;
December 31 is the explicitly assumed latest bound. This is a sensitivity, not
proof of original archive availability. Both views exclude future source periods
and current prediction-FY full totals. Unknown release evidence leaves values
missing. Explicitly reported zero awards can coexist with nonzero funding.

## Repair and verification continuation

- Scope repair 1/3 passed: the same scope CLI with fresh output
  `data/processed/b41_scope_2026-11-30_v2`, exit 0, 0.391675 seconds.
- Strengthened source-namespace fixture exposed a duplicate-match key missing
  `source`: 36 passed / 1 failed in 1.18 seconds. Repair 2/3 added source to the
  reviewed match key and source-restricted direct joins. A verified NIH match
  cannot route a separate NSF catalog identity by accident. Focused checks then
  passed 37/37 in 1.12 seconds; expanded checks passed **42/42 in 1.51 seconds**.
- `acquire-pilot --scope data/processed/b41_scope_2026-11-30_v2
  --access-evidence data/raw/b41_access_2026-11-30_v1/request.json
  --out data/raw/b41_source_pilot_2026-11-30_v1`: exit 2, 0.008147 seconds,
  `BLOCKED_DNS`, no additional request.
- `blocked-replay --scope data/processed/b41_scope_2026-11-30_v2
  --cache data/raw/b41_source_pilot_2026-11-30_v1
  --out data/processed/b41_blocked_features_2026-11-30_v1`: exit 2,
  1.315679 module seconds, intentionally `BLOCKED/PARTIAL`; both exact key sets
  equal the inherited set and both have zero nonnull values.
- Repair 3/3 concerned **evidence snapshot discovery**, not source/scientific
  changes: the initial whole suite exited 2 with a pytest import-file mismatch
  because the copied fixture filename under ignored data was discoverable.
  Renamed that local code snapshot to a text suffix; preserved the failed log
  and old manifest. No test skip, collection configuration, old module, source,
  label or acceptance criterion was changed.
- `PYTHONDONTWRITEBYTECODE=1 ../.venv/bin/python harness/check.py`: exit 0/PASS.
  Exact relational `EXCEPT` checks in both directions: exit 0, zero key differences
  for both views; each has 112,938 rows/unique NCTs and zero nonnull values.
- Instrumented identical blocked replay into fresh `..._v2`: child exit 2,
  wrapper exit 0 (the expected partial result was measured), 2.38745 seconds,
  peak child RSS **508,297,216 bytes** on macOS, 1.396673 user / 0.356746 system
  CPU seconds, zero requests, prior caches reused, zero allowed DuckDB spill.
  This measures the real key replay, not network/full acquisition performance.

No repair budget remains. B35's two existing failures and exhausted budget are
not repaired or renamed. No source/feature/matching gate is relaxed. A later
combined financial/institutional model remains a separately frozen experiment.

## Exact coordinator/root-run continuation

Run from `phase-by-phase/` with network access restored. These create fresh
outputs; change only the new run suffix if a directory already exists. Do not
re-run the failed restricted-shell URL using another CLI. The root/coordinator
must retain its existing runtime/quota supervision (3600 seconds, $0, 7% reserve,
10% conservative threshold); no model or paid inference is part of B41.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m pytest tests/test_institution_resources_b41.py -q -p no:cacheprovider

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m phase_by_phase.institution_resources_b41 acquire-pilot --scope data/processed/b41_scope_2026-11-30_v2 --out data/raw/b41_source_pilot_root_2026-11-30_v1

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m phase_by_phase.institution_resources_b41 inspect-cache --cache data/raw/b41_source_pilot_root_2026-11-30_v1 --out data/processed/b41_schema_root_2026-11-30_v1
```

If acquisition fails, retain its headers/body/error/status and stop; do not
fabricate tables or try paid alternatives. Downloaded HTML/ZIP is initially
`downloaded_unvalidated`, never automatically a valid annual. NSF legacy URL
candidates may redirect/change: the byte/ZIP/schema inventory must verify them.
The current generic CSV parser needs a year-specific mapping from the official
codebook; no undocumented HERD variable names were guessed. The official IPF
lookup is cached as an XLSX source when accessible; automated IPF linkage from
that lookup is not implemented/validated, so evidence-reviewed IPFs remain a
manual source-review dependency. Current catalog/correction pages do not prove
historical exact release dates.

Source review is an explicit missing dependency, not another claimed completed
acquisition. A reviewer creates a **fresh ignored B41** JSON file containing:

- `raw_manifest_sha256`, `reviewer`, and `evidence_documents` listing locally
  cached document `body_file`, `url`, `sha256` (verified against the cache).
- `sources`: `cache_key`, `kind`, `source_fy`; NIH needs explicit flat
  `table_index` and validated `page_evidence` (`page`, `total_pages`, `row_keys`,
  body `sha256`, `state=validated`). Multi-page ambiguity fails closed rather
  than pretending completeness. HERD needs `schema` with CSV member/name/id/year
  columns, each metric's column/units/field/funding-source/imputation column,
  institution boundary and pinned official dictionary URL/hash.
- Optional `releases`: source/FY, available year/date, exact vs annual-policy
  basis, evidence URL/hash, with annual-bound assumptions recorded explicitly.
- `identity_matches` using the match columns above and explicit `source` namespace,
  plus separately reviewed `affiliations`; no candidate-only similarity may
  become verified. Source keys and institution levels must exist in parsed facts.

After creating actual evidence-backed review JSON, use these unchanged commands
with that file path (the placeholder denotes a required real review file):

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m phase_by_phase.institution_resources_b41 clean --cache data/raw/b41_source_pilot_root_2026-11-30_v1 --review data/processed/b41_source_review_root_2026-11-30_v1/review.json --out data/processed/b41_clean_pilot_root_2026-11-30_v1

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m phase_by_phase.institution_resources_b41 replay --scope data/processed/b41_scope_2026-11-30_v2 --facts data/processed/b41_clean_pilot_root_2026-11-30_v1 --out data/processed/b41_features_pilot_root_2026-11-30_v1
```

Obtain an independent source/identity/availability/coverage review before scale.
`acquire-full` requires a review gate JSON with `verdict=PASS_REAL_DATA_CHECKS`,
`independent_reviewer`, and `pilot_manifest_sha256` matching the actual raw pilot.
It reuses pinned pilot bodies/metadata instead of requesting the same year again.
No such passing gate exists in this run.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m phase_by_phase.institution_resources_b41 acquire-full --scope data/processed/b41_scope_2026-11-30_v2 --pilot data/raw/b41_source_pilot_root_2026-11-30_v1 --gate data/processed/b41_source_review_root_2026-11-30_v1/independent_gate.json --out data/raw/b41_full_root_2026-11-30_v1
```

Then inventory/review/clean/replay the actual needed-year cache with fresh output
paths, retaining unsupported years and unmatched institutions as unknown. Only
the coordinator may update shared ledger/state/README and accept or assign new
work; this builder supplies execution evidence without changing shared status.

## Final observed checks

The repaired whole-suite command `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src
../.venv/bin/python -m pytest -q -p no:cacheprovider` exited **1**:
**836 passed, 2 failed, 5 warnings in 82.42 seconds**. Both failures are the known
B35 `UnboundLocalError` at `checkpoint_audit`, tests
`test_checkpoint_strata_are_audit_only_and_month_aware` and
`test_all_missing_metadata_and_text_retains_unknowns`. No B41 test failed.
This is the observed concurrent workspace suite, not a B40 acceptance verdict.
The earlier collection failure remains preserved separately.

Final six-pin reauthentication, retained-key/cache checks, source ownership
status and whitespace checks are indexed in
`data/processed/b41_validation_2026-11-30_v1/manifest.json`. The final index also
pins this guide, the module, fixtures, all successful B41 stage manifests and
the byte-identical relocated fixture snapshot. No final holdout, source results,
readiness gate, original report, B40 artifact or B35 implementation was changed.

The root/coordinator handoff is ready; **acquisition, annual identity matching,
full needed-year source replay and independent acceptance remain blocked**.
The implementation and synthetic/key-only evidence are not promoted to a
real-data source or model pass. Three recorded repair rounds are retained;
no automatic relaunch is authorized by this handoff.
