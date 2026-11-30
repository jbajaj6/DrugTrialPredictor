# B35A staged-source data audit — 2026-11-27

**Verdict: FAIL_FOR_STRUCTURED_READY for B35A v1.** Its operations feature/model claims must not be accepted and cannot authorize B35B text fitting. This is a bounded scientific data-readiness rejection, not a final independent code/model evaluation. The coordinator's prospective repair2/3 is now recorded in [TASK_LEDGER.md](TASK_LEDGER.md); this audit does not change the frozen cohort or labels.

## Provenance and support

I read the B35 ledger/prompt/module, staged manifest, metadata/text schemas and development-only projections. No result child, significance value, 2024+ outcome, external source, or model score was read. The staged manifest SHA-256 is `40f3349d1e8b889410c47dce0dce3a03414dfbc7fcb918b80facd88334187a76`; all **7/7** listed staged-file hashes, pinned B33 feature manifest/rows hashes and B35 module hash matched. The staged B33 pins are manifest `d904fe7a2388b47e91eaf78e760a3ec98723fee6f1dfd054e787f2a39f130dd4` and rows `dc89977cb5072459be4315b506b56b57baff2262c344ea0b5d4caa5f34c5d728`. The B35 extraction authenticates inherited core files, checks exact NCT/version/source-date headers before text projection, and keeps text in a separate keyed Parquet; my independent staged-output query found **68,623 unique NCTs**, zero `source_public_date != first_public_date`, and source dates 2005-06-24 through 2019-12-30. This checks the staged result, not a second full raw-core replay.

Text coverage is substantial: **68,623/68,623** nonempty titles and summaries, **68,622/68,623** nonempty eligibility texts. No-arm rows are retained (**14,373**). Completion-only class support under the frozen rolling as-of rule is ample for a later paired text experiment: across 2016–2019 and P1/P2/P3, the smallest phase-specific train stopped class is **977**, and smallest validation stopped class is **122**; minimum known validation count is **563**. These are availability counts, not text-model scores or readiness proof.

## Scientific timing concern requiring repair

The v1 model whitelist contains `op_primary_completion_date_type`, `op_primary_completion_date_precision`, and `op_primary_completion_date_estimated`. At exact first-public versions, **409** targets have `primary_completion_date_type=ACTUAL`: **404** recorded primary-completion dates are on/before the checkpoint and **5** are nominally later (all five month precision: NCT00600210, NCT00619372, NCT00619996, NCT00628381, NCT00628680). These target-specific ACTUAL state indicators are not planned design variables. The five later ACTUAL dates are chronologically suspect even though the raw historical version is exact; an ACTUAL declaration can be a strong own-target state proxy. Overall `completion_date_type` is ESTIMATED for 49,415 and missing for 19,208; none is ACTUAL. The coordinator's intended v2 mask/exclusion of endpoint ACTUAL/missing type and precision from model inputs, retaining metadata for audit, is therefore necessary before interpreting the structured ablation or allowing B35B text fitting. Do not drop the 409 trials or change the completion label to conceal this issue.

The computed planned-duration values themselves pass the stated gate: completion 49,086 month / 8,588 day values; primary completion 54,429 month / 8,561 day values. There are **zero** observed violations of ESTIMATED-only target type, both-DAY requirement for day intervals, or nonnegative interval. Missingness and uncertainty remain explicit. Parsed ages are nonnegative and no observed minimum exceeds maximum; unparsed `Minute(s)` ages remain unknown rather than invented years. Start-date type is a distinct checkpoint observation, not the endpoint-type proxy.

The v2 acceptance repair must remove both endpoint `*_date_type` categories and both `*_estimated` indicators from model inputs. Endpoint precision categories, month-precision flags, invalid-interval flags and planned interval values must be exposed only when that endpoint's exact first-public date type is ESTIMATED; ACTUAL, missing and unrecognized types must map every endpoint-derived model column to unknown, not to zero or a “not estimated” state. Retain the raw metadata/text for provenance, all 409 ACTUAL-primary records, the 14,373 no-arm records, and the unchanged cohort/labels. Add synthetic ACTUAL-past and ACTUAL-future counterfactuals proving complete endpoint-column masking while raw text is unaffected. Fresh v2 features and all 32 fixed matched model cells, focused/source checks and independent readiness review are required; neither v1 feature cache nor updated v1 models can serve as the repaired comparison. The B33 baseline may be reused only after exact config/ID/label verification.

The estimand is first-public checkpoint prediction, not uniformly “at launch”: **3,786/3,787** ACTUAL starts precede first-public posting, and 404 ACTUAL primary-completion dates are already on/before posting. A model may legitimately use only what was public by its checkpoint, but the post-start/post-primary-milestone subpopulation should be reported separately when interpreting operational prediction.

## Text readiness boundary

A deliberately narrow diagnostic regex found overt `results showed/demonstrated` or `study was/has been stopped/terminated` wording in **14** first-public summaries. Inspection of those 14 short surrounding snippets found background or prior-study literature and a hypothetical termination clause; none is proof of this target's own final outcome. Broader completed/terminated wording also occurs in eligibility criteria and often describes prior treatment or eligibility. Exact version and posting date protect against later registry edits, but keyword screening cannot certify absence of own interim/outcome information in all narratives. B35B should remain gated until the v2 structured repair is independently accepted; a later train-only TF-IDF experiment should disclose this residual narrative risk and the first-public—not universal at-launch—checkpoint.

## Read-only checks executed

From `phase-by-phase/`, all substantive checks exited 0 using `../.venv/bin/python - <<'PY'` with `duckdb`, `pyarrow.parquet`, `json`, and `hashlib`: (1) hash every B35 manifest-listed output plus B33 rows/manifest/module; (2) query `historical_metadata.parquet`, `historical_text.parquet`, and `feature_rows.parquet` at exact NCT/version/date for row uniqueness, source-date equality, endpoint types and dates, planned-interval guards, age states, no-arm retention and rolling completion class support; (3) scan staged text for the two stated diagnostic regexes and read at most 14 matched short summary snippets. A compact reproduction of the decisive source counts is:

```sh
../.venv/bin/python - <<'PY'
import duckdb
p = 'data/processed/b35_features_2026-11-27_v1/historical_metadata.parquet'
q = f"""SELECT count(*) AS n,
 sum(CASE WHEN upper(primary_completion_date_type)='ACTUAL' THEN 1 ELSE 0 END) AS primary_actual,
 sum(CASE WHEN upper(primary_completion_date_type)='ACTUAL' AND primary_completion_date<=first_public_date THEN 1 ELSE 0 END) AS primary_actual_by_checkpoint,
 sum(CASE WHEN upper(primary_completion_date_type)='ACTUAL' AND primary_completion_date>first_public_date THEN 1 ELSE 0 END) AS primary_actual_future,
 sum(CASE WHEN upper(completion_date_type)='ESTIMATED' THEN 1 ELSE 0 END) AS completion_estimated
 FROM read_parquet('{p}')"""
print(duckdb.connect().execute(q).fetchall())
PY
```

Expected counts are `(68623, 409, 404, 5, 49415)`. One exploratory SQL spelling used reserved word `rows` as an alias and produced a parser error; the corrected audit query exited 0 and changed no artifact. The auditor did not run builder model tests or read their scores. No source or builder file was edited; this document is the only edit.
