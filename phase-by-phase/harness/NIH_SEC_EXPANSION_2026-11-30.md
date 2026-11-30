# NIH funding and expanded corporate finance checkpoint

**Status: mapping proposal and baseline checkpoint, 2026-11-30. No expanded
download, organization join, new feature cache or model has run.** The next
harness work starts from the accepted historical trial rows, not a rebuild.
This checkpoint is a local repository record, not a Git commit or a new
independent acceptance verdict. [Baseline hashes](NIH_SEC_EXPANSION_2026-11-30.json).

## Existing baseline

- Branch `leo/giannis`; last committed policy checkpoint `d457fa0`. Existing
  uncommitted research and organization changes remain untouched.
- Authenticated B38 feature table: 112,938 unique NCT rows, 89 saved columns,
  12,687 distinct raw sponsor names (not verified distinct institutions).
- INDUSTRY accounts for 45,957 trial rows, not 45,957 companies. OTHER is not
  synonymous with university; it includes heterogeneous sponsors.
- SEC pilot: four issuer candidates, 4,127 mapped trial rows; 2,636 eligible
  cash observations and 1,047 annual R&D observations. R&D already exists.
- The [final B38 evaluation](B38_INDEPENDENT_EVALUATION.md) accepts the completed
  development run. Broad HGB design+sponsor AUC 0.671986, plus finance values
  0.672956, on 20,128 identical labeled validation NCTs. This supersedes the
  older pending-pilot wording, not the frozen inputs or evaluation history.
- Latest recorded whole-project check is ORG1: 760 passed, two known B35
  failures. B35 remains blocked at its repair cap. No repair authority changes.

## NIH source decision

