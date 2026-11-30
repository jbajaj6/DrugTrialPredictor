# B52: earlier-public Phase 1/2 candidate evidence

## Delivery and boundary

Executable **data-stage delivery**, not a model result. The new
[adapter](../src/phase_by_phase/prior_phase_public_b52.py) and
[focused tests](../tests/test_prior_phase_public_b52.py) implement the separately
authorized [B52 protocol](TASK_LEDGER.md). No old B45 run is invoked, no network
request is made and no real-data fit is performed. Frozen B48 is unchanged,
SHA256 `eecb31cbb562af7079e60b305019220fb605416a8da068cd801c67a6ef4b3ab9`.
The builder read the complete local AGENTS, structured-trials skill, execution/
recovery rules, current state, relevant ledger and B18/B24/B25/B26 source rules.

The optional standalone B52 model runner is **not yet implemented**. This
delivery deliberately allows the coordinator's actual data pilot/audit to
proceed first, as authorized. The prospective comparison remains fixed
design+sponsor versus +prior, and approved B49 exact/probable versus +prior,
on identical eligible NCTs under B48's fixed estimators, outcomes, rolling
folds and all/pure123 cohorts. No score, predictive acceptance or fit permission
is claimed. A later runner must import B48's stable preprocessing functions,
not serialize an equivalent `__main__` function; saved baseline predictions
should be authenticated/reused where possible rather than refitted needlessly.

## Source coverage and authentication

Before row queries, the adapter authenticates frozen B48 code and all completed
base-data output hashes; pinned B12/B11a/B11b manifests; the pinned raw source
inventory; every used protocol/result child; and all raw core/phase/condition
parts. B26's accepted manifest is pinned as the source-rule lineage reference,
not queried as a complete discovery universe. No B23/B25 chemical annotation,
current approval/max phase, unversioned alias graph or target result label is
read. The first B48 feature projection is only KEYS plus phase category.

Read-only footer inventory observed before delivery:

| Source | Rows | Use |
| --- | ---: | --- |
| B12 first-public design summary | 477,191 | Narrow first-public NCT/version/date pool, subsequently restricted before2020 |
| B11a arms | 8,217,346 | Exact selected protocol versions only |
| B11a interventions | 9,732,541 | First-public DRUG discovery; exact selected protocol versions |
| B11a directional links | 26,033,535 | Exact selected reciprocal/uncertainty audit |
| B11a aliases | 12,992,016 | Exact selected audit text only; no link expansion |
| B11b result headers | 1,182,519 | Exact allowed prior version only |
| B11b result analyses | 591,249 | Exact allowed prior version only |
| B11b result measurements | 9,041,142 | Exact allowed prior version only |
| B11b adverse-event groups | 325,415 | Group-level totals, not event-type summation |

These are source footer sizes, **not eligible coverage counts**. Actual pilot/
full discovery, retained target and linked-result counts are pending coordinator
execution. B11b's accepted manifest is
`ac4ab7c684bea7867a3814d06dfb031e0ada7883cd18444950e4d09c594e4889`;
it contains only publicly posted pre2024 versions. B11a spans broader source
versions, so exact keys/public dates are restricted before value materialization.

Discovery uses all B12 first-public pre2020 NCTs with exact first-version B11a
DRUG names. It therefore includes pre2005 and initially mixed/other-phase
trials, not only B26's68623 initial pure-phase cohort. **It still misses names
introduced only in later versions**, unavailable first-public records and any
unresolved source children. It is not an exhaustive list of all linked drugs.
B25 acquired zero preferred-name evidence; there is no certified alias
expansion to promote. Raw historical aliases are inspectable audit children.

## Frozen identity, timing and attribution

The coordinator confirmed these choices before any B52 performance:

- P2 target uses selected-record pure P1; P3 target uses selected-record pure
  P1/P2. **Latest selected phase**, not initial phase, governs classification.
- Match exact B18-normalized whole recorded DRUG names, with explicit generic/
  control exclusions. No salt/dose removal, combination splitting, aliases or
  chemical identity inference. Association means a recorded-name candidate,
  not verified active ingredient, indication, formulation or clinical program.
