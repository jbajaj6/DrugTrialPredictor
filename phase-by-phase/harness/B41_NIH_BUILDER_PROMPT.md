# B41 NIH institution background and higher education R&D

Execute actual acquisition/matching/cleaning/feature code, not another plan.
Read AGENTS, structured-trials skill, execution/currentstate/recovery and top
B40/B41 ledger amendment. Own ONLY new `src/phase_by_phase/institution_resources_b41.py`,
`tests/test_institution_resources_b41.py`, `harness/B41_INSTITUTION_RESOURCES.md`
and freshignored b41 raw/processed outputs. B40 parallelworker ownsSEC. Never
edit its files/DB, oldmodules/evidence/coordinator docs or B35.

Authenticate NIH_SEC_EXPANSION_2026-11-30.json baseline pins before targetrows.
Keep all112938NCT/version/checkpointrows, inheriteddesign/sponsor/labels unchanged;
no results/holdoutlabels needed. Distinct sponsor/date/yearscope FIRST using
DuckDB projection, bounded2GiB/two threads/zero spill. Company/university
background sourcefacts stay separate entity-FY tables, then datedjoin to targets.
Do not query NIH pertrial. Cache each required yearonce with filters/rawheaders/
hashes/rowkeys/pagination/status; serialize enough lineage for independently
reproducible offlinechecks. No sourceoverwrite, paidservice or massblocking.

Sources: officialNIH Awards byLocation/Organization frozenannuals, starting
https://report.nih.gov/award/index.cfm?ot=&fy=2006&state=&ic=&fm=&orgid=&distr=&rfa=&om=n&pid=
and NIH historical organizationlookup withIPF/DUNS when available from
https://report.nih.gov/exporter-data-dictionary. Preserve sourceorganization/
location/mechanism,flatvsparentrollups andARRAexclusions. RePORTERcurrentarchive
is NOT interchangeable withfrozenAwards withoutseparatelabel. NIHawardsreceived
aren'tR&Dexpense! Add actualhighereducationresearchspending from officialNSF
HERD/AcademicR&D historicalinstitution-FYpublicdata/reports. Medicalschool,
life/healthfield,totalR&D andfundingsource different; preserve reportedunits,
revision/imputationflags,reportpublicationmetadata andinstitutionboundaries.
Don't silently substitute NIH funding for university R&D expense.

Userwantsfiscalyearinformationavailableforpredictionyear. Implement separate
sourceFY,sourceperiod,available_year/date,datebasis. Exactdocumentedrelease
beforecheckpointpreferred; neverusefullcurrentFYfuturetotal. Where only annual
releaseyear/scheduleknown, storeassumptionexplicitly with latestpossibledate
bound; primarystrict excludesunverifiedavailability. Also prepare separately
labeled `annual_release_policy` sensitivity when documented schedule supports
lag, not invented availability or archivecertainty. Unverifiedtoday-revised
historicalvalues stay flagged; no claimperfectpoint-in-timehistory. Useall
neededFYs for2005–19checkpoints if attainable,notonlyFY2006,carryearliereligible
yearwithage; censoredmissingfiscalperiodstaysunknown. Derivefetchyears from
cohort,notdownloadallmodernyears. No2024+outcomes/readinesschange.

Matchinguseramendment: do NOT abandon merelynonexact names. Deterministic
candidate retrieval plus agentresearch officialevidence for likelyaliases/
ambiguous highcoveragematches. Save raw/canonicalnames,localorgkey,NIHIPFifreal,
institutionlevel,matchmethod/confidence/evidenceURLandrelationshipvalidity.
Evidencebackedabbreviation/namechange canbeaccepted. Similarityaloneisn'tproof.
Hospital->university: retainhospitaldirectrecord plus distinctuniversity-family
backgroundfeatures for evidencedaffiliations. Userspecifically permitsbroad
rollup; whenaffiliation/datesunclear, create explicit assumed-familycandidate
state/sensitivitycolumn ratherthanclaimverifiedsameinstitution. Do notsilently
resolveunidentifiableinstitutions orbackfillmodernmergers. Neverparent+child
doublecount;groupaggregates must choose disjointentities,notduplicatewebsite
tables. Same institutionname/citycanappear multiplerows; classifybeforeaggregate.
Unknown/nonfundedconfirmedzero/unmatched/accessfailed distinct.

Deliver rawsourcecache,entityyearneeds,identitymatch/review/affiliationtables,
NIHfunding/awardyearfacts,HERDR&Dyearfacts,strict+policyseparatetrialfeatureviews,
column/provenanceguide and countfunnel byyear,sponsorclass,phase,matchtype,
affiliationassumption,availabilitybasis. No falsefullcoverage/noemptyfeatures
claimedcomplete. Actualcoveragenumbers and sourcegaps matter. No modelrequired
inthisbackgroundtask; B40 finishesfinancialprediction independently. Latercombined
model is a separatelyfrozen experiment afterbothbranchesaccepted.

Runfocusedfixturesfirst: aliascollisions,fuzzymatchcan'tselfverify,hospital/
universitydupes,entitylevel,ambiguousparentflags,annualreleasevsFY,samedayfuture,
revision,units,missingzero,completepagination,actualDuckDBjoins and rowretention.
Sourcepilotthenfullneededyear replay when checks pass. Independentreviewbefore
acceptance; max3targetedrepairs; recordcommands/exits/times/hashes. KnownB35two
failuresretained,norepairorreset. Max3600seconds,$0,7reserve/10conservative.
Ifnetwork/permissionsblock actualdata, preservetestcode/cacheandhandoff exact
root-runcommands; no repeatedCLIalternatives/no paidfallback/no fabricatedjoins.
