# B43 official annual institutional resources

Status: actual acquisition and nonempty dated sidecars executed; independent
source/feature gate is owned by the reviewer. No models or holdout outcomes were
read by this builder. B41/B35 exhausted repairs, old outputs, SEC code and the
frozen B42 viewer remain unchanged.

## Final artifacts and observed coverage

All paths below are relative to `phase-by-phase/`.

| Artifact/count | Observed result |
| --- | ---: |
| Raw cache | `data/raw/b43institutionraw_2026-11-30_v1/` |
| Downloaded annual NIH HTML / NSF ZIP files | 16 / 23 |
| Acquired FY union, each source | 2003–2018 |
| Annual source bytes, excluding pilot XLS and supporting documents | 126,132,926 |
| Accepted NIH years | 14; FY2007 and FY2016 excluded |
| Accepted NSF years | All 16, including independent FY2016 full/short parts |
| Separate normalized numeric facts | 100,243 |
| NIH / Academic R&D / HERD facts | 79,456 / 11,513 / 9,274 |
| Distinct source entities, same namespaces | 10,261 / 773 / 1,056 |
| Annual unique exact-name matches / matched raw sponsor names | 5,383 / 579 |
| Retained exact target keys / unique NCTs | 112,938 / 112,938 |
| Strict observed rows | 0: original vintage not proven |
| Explicit revised-vintage policy-sensitivity observed rows | 18,795 |
| NIH / NSF all-field / NSF medical-school policy rows | 18,731 / 534 / 518 |
| Selected dated fact rows | 38,514 |
| Final exact-key differences / invalid availability-period joins | 0 / 0 |

Final facts and source controls:
`data/processed/b43institutionprocessed_assembly_2026-11-30_v1/`.
Its `collection_counts.json` contains source/year/entity counts;
`source_audit.json` retains each annual reconciliation and both NIH exclusions.
The immutable parent `b43institutionprocessed_facts_2026-11-30_v5/` retains
all original raw columns in annual Parquet files. The assembly retains additional
FY2016 NSF raw rows and pins the parent manifest plus the exact assembly script.

Model interface:
`data/processed/b43institutionprocessed_features_2026-11-30_v1/manifest.json`.
`wide_file` points to `institution_wide.parquet`; `feature_groups` contains
`strict_coverage`, `strict_values`, `policy_coverage`, `policy_values`.
Coverage and value/age lists are disjoint numeric allowlists. The wide artifact
contains only the three inherited keys and these numeric features. IDs, source
names, raw values, dates and evidence remain in separate fact/match/selected
sidecars. Labels/design data were not copied or projected.

## Sources and interpretation

NIH annual pages were fetched once per FY after sponsor/year scope and six-pin
authentication. The new adapter reads only the complete ungrouped DOM table
`#orgtable`, source-reported positive organization IDs, and its independent
`#locationsortable` control totals. It never reads hidden parent/system
`#mainorgtable` rollups, infers an ID, or sums hospital plus university families.
Location rows may be summed only within the same reported direct entity ID.
NIH funding received in USD and official award counts remain separate metrics.
Before 2011, supplements may contribute dollars without increasing awards.
ARRA is excluded by the source. NIH FY uses the documented federal fiscal period.

The official annual NIH `WorldwideYYYY.xls` pilot was actually downloaded.
FY2018 reconciles, but FY2006 has malformed rows, duplicates and a major
project-export/report-total mismatch. Neither project XLS supplies features.
An official export dialog also exposed generated organization-XLS links, but
those returned 404; the failure records remain cached without retries.

FY2007 organization rows total 54,019 awards/$23,498,938,613, versus the location
control 54,020/$23,509,036,752: the entire annual is excluded. FY2016 has 27
negative organization-link identifiers; their IPF meaning is unverified and the
unchanged positive-ID adapter rejects the annual. Source bytes are retained.
FY2006 direct-organization and location totals agree at $23,153,960,680; its
separate funding-mechanism tab differs by $191,115, explicitly flagged in facts.

