# B36 SEC financial-source pilot — builder handoff

2026-11-27. Coordinator implemented the bounded adapter; independent acceptance
is pending. This is source acquisition and historical feature staging, not a
financial model, efficacy result or proof that company resources fund a trial.

## Executed output

The repaired verified-HTTPS acquisition downloaded all four predeclared SEC
Company Facts issuer files. The original failed SSL cache remains preserved.
The successful cache is `data/raw/b36_sec_four_issuers_2026-11-27_v2/`, manifest
SHA-256 `11de5b227ae49e1664f20485794e69ac504dbb819a1d2f9ba49b16f5b698fdcd`.
Each response has its URL, issuer CIK, retrieval time and body digest. No API
key or paid endpoint was used. The identified user agent follows SEC guidance.

The build authenticated the cache manifest/response hashes and all four frozen
B15/B12 input pins before reading trial IDs/date and first-public sponsor
metadata. No completion/significance label, raw clinical result or sealed
outcome column was projected. Exact NCT/version/date keys must match; missing
sponsor names remain unknown. The static crosswalk contains only four direct
recorded names, supported by official historical filing links in the module;
it does not map subsidiaries or modern parents. Crosswalk matches are issuer
candidates and consolidated financials, not verified trial-budget allocations.

Output `data/processed/b36_finance_four_issuers_2026-11-27_v1/` contains:

- `financial_features.parquet`: all **112,938** target keys, including unmapped
  sponsors; separate concept value and state columns. **4,127** target names
  map to one of the four issuer candidates; **108,811** remain unmapped.
- `financial_facts.parquet`: **28,889** target×concept rows for mapped names,
  retaining selected filing accession, form, period, filing date, unit and
  availability state, including unknown observations.
- `report.json`: source status and coverage, without model performance.
- `manifest.json`: cache/code/target-input/output hashes. Manifest SHA-256
  `7cf45e9ec86e18dd94cd5cfc3d73e20a1d4f3c6bc314e39d4e902b8d646b2fb7`.

Observed concept coverage: cash/assets **2,636** each; liabilities **1,085**;
annual operating cash flow **2,462**; annual R&D **1,047**; legacy revenue tag
**1,483** and the separate newer revenue tag **84**. Tags are not silently
coalesced or added. Missing financial history is not zero cash. This highly
selected large-public-company pilot is not representative of all sponsors.

## Historical policy and checks

Only USD facts with an allowed 10-K/10-Q variant, valid accession, finite value,
period end no later than filing, and filing before 2020 enter extraction.
At a target checkpoint, filing must be **strictly earlier**. Choose the most
recent eligible period end and latest eligible filing; conflicting same-date
values abstain. Annual flow facts require 10-K variants and 300–400-day periods;
no overlapping YTD/annual sums or invented runway. The cache may contain later
financial reports, but these do not become historical features.

Example inspected: `NCT00958568`, first-public 2009-08-13, Eli Lilly candidate
CIK59478, cash fact for 2009-06-30 was filed 2009-07-31 under accession
`0000950123-09-028099` (10-Q). Availability precedes checkpoint; the period end
alone was not used as a publication date. This is a provenance example, not a
clinical claim.

## Commands, failures and repairs

Commands below ran from `phase-by-phase/`; successful module commands used
`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src`.

| Command / stage | Exit and actual result |
| --- | --- |
| `../.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_sec_finance_b36.py` | 0, initial 15 passed. |
| `../.venv/bin/python -m phase_by_phase.sec_finance_b36 acquire --cache data/raw/b36_sec_four_issuers_2026-11-27_v1` without PYTHONPATH | 1, `ModuleNotFoundError: No module named 'phase_by_phase'`; environment corrected, no source request occurred. |
| Same acquire with configured PYTHONPATH | 0 as a recorded acquisition attempt, but **zero successful issuers**: eight `CERTIFICATE_VERIFY_FAILED` URLErrors. Source states remain unknown, failed cache preserved. This is not an acquisition pass. |
| Repair 1 focused tests | 0, 15 passed. Use `ssl.create_default_context(cafile=certifi.where())`; verification and hostname checks stay required, tested with mocked transport. |
| Configured acquire with cache suffix `_v2` | 0, four issuers downloaded, no cap/429. |
| Configured `build --cache data/raw/b36_sec_four_issuers_2026-11-27_v2 --cache-sha256 11de5b227ae49e1664f20485794e69ac504dbb819a1d2f9ba49b16f5b698fdcd --out data/processed/b36_finance_four_issuers_2026-11-27_v1` | Initial exit 1 before output creation: pandas exact-key merge rejected `datetime64[us]` versus object date encodings. |
| Repair 2 focused tests | 0, **16 passed**. Normalize both public-date encodings with strict parsing; retain exact version/date matching and reject unmatched keys. Regression checks encoding equivalence and wrong-version refusal. |
| Same configured build after repair 2 | 0, counts above. No previous output overwritten because initial failure preceded directory creation. |
| Same configured build to `data/processed/b36_finance_four_issuers_replay_2026-11-27_v1` | 0, same counts, offline cached extraction. |
| `diff -rq data/processed/b36_finance_four_issuers_2026-11-27_v1 data/processed/b36_finance_four_issuers_replay_2026-11-27_v1` | 0, **all four files byte-identical**. |

Two targeted repairs used; one remains. No acquisition or historical extraction
blocker remains in the builder's checks. Independent evaluator may require
further repair. Existing broad completion/progression models do not depend on
this four-issuer pilot; any finance-model ablation requires a separate matched
experiment and adequate support.