- Primary numeric attribution requires resolved reciprocal assertions, a
  single canonical DRUG candidate in an EXPERIMENTAL arm, no nonexperimental/
  unknown-role sharing, and no combination-string/multi-drug/directional
  ambiguity. All intervention types are inspected before selecting DRUG
  candidates: an unknown/generic DRUG, BIOLOGICAL, procedure, unknown type or
  other non-DRUG co-intervention in that arm conservatively blocks ingredient
  attribution. No non-DRUG therapy is assumed innocuous. An explicitly separate
  placebo-comparator arm does not by itself create experimental-arm co-treatment.
  This is a conservative first audited layer, not a claim that
  excluded trials are bad. A candidate shared with a comparator is explicitly
  attribution-unknown. No whole-combination outcome is credited to one ingredient.
- Excluded one-sided/control/combination/unknown arms, all selected original
  arms/interventions/links/aliases and their reasons remain underneath. Target
  trials with no usable arm/link are never dropped from the cleaned cohort.
- For each distinct target/prior NCT pair select the latest nonobsolete whole
  record with `last_update_post_date` strictly before checkpoint; highest
  version breaks same-public-day ties. Self NCT and checkpoint-day/future
  versions cannot contribute. Undated core records use keys-only exclusion
  counts, not inferred dates. A missing/unknown obsolete flag is conservatively
  unavailable, not assumed nonobsolete.
- The candidate name and role must still hold in that selected whole record.
  Never search backward for a more favorable name, result, phase or arm.
  Retracted results at an older version cannot be carried forward.

Target first-public design is untouched. The full output retains all112938
target KEYS; other phases, unresolved target attribution and missing earlier
evidence have explicit applicability/availability flags and missing summaries.
Counts of eligible/reporting records can be zero **within the scoped search**;
unreported quantitative values, enrollment/status rates and safety rates remain
unknown. These zeros are not clinical failure or proof no earlier trial exists.

## Firewall, staging and inspection artifacts

All joins use DuckDB2GiB/two threads/insertion-order disabled/zero spill. A
resource failure stops rather than expanding memory or spilling. Narrow
name/target/prior pairs are processed by target year2005–19; a deduplicated
selected-version key cache prevents repeated child exports. Protocol/result
tables are exported one at a time and re-opened as Parquet views, retaining
the original text and provenance without a global wide joined result table.

`result_allowed_keys.parquet` is materialized after temporal/self/selected-phase
checks. For every cleaned child, allowed NCT/version/date keys are separately
materialized before projecting values. Child adapter-public-date mismatch
raises **before any payload table is created**, and the allowed semijoin
retains NCT, version **and public date**. Only exact selected prior versions enter result tables; no own
target contribution, >=2024 status/result, future alias or result-carry-forward
route exists. A target NCT may legitimately be a distinct prior for a later
target; the no-self rule applies to each inspected pair, not a blanket ban on
all NCTs that also occur in the target cohort.

Outputs include target keys; target/prior exposure audits; per-year selected
and audited pair mappings with ordinal pointers/reasons; selected/public/phase
and result-allowed keys; selected original protocol/alias/result/safety text
and provenance in `cache/`; exact-version condition text separately; original
prior core design/status/enrollment/prose; result reporting coverage; uniquely
mapped SAE totals; all-target numeric features; coverage/parity and hash manifest.
Only temporally eligible pure-prior versions have status/result payloads.
All selected protocol versions, including final attribution exclusions, stay
inspectable. Child ordinals are not treated as stable across versions.

Coverage reports contain per-year discovery/selected pair counts and reason
counts at row/distinct-target/distinct-prior grain. Attribution reason summaries
also include distinct NCTs. Restrictions overlap; do not sum reason-trial counts
as disjoint population losses. `feature_parity.json` freezes the explicit
numeric allowlist and source/identity/parity gaps before performance.

## Numeric features and safety boundaries

Each prior phase has separate eligible distinct trial/arm counts, distinct
nonempty recorded arm-regimen text counts and design-pattern counts; actual
enrollment known-count/mean; recognized public status known-count/completed/
stopped fractions; reported primary-header/analysis/valid-pvalue/finite-numeric-
measurement trial coverage; and valid SAE-total-arm count/descriptive mean rate.
Unknown status strings do not enter known-status denominators. Distinct text
counts do not establish clinically distinct regimens or a shared formulation.

Numeric primary measurements are used only for **availability coverage**;
their values, units, directions and effect sizes remain separate original
children. P-value parsing recognizes valid numeric text and qualifiers in
[0,1] only to measure reporting availability. There is no threshold-success
label, working-drug grade, benefit inference, text NLP or model fitting.