NSF ZIP links were discovered from the [official public-use catalog](https://ncses.nsf.gov/explore-data/microdata/higher-education-research-development),
not guessed legacy URLs. Each long-form CSV retains every raw column, source row,
real FICE/institution ID, imputation status and combined-campus identifier.
Exact source-total selection is `question=Source`, `row=Total`, blank `column`.
The [official guide](https://ncses.nsf.gov/821/assets/0/files/fy-2025-herd-dug-text-file-format.pdf)
documents thousands of dollars, status flags, retro-imputation and prior-year
corrections. Pre-2010 science/engineering R&D is not relabeled all-field HERD.
Medical-school, life-science and health/medical-field rows are distinct metrics,
not synonyms. Combined/aggregate institution boundaries are value-ineligible;
full/short populations are not parent-child sums. Missing rows/status `n` never
create zero. UTF-8 and strict Windows-1252 decoding preserve source text.

Strict joins require original-vintage proof, which these current downloads lack.
The explicitly separate policy sensitivity permits NIH's exact reported release
date, or a FY-December-31 assumption supported by the [NIH annual-update FAQ](https://report.nih.gov/faqs).
For NSF, the catalog documents that FY2010–16 files existed on 20 November 2018;
the conservative year bound is 31 December 2018, with current revised values
clearly flagged. This is not an original-vintage claim or a general publication
lag. NSF FY2017/18 and pre-2010 availability remain unknown and value-ineligible.
In particular FY2018 expenditure is never treated as published in FY2018.
Actual NSF institution fiscal start/end dates remain unknown; a separately named
calendar-year upper bound provides only a conservative period guard.

All selected releases are strictly before the target date, and source FY is
strictly earlier than the prediction year. Any acquired earlier eligible FY can
carry forward, with age retained: joins are not restricted to a two-year window.
Pre-FY2003 carry is an explicit acquisition gap.

Identity uses unique annual exact names, case/whitespace only: no punctuation,
suffix, fuzzy, parent or affiliation autoacceptance. Four high-coverage candidates
were researched against official history/affiliation sources and saved in raw
`identity_research.json`. MD Anderson's history dates its institutional name to
1988; MGH's Harvard teaching relationship does not make it Harvard; Washington
University's medical school is not automatically university-wide R&D. Kimmel's
official page returned 403 and was not bypassed. Candidates remain unapproved;
these sidecars do not claim exhaustive alias/family matching.

## Executed commands and repair history

Run from `phase-by-phase/`, using approved project-Python/network context.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m phase_by_phase.institution_collection_b43 discover --cache data/raw/b43institutionraw_2026-11-30_v1 --years 2003 2004 2005 2006 2007 2008 2009 2010 2011 2012 2013 2014 2015 2016 2017 2018
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m phase_by_phase.institution_collection_b43 identity-research --cache data/raw/b43institutionraw_2026-11-30_v1
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m phase_by_phase.institution_collection_b43 clean --cache data/raw/b43institutionraw_2026-11-30_v1 --out data/processed/b43institutionprocessed_facts_2026-11-30_v5 --years 2003 2004 2005 2006 2007 2008 2009 2010 2011 2012 2013 2014 2015 2017 2018
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python data/processed/b43institutionprocessed_assembly_2026-11-30_v1/assemble.py.txt
/usr/bin/time -l env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m phase_by_phase.institution_collection_b43 features --facts data/processed/b43institutionprocessed_assembly_2026-11-30_v1 --out data/processed/b43institutionprocessed_features_2026-11-30_v1
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ../.venv/bin/python -m pytest tests/test_institution_collection_b43.py -q -p no:cacheprovider
```

These commands exited 0. Fresh output directories are mandatory; do not overwrite
the recorded runs. Final focused result: **9 passed in 0.43 seconds**. The final
feature join took **3.36 real / 2.51 user / 0.44 system seconds**, maximum RSS
**709,738,496 bytes**, zero swaps. DuckDB uses **2 GiB / 2 threads / zero spill**.
Full pipeline peak resource usage was not measured by this feature-join timing.

Initial XLS schema inspection needed `xlrd==2.0.2`; it was isolated under raw
`reader_dependency/` using the PyPI wheel after a slow pip import was interrupted.
The final annual-table/ZIP route does not require xlrd. A default-sandbox Python
diagnostic was blocked by the system framework sandbox; approved escalation
worked. No TLS disabling, alternate account, access bypass or paid call occurred.

New-adapter repair1 fixed an audit dictionary-key collision (clean v1 exit1).
Repair2 isolated an annual control-total failure without relaxing it (v2 exit1).
Repair3 added strict legacy CSV encoding (v3 exit1); v4 then stopped on the
unverified FY2016 negative IDs. No further parser repair was made. Unchanged v5
excluded the affected NIH year; coordinator-authorized pure fact assembly reused
unchanged `parse_nsf` for independent NSF2016. All failed directories remain.
The three-repair budget is exhausted. A later read-only audit query had a SQL
spacing typo after hashes/key/date checks passed; the corrected diagnostic exited
0 with zero key/date violations. This did not change product code or data.

## Frozen hashes and handoff

| Object | SHA-256 |
| --- | --- |
| Collector code | `785086d7ee8d01cb544b3cf01837b6ef2c952a33088d7b0df6d0d0fc98d72ab7` |
| Parent v5 facts manifest | `009b6a169463eaff654145f942cb9138bb4d1351dad4301036d85aa0b5dfaa83` |
| Final assembled facts manifest | `13480b3772aa8291d4467073d44af068114e82d6cebbf8118c5faac203e0e732` |
| Final feature manifest | `2107ca7c2e45f1602fc36b9dd39b532e0cb44a682dfb8ff871a94b6a522cd197` |
| Exact wide Parquet | `0e2ce61280fe131ace85ce6ed187dc62f422112805ba1779fa403aab60d76e63` |

All three output-manifest file hashes were reverified; all six baseline pins
still match. Exact bidirectional relational key differences are zero, and all
38,514 selected rows pass availability/FY/period guards. Policy coverage by
prediction year is 884,754,806,1301,1016,1209,1117,1172,1344,1409,1506,1504,
1519,1589,1665 for 2005–2019. These are acquisition/feature checks, not predictive
scores. The coordinator owns independent acceptance, frozen RF/HGB comparisons,
shared state/ledger updates and the requested coverage page.
