# B40 independent source-gate evaluation — 2026-11-30

Verdict: **FAIL for historical identity implementation; BLOCKED/PARTIAL for
real-source coverage. No full-model approval.** Focused existing synthetic
tests pass; this is not acceptance of source acquisition or real features.

## Inspected versions and executed checks

- Module SHA-256 at report preparation:
  `2a6241eaad30cf4fd25ace19d5f06b6969b332c93405a6441dd825a227165ca7`.
- Focused-test SHA-256:
  `acbebb52b4117ac560c98298425a22090519392293a2cac88185f743c5b9c666`.
- Executed from repository root:
  `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -m pytest -q -p no:cacheprovider phase-by-phase/tests/test_sec_expansion_b40.py`
  — exit 0, **22 passed in 6.66 seconds**. Project Python required normal
  escalation because its framework library is sandbox-blocked.
- Executed a separate `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src
  .venv/bin/python -` in-memory synthetic audit — exit 0. It called
  `parse_names`, `candidate_map`, `resolve_names`, `former_matches`,
  `normalize_facts`, and `dated_join`; no HTTP, real outcomes, model fitting,
  or source/output mutation. Results are recorded below.
- Read actual source-progress, company-source-state, access-stop and source
  manifest JSON files using `sed` — exit 0. No outcome columns were projected.
- A shell `shasum` attempt exited 134 because the sandbox blocked its Perl
  library; a read-only Python `hashlib` check succeeded with exit 0.

## Actionable findings

1. **Known former-name intervals are ignored for exact-name matches.**
   [Resolution](../src/phase_by_phase/sec_expansion_b40.py#L293) sets a unique
   official exact name's validity to null. The subsequent
   [former-name application](../src/phase_by_phase/sec_expansion_b40.py#L404)
   runs only when its CIK is missing. A synthetic official row
   `OLD LEGAL NAME INC:123:` resolves directly; official submissions evidence
   supplies `from=2010-01-01,to=2015-12-31`, but that known interval is not
   applied. The actual dated join then gives a 2019-01-01 target
   `sec_mapped=1` and `sec_raw_Assets=10.0`. Require historical-name evidence
   reconciliation for already resolved exact matches as well as unresolved
   candidates; conflicts/unknown validity need explicit handling. The existing
   former-alias test exercises a manually supplied validity map, not this
   acquisition path.

2. **The requested nonexact/renamed identity investigation is not implemented.**
   [Candidate retrieval](../src/phase_by_phase/sec_expansion_b40.py#L278) is
   limited to exact names and equal punctuation/legal-suffix-stripped names.
   [Submissions acquisition](../src/phase_by_phase/sec_expansion_b40.py#L386)
   visits only those seeded CIKs; therefore its former-name routine cannot
   discover a rename with no such seed. In-memory `Legacy Therapeutics`
   versus official `MODERN BIOPHARMA INC:789:` yields **zero candidates**.
   There is no evidence-reviewed alias import or other research path beyond
   the four inherited B36 aliases. Do not call `exhausted_no_candidate`
   a completed investigation under the all-name/alias amendment. An evidence-
   backed review route and explicit unattempted/review dispositions are needed;
   fuzzy similarity alone must still never approve identity.

3. **Present real-source output is an environment-blocked attempt, not SEC
   coverage evidence.** The actual source-progress JSON records one nested DNS
   failure, 12,683 `no_source_access` names and four inherited B36 aliases.
   All four CompanyFacts states are `not_attempted_time_or_access_block`;
   source manifest reports **zero facts**. The coordinator independently
   reported successful public SEC/NIH connectivity in its authorized root
   context. Do not describe this nested restriction as a public source outage
   or a source absence. Preserve this attempted output; use fresh final-code
   output directories for authorized root acquisition.

4. **Existing source output is not bound to the inspected code.** Its manifest
   records code SHA-256
   `fb3c71490ecfc52003bea14925c5786a4d56fbd6465451882526033996f23097`,
   different from the inspected module above. The implementation correctly
   rejects a code mismatch in `verify`; old scope/source artifacts cannot
   simply be passed through the current downstream commands as accepted.

## Positive implementation evidence and remaining gate

Scope construction projects target keys/sponsor metadata, covers all raw names
and separately counts INDUSTRY. The facts code uses strict filing-before-
checkpoint, excludes future restatements, distinguishes annual/quarterly/YTD,
retains unaudited units/forms as ineligible, and requires positive same-endpoint
assets for ratios. The focused tests cover those fixtures. Feature construction
uses an explicit inherited design/sponsor/label allowlist and exact-key join;
the model entry point requires an external approval bound to code/source/
feature hashes. These are useful controls, not proof of real coverage.

Independent earlier baseline checks: all six checkpoint pins and all 17 B38
inherited artifact/input hashes matched; 112,938 unique target keys, 89 saved
columns, no null checkpoints, 2005-06-24 through 2019-12-30. There are 12,687
raw names but 12,686 inherited sponsor keys (`LI CHEN`/`Li Chen` collapse);
33,472 sponsor-key/checkpoint-year pairs. Pre-2005 periods must remain eligible
for early checkpoints; same-fiscal-year-only fetching is not valid.

No real feature replay or model evaluation was performed in this review.
Re-evaluate repaired/frozen identity logic and actual root-context source and
feature artifacts before considering full-model approval. B35 was untouched.
