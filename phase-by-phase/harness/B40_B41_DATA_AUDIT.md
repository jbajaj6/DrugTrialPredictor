# B40/B41 independent resource input audit — 2026-11-30

Evaluator: independent `resource_auditor` agent, not either builder.

**Input integrity: PASS_REAL_DATA_CHECKS. Expanded source/model gate:
BLOCKED/PARTIAL, pending implementation and acquired facts.** This preliminary
audit does not authorize a full model fit or accept either task.

## Executed checks

Read project instructions, source protocol and prospective task ledger;
independently hashed all six [frozen baseline pins](NIH_SEC_EXPANSION_2026-11-30.json)
and all 17 inherited B38 input/artifact hashes. All matched. DuckDB read only
sponsor, exact target keys, class and checkpoint fields with 2GiB memory,
two threads and zero temporary spill. No final outcomes were read.

| Check | Observed result |
| --- | --- |
| Target rows / unique exact keys | 112,938 / 112,938 |
| Saved baseline columns | 89 |
| Null checkpoints | 0 |
| Checkpoint dates | 2005-06-24–2019-12-30 |
| Industry rows / raw names | 45,957 / 4,356 |
| All raw sponsor names / inherited keys | 12,687 / 12,686 |
| Sponsor-key/checkpoint-year combinations | 33,472 |

Name collisions: `LI CHEN` and `Li Chen` share one inherited key; `lisette nixon`
has OTHER_GOV and OTHER rows. Sponsor class must remain a row-level audit field,
not an organization identity. SQL lower and Python casefold differ on six rows,
including a typographic ligature and dotted-I name; reuse inherited keys for
joins instead of independently recomputing them.

2005 targets may need FY2004 or older records, depending on publication lag and
carry-forward. Acquiring only FY2006 or FY2005–19 is insufficient. Exact source
dates, not FY equality, determine checkpoint eligibility.

## Environment and pending gates

The worker's first NIH request recorded DNS `gaierror`, access_failed and
pagination_unverified; it produced no annual source. Coordinator separately
ran identified, TLS-verified public endpoint connectivity in the authorized
project environment: SEC issuer index HTTP200 (0.338s), NIH FY2006 HTTP200
(2.332s), command exit0. This is environment-specific access, not nonfunding.

At initial inspection neither new source module, focused tests nor normalized
facts/features existed. Before acceptance independently execute focused tests,
inspect acquired bytes and parser scope, confirm publication/revision lineage,
historical match validity, separate NIH/HERD measures, disjoint direct/family
entities, complete target-key retention and strict-date joins. Current ticker
membership alone cannot establish a historical all-company universe.

## Exploratory command deviations

Initial root-relative skill inventory paths were wrong (exit2); corrected
paths succeeded. Auditor Python execution hit a sandbox framework restriction
(exit134); identical approved project-context execution succeeded. Parameterized
DuckDB CREATE VIEW was unsupported (exit1); corrected constant-path read-only
query succeeded. Sandboxed git status hit configuration/temp-access denial
(exit128); no Git mutation occurred. These exploratory failures did not change
source data or scientific criteria.
