# B36 independent evaluation — 2026-11-27

**Verdict: PASS_REAL_DATA_CHECKS for the bounded four-issuer SEC pilot.** This verifies cache/output lineage, exact historical target keys, date/unit/period safeguards, focused tests, and deterministic replay. It is not a model result, a trial-budget measure, historical corporate-ownership verification, or a representative public/private-sponsor finance dataset.

I read the frozen B36 ledger, module, focused tests, cache and output manifests, and only the B15/B12 ID/version/date and sponsor-name projections needed for a source-key check. I did not fetch any source, read clinical labels/results or 2024+ outcomes, train a model, or edit code, ledger, source, or prior outputs. This document is my only edit.

## Lineage and independent checks

- Cache manifest SHA-256: `11de5b227ae49e1664f20485794e69ac504dbb819a1d2f9ba49b16f5b698fdcd`. All four issuer entries are `downloaded` on the first attempt, HTTP 200; each cached JSON byte count and SHA-256 matches its manifest. The cache pins the acquisition-time module hash `81fbe5b5...`, whereas the processed manifest pins the repaired build-time module hash `fa474043...`; the difference is expected after the recorded local code repairs. The cache itself is pinned by its exact manifest hash.
- All four B15/B12 target-input hashes match the processed manifest. Its three output hashes match actual bytes. The replay's manifest and each of its three listed output files are byte-identical to the original: processed manifest SHA-256 `7cf45e9ec86e18dd94cd5cfc3d73e20a1d4f3c6bc314e39d4e902b8d646b2fb7` in both directories.
- `financial_features.parquet` has **112,938 rows and distinct NCTs**; an exact `(nct_id, first_public_nct_version, first_public_date)` comparison to the pinned B15 keys has **zero missing/extra keys**. Exact B12 join has zero missing sponsor rows. Four direct-name issuer mappings cover **4,127** targets (Pfizer 1,961; Eli Lilly 1,248; Amgen 459; Gilead 459); cash is observed for **2,636**. Mapping is candidate issuer identity, not subsidiary/parent resolution.
- `financial_facts.parquet` has **28,889 unique `(nct_id, concept)` rows** for mapped targets: 11,433 observed, 17,456 `no_known_eligible_fact`, zero conflicts in this selected output. The wide/long selected values and states agree on all 28,889 rows. There are zero observed rows with filing on/after checkpoint, filing in 2020+, period end after filing, non-USD unit, disallowed form, missing accession, value/`val` disagreement, instant `start`, or invalid annual form/duration (annual requires 10-K/10-K/A and 300–400 days). Nonobserved rows contain no value, filing, or selected fact.
- I independently reconstructed eight deterministic `ORDER BY md5(nct_id||concept)` observed selections directly from the four pinned SEC JSON files, applying filing-before-checkpoint, USD, form, period, annual-duration and conflict rules without calling B36's selection functions. All eight selected period ends, filing dates, values and accession/form memberships matched. Sample includes all four issuers and instant and annual concepts. This is sampled semantic corroboration, not a proof of every SEC source fact.

## Commands and exits

Run from `phase-by-phase/`:

| Command or check | Exit/result |
| --- | --- |
| `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 ../.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_sec_finance_b36.py` | 0; **16 passed**. |
| `PYTHONDONTWRITEBYTECODE=1 ../.venv/bin/python harness/check.py` | 0; **PASS**. |
| Read-only Python `hashlib.file_digest` over cache manifest, four response bodies, four pinned B15/B12 inputs, original/replay manifest and three outputs; PyArrow footer schemas. | 0; every expected hash and byte count matched. |
| Read-only DuckDB exact-key, wide/long and filing/unit/period SQL against the two processed B36 Parquets; B15 ID-only and B12 sponsor-name projections. | 0; counts and zero violations above. First SQL spelling used unquoted reserved column `end` and exited 1 with a parser error; quoted `"end"`/`"start"` retry exited 0, with no artifact change. |
| Independent eight-row reconstruction from cached Company Facts JSON and B36 long-table sample. | 0; 8/8 selections matched. |

## Boundary and remaining risk

The source is a four-name, consolidated-US-issuer pilot; financial values are not trial budgets or evidence that a sponsor subsidiary had access to issuer cash. Exact first-public sponsor-name matching intentionally leaves other sponsors unknown. SEC Company Facts may omit or revise concepts; a `no_known_eligible_fact` state is missing evidence, never zero. A historical SEC filing date is used as a conservative public-availability gate, not a claim that the filing was processed instantaneously. No B36 feature is promoted to a predictive model here; any completion-model ablation requires a separately recorded matched-cohort experiment. The 2020+ cached SEC bytes were not selected into observed pre-2020 target features.