SAE totals come only from `serious_num_affected/serious_num_at_risk` on the
adverse-event **group**, with0<=affected<=at-risk and at-risk>0. Group title
and protocol arm label must match exactly after casefold/trim, uniquely in
both directions within the selected version, and the contributing arm must
be eligible experimental. Ambiguous/unmatched/invalid groups remain unknown.
Repeated serious-event category stats are retained verbatim but **never
summed**, and event counts are not substituted for affected people. The mean
of eligible arm total rates is unweighted/descriptive, not pooled drug risk;
different follow-up, regimens and indications remain limitations.

## Executed tests and next commands

From workspace root, focused command:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python \
  -m pytest phase-by-phase/tests/test_prior_phase_public_b52.py -q
```

Initial data-stage result: exit0, **33passed in7.22s** (preceding rerun33passed
in4.08s). Includes actual SQL
reciprocal/control/combination/one-sided attribution, shared-control ambiguity,
strict latest-date/highest-version/obsolete/self selection, forbidden stale/
own/2024 child exclusion, public-date mismatch rejection, valid p-text coverage,
primary versus secondary reporting, retracted result absence, unique arm-group
SAE totals/duplicate-label/invalid-denominator checks, all-target retention,
selected-phase/name revalidation and independent hash/self-approval rejection.
The complete writer test used112938 **synthetic** input target keys, a
pre2005 initially mixed-phase source and a newer resultless whole record;
it wrote/audited every output hash and refused overwrite. No real-data build
or fit was executed by this builder. That initial source version was subsequently
rejected by the independent adversarial review below.

Coordinator data pilot, after code review (the base must be the frozen fullv3
artifact, not an old/incomplete directory):

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -u \
  -m phase_by_phase.prior_phase_public_b52 data \
  --base-data phase-by-phase/data/processed/b48_data_full_2026-11-30_v3 \
  --pilot-per-year 10 \
  --out phase-by-phase/data/processed/b52_data_pilot_2026-11-30_v1
```

After independent pilot disposition, full data:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -u \
  -m phase_by_phase.prior_phase_public_b52 data \
  --base-data phase-by-phase/data/processed/b48_data_full_2026-11-30_v3 \
  --out phase-by-phase/data/processed/b52_data_full_2026-11-30_v1
```

No source replay overwrites prior outputs. Old B48/B45/B47 artifacts remain
immutable. Real resource usage/support/coverage must be audited before model
promotion. Data-only output success is not a predictive or clinical result.
The implemented future-gate validator requires a named independent author,
literal independence/fit permission and exact B52 data/model/test plus frozen
B48 data/code hashes. **There is no executable model stage yet**, so this
validator does not authorize a builder's launch; independent model-code scope
approval and the separate runner remain required.

## Independent source-boundary failure and targeted repair1/3

Before any actual pilot, independent review demonstrated two actual SQL
failures, evidence SHA
`7be1d9986b90bef1550e6bd4ff66fd783918ce1712db13fe211f5d431a593949`:
a same-NCT/version child with a wrong public date was materialized before the
function raised, and an alpha arm containing an unknown DRUG or BIOLOGICAL
co-intervention incorrectly retained primary alpha attribution. Original
independent evidence remains unchanged; no real-data outputs or scores had
been generated from the rejected version.

The coordinator authorized one bounded repair round: evaluate the key/date
mismatch first, raise before payload projection, retain the public date in
the allowed semijoin; and compute co-intervention uncertainty across all
intervention types before selecting canonical DRUG candidates. Non-DRUG and
unknown source rows remain inspectable with reasons, never assigned ingredient
credit. All targets, text/provenance, latest-record/phase rules, outcomes and
numeric feature names remain unchanged; no identity threshold was relaxed.

Focused command above after repair initially exited1:41passed/5failed, all
five failures from the new reversed-order fixture passing a negative-stride
pandas view to DuckDB registration before the source SQL ran. Copying/resetting
that test fixture (no product-rule change) resolved it. Final actual command
exit0: **46passed in15.06s**. New tests assert no payload/allowed table exists
after the mixed valid/wrong-date failure, exercise both source row orders,
unknown/generic DRUG, same-arm placebo, BIOLOGICAL, procedure and unknown-type
co-interventions, and an explicit separate placebo-control-arm control. The
complete synthetic writer and all prior boundary tests reran. No real-data
build or fit ran. **B52 repair budget:1/3 used**, inherited by its B53 runner
stage rather than reset. Fresh independent review is still required before
the coordinator's actual pilot.
