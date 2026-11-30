# Parallel SEC and institutional resource runs

User authorization on 2026-11-30 splits resource enrichment into two independent
agent runs using the existing supervisor, not a rebuilt harness. Each has its
own SQLite database, prompt, attempt log, caches, code/tests and evaluation.
Coordinator alone edits shared state/README/ledger. No worker changes another's
inputs or accepted outputs. A failed track does not invalidate the other.

| Track | Prompt | Run directory | Required terminal result |
| --- | --- | --- | --- |
| B40 expanded SEC | [SEC worker](B40_SEC_BUILDER_PROMPT.md) | `data/processed/b40_supervisor_2026-11-30_v1/` | Full eligible company acquisition/features and real rolling RF/HGB development predictions, or an explicit evidenced blocker; a pilot alone is not completion |
| B41 institutions | [NIH and university R&D worker](B41_NIH_BUILDER_PROMPT.md) | `data/processed/b41_supervisor_2026-11-30_v1/` | Needed-year NIH/HERD acquisition, identity/family evidence, separate strict/policy feature tables, audited coverage and source gaps |

Both use subscription-authenticated `gpt-6.1-sol/high`, independently checked
against the live installed catalog. Launch concurrently, max3600seconds per
worker, projected2%weeklyusage each plus2%inflightmargin, conservative10%stop
and7%hardreserve. Coordinator checks combinedusage; no extra spend. Current
assignment budget<=8hours from this fresh user instruction, not a continuation
of the expired November27 window. Do not auto-relaunch failed workers.

Actual fresh preflight beforelaunch:1%weeklyused,readerchecked_at1796065159.1430662;
authentication/modelpreflightPASS. This is not a permanent futureusageauthorization.
Runcommands remain under ordinary permission policy. A successful worker exits
to awaiting_evaluation, never selfaccepts. Independent audited source gates are
required before fullmodel fits. Three targetedrepairs pertrackmax, not aB35reset.

Fiscal-year display does not assign same-year future totals to earlier dates.
NIH grantsreceived and HERD R&Dspending remain separate; confirmedhospital
affiliations enabledistinctfamilyfeatures, assumptions are flaggedsensitivities.
Uncertain identities cannot become verified solely because a model needs them.
No broadfinancial-source availability implies trial-level budget knowledge.

Efficiency contract: scope sponsor names and needed years first, resolve to
entities, fetch/cache once perentity orsourceyear, normalize boundedfacts into
separatetables, then DuckDB datedjoin totrialrows. Industrysubset:45,957trials,
4,356distinctnames. Totalcohort112,938trials/12,687rawsponsornames. Neither
namecount is a verifiedcompanycount. Metrics include requests/cachehits/time/
peakmemory/spill; no unchecked claim that vectorization alone proves speed.
