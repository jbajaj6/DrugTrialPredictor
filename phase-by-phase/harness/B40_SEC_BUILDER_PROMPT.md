# B40 expanded SEC finance through full development predictions

Execute code, not a plan. Read AGENTS.md, structured-trials skill, execution
rules, current state, recovery policy and B40/B41 protocol at top of task ledger.
Own ONLY new `src/phase_by_phase/sec_expansion_b40.py`,
`tests/test_sec_expansion_b40.py`, `harness/B40_SEC_EXPANSION.md` and fresh
ignored b40 raw/processed outputs. Do not modify coordinator docs, old modules,
old raw/results or B35. Parallel B41 owns NIH/HERD; never share its paths/DB.

Goal: all in-scope sponsor candidates, not just four companies; complete
acquisition/cleaning/as-of features AND real RF1000/HGB200 rolling2016–19
development predictions where scientifically estimable. A small smoke test is
an internal gate, not the requested final deliverable. No significance/NLP or
2024+ outcome access. No paid API. Free official SEC, identified requests,
verified TLS, cached/resumable, two requests/sec maximum; bounded retry/backoff,
stop on access denials rather than evade them. No giant all-filer bulk download.

First authenticate baseline pins from NIH_SEC_EXPANSION_2026-11-30.json and
B38 original lineage before using rows. B38 has112938rows,89savedcolumns;
45957INDUSTRY trialrows with4356 distinct raw normalized sponsor names. The
full sponsor universe12687names can include companies outside INDUSTRY; build
all-name candidates but label classifier scope and count industry separately.

Optimization contract REQUIRED: DuckDB bounded2GiB/two threads/zero spill where
controlled, projection/filter pushdown on Parquet, no huge cross join. Build
small `sponsor_scope` and `company_year_needed` FIRST from exact target keys:
rawname,normalizedname,trialcount,checkpointyears,min/maxcheckpoint; then
resolve identities toCIKs and deduplicate company-year needs. Preserve exact
dates within years because filings during a year cannot feed earlier dates.
One Company Facts response perCIK; SEC does not offer year filtering there.
Cache full response once, normalize ONLY needed tags/units/periods/accessions
in needed historical ranges; carry an eligible prior record forward with age
instead of demanding sameFY. Retain structured `company_facts` separately,
then perCIK as-of join back to targets using sorted/indexed/DuckDB queries.
No pertrialHTTP or rescanning full JSON pertrial; track requests/cachehits,
times,input/outputbytes,peakRSS andDuckDBspill. Python smallJSON parsing and
sklearn okay; useDuckDB for heavy mapping/joins/aggregation.

Identity: include current AND former/delisted candidates where available.
Official CIK lookup/name tables plus submissions/former-name evidence, not
today's ticker members only. Exactunique names and documented aliases may
match; removing suffixes/fuzzy scores create candidates, not proof. Research
ambiguous high-coverage matches using official filings; save evidence and
validity/match confidence. No contemporary parent/merger backfill. Historical
subsidiary-parent features only with documented relationship at checkpoint;
otherwise separate assumed-parent sensitivity or unknown. Attempt every name
through deterministic candidate generation, report exhausted/no-source/review
states honestly; don't claim all names verified or privatefilers covered.

Keep old7concepts; annualR&D already exists. Audit ResearchAndDevelopmentExpense
and source namespaces/forms; preserve originalunits/periods/filing/accession.
Standard CompanyFacts excludes custom tags; don't invent zero or equate all
research/development/capitalized costs. Annualflow10K300–400days; quarterly/YTD
separate, no overlapsum. Expandeligibleforeignforms/IFRS ONLY after defensible
taxonomy/unit audit; otherwise explicitlyunknown. filed<exactcheckpoint and
end<=filed; no later restatement at earlierdate. For new ratios require matched
periods/currencies and positive denominator. Keep raw dollars plus signedlog
modelvalues, observedflags and age. Never read outcomes for mapping selection.

New featurecache all112938rows exactNCT/version/date; noarm/mixed/missing retained.
Drop oldSEC-derived predictors and join expandedSEC without altering original
design/sponsor/labels. Freeze comparison before scoring: inherited B38 exact
design+sponsor RF/HGB baseline predictions; newRF1000/HGB200 with SECcoverage
flags only; newRF/HGB with coverage+datedvalues/R&D. Same B33 fold_rows train
labelavailability/pre2024validationlabels, exactsame20128validationNCTs,
trainonlyimpute/encode/scale,seed42,frozenRFleaf5/HGB200lr.05leaves15leaf20L2=1.
No tuning. Preserve peryear,phase,mapping/unknownsubgroups,AUC/APbothclasses,
Brier/logloss/calibration and paired200sponsorclusterdevelopmentintervals.
Save models,exacttrainingkeys,probabilities,freezes,hases,metrics andcoverage.

Focused synthetictests BEFORE real fullrun: names/collisions/aliases/survivor
bias/futurefilings/restatements/sameday/units/YTD/missingzero/ratio/projection/
actualfit/trainonly preprocessing/retainedrows/perCIKcache. Reuse B38 model
monitor+cancellablefit helpers read-only or implement bounded equivalent with
live quota guard; no stub/mock forrealmodel. If nested quota/Python/network
denied, no repeatedCLIversions/gate disabling: finish tested source/features,
handoff exact root-runcommands. Coordinator can run in working allowedcontext.
Publish source/featuregate artifacts promptly; coordinator independentaudit
must approve fullmodel execution. Continue all other authorized task work.

Initial+max3targetedrepairs, record each actualfailure/command/exit. Whole suite
has760pass/2knownB35fails; don't skip/fix B35 or claimgreen. Newtasktimecap3600s,
wholecurrentassignment<=8hours,weeklyreserve7/conservative10,$0. Source/data
work doesn't authorize unrelatedwebservices or token exposure. No selfaccept.