Use [NIH Awards by Location and Organization, FY2006](https://report.nih.gov/award/index.cfm?ot=&fy=2006&state=&ic=&fm=&orgid=&distr=&rfa=&om=n&pid=)
as the preferred organization-year funding source. Its notes describe frozen
past-year grants, December integration of R&D contracts, and possible updates.
These are NIH awards received, not an institution's total spending, trial
budget or a credibility verdict. Preserve ARRA exclusions and mechanism scope.

The [NIH dictionary](https://report.nih.gov/exporter-data-dictionary) documents
IPF organization IDs and a historical institution lookup. Use those IDs only
when actually supplied by the selected export; a name on the web page does
not manufacture an IPF ID. A modern ExPORTER series is not silently equivalent
to the frozen Awards source. Keep any auxiliary identity source separate.

### Proposed tables and joins

| Table | One row means | Main fields |
| --- | --- | --- |
| `sponsor_identity_map` | Registry sponsor assertion linked to one organization for a validity interval | Raw sponsor name, local organization key, source NIH ID/CIK if present, entity level, match method, confidence, evidence URL, valid-from/to, review state |
| `nih_awards_raw` | One original organization/location/fiscal-year source record | Raw organization and location, source identifier if present, FY, awards, USD funding, mechanism/filter scope, source row and snapshot hash |
| `nih_organization_year` | One verified organization, FY and nonoverlapping funding scope | Funding, award count, source period end, release/availability date and evidence, date-confidence state, revision status |
| `sec_facts_long` | One concept/unit/period/accession observation for one CIK | Raw tag/taxonomy, amount, currency, period, filing/acceptance metadata, form, accession, entity scope, hash |
| `trial_resource_features` | One inherited NCT/version/prediction checkpoint | Existing design/history plus eligible NIH and SEC features, missingness, age and lineage pointers |

No raw table is replaced. NIH and SEC stay separate source families. Their
features attach to the trial by organization identity and an as-of join.

### Identity rules

1. Start with every distinct first-public lead-sponsor name in the inherited
   cohort, independent of validation outcomes. Keep collaborators distinct;
   the first experiment does not allocate lead-sponsor funding to sites.
2. Normalize case and whitespace for candidate retrieval. Preserve punctuation,
   legal suffixes, raw names and conflicts; normalization is not proof of identity.
3. A unique name plus consistent organization/location evidence can qualify a
   direct match. Verified aliases need evidence and validity dates. Fuzzy matches
   create review candidates only; ambiguous matches stay unknown.
4. Universities, medical schools, campuses, hospitals and systems are different
   reporting units. Do not sum a parent total and its children or silently give
   an affiliated hospital the university's awards. Choose one explicit entity
   level per feature and preserve any separately justified parent feature.
5. SEC mapping uses a verified historical legal filer/CIK. Current ticker lists
   and modern corporate parents are candidate aids, not the historical universe.
   Retain delisted/former-name candidates; no retrospective acquisition merge.

Illustration: `University of Pennsylvania` can be considered for the source
record `UNIVERSITY OF PENNSYLVANIA`, Philadelphia, PA, but only the verified
entity receives that organization's year-specific funding. A Penn-affiliated
hospital does not inherit it automatically. This is a proposed match, not an
implemented one.

### Timing rules

For checkpoint T, attach only facts with supported public availability strictly
before T. Distinguish fiscal year, period end, publication date, update date
and download date. FY2006 alone does not establish an exact publication day.

- Store an observed release date or a defensible latest-possible availability
  bound with its evidence. A December schedule is useful context but does not
  prove the original value survived later corrections unchanged.
- Unverified dates/editions remain unavailable to the strict primary model.
  Any policy-lag reconstruction requires a separate prospective sensitivity
  protocol and assumption flag; do not label it a verified historical snapshot.
- Carry an earlier eligible year forward with an age field; never fill an older
  checkpoint with a newer year's amount. Three-year trends require three
  comparable eligible years and source coverage, otherwise remain unknown.
- A confirmed source zero, an unmatched institution, an unobserved award and
  an inaccessible source are different states. Do not turn all into zero.
- Preserve public-date precision. The same-day ordering rule is conservative:
  exclude a same-day release unless a separately approved timestamp policy
  establishes that it preceded the checkpoint.

## SEC coverage and R&D expansion

No callable SEC plugin was found after capability discovery and two tool
searches. Do not install an unrelated plugin, request tokens in chat or start a
paid service. The [official SEC APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)
are free and need no API key; they expose filings and standard, entity-wide
XBRL concepts. A specific third-party plugin can be used only if made available
and consistent with the $0 additional-spend constraint.

Replace the four-name hard-coded acquisition scope with a prospectively frozen
queue of all candidate SEC filers represented by cohort sponsors. Download
once per verified CIK, not once per trial. Use identified requests, at most two
requests/second, bounded retries, hash-checked cached responses and resumable
status. Stop/back off on 403/429; do not evade access controls. Inventory size
before considering bulk archives. Never promise SEC data for private/nonfiling
organizations or every historical period.

Initial standardized flow: US-GAAP `ResearchAndDevelopmentExpense` with its
original concept, USD unit, annual period and accession. Preserve cash, assets,
liabilities, revenue and operating cash flow using audited concept definitions.
Keep annual, quarterly and year-to-date observations distinct; no summing
overlapping YTD facts or mixing amendment versions. Select only filings public
before the trial checkpoint, including the version of a restatement available
then. Never attach a subsequently restated value through its old period date.

IFRS, company-specific tags and capitalized development costs need separate
concept/currency audits before harmonization. Standard Company Facts does not
include every custom tag; missing tags are not zero R&D. Older pre-XBRL data
may need a separately scoped structured extraction from original filings.
No NLP extraction is authorized by this checkpoint.

Primary R&D features proposed: latest eligible annual expense, period age,
observed/missing state, and growth or R&D/revenue only when periods, units and
positive denominators are comparable. New cash/assets ratios require matched
balance-sheet dates. Preserve the earlier B38 separately selected ratios rather
than silently altering its accepted baseline.

## Harness execution after mapping review

1. **Freeze inputs and queue.** Authenticate B38/B36/source manifests; save all
   target keys, candidate organizations, source choices and future feature
   allowlists. Preserve 112,938 rows and current labels/splits/unknowns.
2. **Bounded source pilot.** Acquire FY2006 plus one later development-year NIH
   export; inspect flat versus hierarchy/paginated tables, duplicate entities,
   totals, corrections, ID availability and actual release evidence. Pilot new
   company mappings across renamed, delisted, missing-R&D and nonfiling cases.
   No target results or holdout outcomes enter source/mapping work.
3. **Builder implementation.** New adapters, identity-evidence tables, cache,
   explicit source states and trial features. Do not overwrite B36/B38 or
   import/repair B35. Freeze exact metric definitions before model fitting.
4. **Data audit.** Check all used source hashes, complete pagination, source
   totals versus included mechanisms, one-to-many mappings, parent/child double
   counting, fiscal/report dates, currencies, durations and amendment history.
5. **Independent tests and replay.** Synthetic future-date, ambiguous-name,
   zero/missing, duplicate-parent, YTD, restatement, non-USD, ratios and exact-key
   tests; independent real-source spot checks and deterministic replay. Report
   known B35 full-suite failures without skipping them. Max three repairs per
   bounded implementation task; a new name does not reset a failed approach.
6. **Scale eligible sources.** Only after the pilot and audit pass. Publish
   matched/unmatched counts by sponsor type, year and phase. "All" means attempt
   coverage across the frozen candidate universe, not assume complete matches.
7. **Later matched model experiment.** Freeze a 2016 pilot and 2016–19 rolling
   comparisons before fitting. Design+sponsor baseline, source-availability
   control, then NIH values, SEC values/R&D and their combination on identical
   NCTs. Keep RF1000/HGB200 settings unless a distinct tuning protocol is frozen.
   Report AUC/AP for both classes, Brier/log loss, calibration, coverage and
   uncertainty. No model fitting is performed in this mapping checkpoint.

Before launching workers or models, get a fresh sanctioned usage reading and
record the new task's runtime/usage bounds. Preserve 7% weekly reserve, enter
conservative mode at 10%, $0 additional spend and the sealed 2024+ holdout.
The completed November 27 eight-hour window is not automatically renewed by
this checkpoint. New data/feature gains are hypotheses, not promised AUC gains.

## Checkpoint verification

Baseline feature SHA and dimensions were read directly and checked against the
saved manifest. Proposal/JSON/local links and `harness/check.py` are checked
separately from model correctness. Existing source rows, model weights and
evaluation files remain unchanged. Independent evaluation of the expanded
implementation is a future requirement, not established by this document.

Executed from the repository root, all exit 0:

- `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python phase-by-phase/harness/check.py`
  returned PASS.
- Standard-library JSON/hash/link validation checked all six recorded baseline
  hashes, both relative links in this proposal and the proposal-only status;
  returned PASS. This did not query new sources or fit a model.
- `git diff --check` returned no whitespace errors. No whole-suite rerun was
  needed for documentation-only changes; 760/2 is the earlier ORG1 result,
  not a newly executed test count.
