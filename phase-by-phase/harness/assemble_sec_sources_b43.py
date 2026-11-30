"""Staged execution of unchanged final B40 functions, not a collector repair.

Complete candidate generation is retained, but cached candidate evidence and
every resolved CIK's metadata precede needed CompanyFacts. Unreviewed candidate
identities remain explicitly incomplete. No model or outcome read is performed.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import time

import pandas as pd

from phase_by_phase import sec_expansion_b40 as b40


def replay_mapping(initial_mapping, submissions, accepted):
    """The exact final B40 alias/reconciliation ordering, without overrides."""
    mapping=initial_mapping.copy(deep=True)
    for raw,info in b40.pilot.ISSUERS.items():
        select=mapping.normalized_name.eq(raw) & mapping.cik.isna() & ~mapping.mapping_state.eq('review_collision')
        mapping.loc[select,['cik','mapping_state','confidence','evidence_url']]=[
            info['cik'],'documented_B36_alias','inherited_official_filing_alias',info['evidence']]
    mapping=b40.reconcile_submissions(mapping,submissions)
    mapping=b40.apply_reviewed_aliases(mapping,accepted)
    for i,row in mapping.iterrows():
        if pd.isna(row.cik) and row.mapping_state=='review_candidate':
            tried=set(json.loads(row.candidate_ciks)) & submissions.keys()
            mapping.loc[i,'identity_review_state']='candidate_submissions_checked_alias_review_pending' if tried else 'review_unattempted'
    mapping['cik']=mapping.cik.astype('Int64')
    return mapping


def collect_companyfacts(needs,get,guard,on_state):
    """Isolate only strict per-source schema rejection; global failures propagate.

    In particular a string CIK is NOT converted to an integer. The exact B40
    comparison remains unchanged and rejected bytes supply no normalized facts.
    """
    facts=[];states=[]
    for cik,needed in needs.groupby('cik',sort=True):
        guard();cik=int(cik);url=f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json'
        state=dict(cik=cik,url=url,state='not_attempted_time_or_access_block')
        try:
            data,meta=get(url,'one_needed_companyfacts_at_final_max_checkpoint')
            value=json.loads(data)
            state.update(meta)
            if value.get('cik')!=cik or not isinstance(value.get('facts'),dict):
                state.update(state='schema_rejected_unknown',reason='unchanged_B40_CompanyFacts_CIK_schema_mismatch',
                    reported_cik=value.get('cik'),reported_cik_type=type(value.get('cik')).__name__,
                    facts_type=type(value.get('facts')).__name__,normalized_rows=0,
                    interpretation='No financial value inferred; raw bytes retained; no CIK coercion')
            else:
                part=b40.normalize_facts(value,cik,needed.max_checkpoint.max());facts.append(part)
                state.update(state='downloaded',rows=len(part),normalization_max_checkpoint=str(needed.max_checkpoint.max()))
        except FileNotFoundError:
            state['state']='no_companyfacts_404'
        states.append(state)
        on_state(state,len(states),int(needs.cik.nunique()))
    return facts,states


def run(scope_dir: Path, cache: Path, out: Path, reviews: Path, interrupted: Path,
        interrupted_pid: int, max_seconds: int=3600,prior_staged_attempt: Path | None=None):
    started=time.monotonic()
    if (cache/'ACCESS_STOP.json').exists():
        raise b40.AccessStopped('Preserved cache has ACCESS_STOP; staged execution prohibited')
    try:
        os.kill(interrupted_pid,0)
    except ProcessLookupError:
        pass
    else:
        raise RuntimeError('Original acquisition PID still exists; no concurrent SEC client permitted')
    if shutil.disk_usage(b40.ROOT).free<8*1024**3:
        raise RuntimeError('Less than 8GiB free disk')
    sm=b40.verify(scope_dir,'B40_scope')
    auth=b40.authenticate()
    if auth!=sm['authenticated']:
        raise ValueError('Authenticated scope mismatch')
    b40.fresh(out)
    script=Path(__file__).resolve()
    b40.dump(out/'execution_contract.json',dict(script=str(script),script_sha256=b40.sha(script),
        frozen_b40_code_sha256=b40.sha(Path(b40.__file__)),scope_manifest_sha256=b40.sha(scope_dir/'manifest.json'),
        review_manifest_sha256=b40.sha(reviews),interrupted_pid=interrupted_pid,interrupted_pid_absent=True,
        interrupted_output=str(interrupted),interrupted_exit=130,interrupted_signal='SIGINT',
        initial_access_stop_present=False,max_seconds=max_seconds,additional_spend_usd=0,
        identity_review_complete=False,route='unchanged_frozen_function_composition_not_parser_repair'))
    oldfiles={str(p.relative_to(interrupted)):b40.sha(p) for p in sorted(interrupted.rglob('*')) if p.is_file()}
    b40.dump(out/'interrupted_output_inventory.json',oldfiles)
    if prior_staged_attempt is not None:
        prior_files={str(p.relative_to(prior_staged_attempt)):b40.sha(p) for p in sorted(prior_staged_attempt.rglob('*')) if p.is_file()}
        b40.dump(out/'prior_staged_attempt_inventory.json',dict(path=str(prior_staged_attempt),files_sha256=prior_files,
            reason='orchestrator repair1 strict-schema source isolation; frozen B40 unchanged'))
    journal=cache/'requests.jsonl'
    prior_journal=journal.read_bytes() if journal.exists() else b''
    (out/'interrupted_requests.jsonl').write_bytes(prior_journal)
    prior_records=[json.loads(line) for line in prior_journal.splitlines() if line.strip()]
    forbidden=[r for r in prior_records if r.get('http_status') in (401,403,407,429)]
    if forbidden:
        raise b40.AccessStopped('Prior request journal contains an access denial; no continuation')
    known404={r['url'] for r in prior_records if r.get('http_status')==404}
    initial=[]
    for p in sorted(cache.glob('*.json')):
        if not re.fullmatch(r'[0-9a-f]{64}\.json',p.name):
            continue
        meta=json.loads(p.read_text())
        if hashlib.sha256(meta['url'].encode()).hexdigest()!=p.stem:
            raise ValueError('Initial cache URL/key mismatch')
        initial.append(dict(metadata_file=str(p),metadata_sha256=b40.sha(p),body_file=str(p.with_suffix('.body')),
                            url=meta['url'],body_sha256=meta['sha256'],bytes=meta.get('bytes')))
    b40.dump(out/'initial_cache_inventory.json',initial)
    scope=pd.read_parquet(scope_dir/'sponsor_scope.parquet')
    targets=pd.read_parquet(scope_dir/'targets.parquet')
    client=b40.SECClient(cache)
    used={};blockers=[];last_quota=0.0

    def guard():
        nonlocal last_quota
        if time.monotonic()-started>=max_seconds:
            raise TimeoutError('Staged SEC execution wall cap')
        if (cache/'ACCESS_STOP.json').exists() or client.stopped:
            raise b40.AccessStopped('SEC access stop observed; no subsequent requests')
        if shutil.disk_usage(b40.ROOT).free<8*1024**3:
            raise RuntimeError('Disk reserve below8GiB')
        if time.monotonic()-last_quota>=60:
            b40.old.monitor_usage(out)
            last_quota=time.monotonic()

    def get(url,purpose):
        guard()
        if url in known404:
            raise FileNotFoundError('Preserved HTTP404: '+url)
        data,meta=client.get(url)
        key=hashlib.sha256(url.encode()).hexdigest()
        if hashlib.sha256(data).hexdigest()!=meta['sha256']:
            raise ValueError('Used source byte hash mismatch')
        used.setdefault(url,dict(url=url,body_sha256=meta['sha256'],body_file=str(cache/(key+'.body')),
            metadata_file=str(cache/(key+'.json')),metadata_sha256=b40.sha(cache/(key+'.json')),purposes=[]))['purposes'].append(purpose)
        return data,meta

    guard()
    b40.dump(out/'inherited_cache_lineage.json',b40.seed_authenticated_pilot_cache(client))
    names_bytes,name_evidence=get(b40.NAME_URL,'complete_official_names_index')
    names=b40.parse_names(names_bytes)
    names.to_parquet(out/'official_names.parquet',index=False)
    b40.dump(out/'name_source.json',name_evidence)
    accepted,review_audit=b40.reviewed_aliases(reviews,scope,client)
    b40.dump(out/'reviewed_alias_evidence.json',review_audit)
    for e in review_audit:
        get(e['evidence_url'],'reviewed_alias_evidence')
    with b40.connect() as con:
        candidates=b40.candidate_map(scope,names,con)
        initial_mapping=b40.resolve_names(scope,candidates,len(names)>0)
        if accepted:
            imported=pd.DataFrame([dict(raw_name=e['raw_name'],cik=e['cik'],official_name=e['official_name'],
                evidence_url=e['evidence_url'],method='reviewed_alias_research_seed') for e in accepted])
            candidates=pd.concat([candidates,imported],ignore_index=True).drop_duplicates()
            by_name=candidates.groupby('raw_name').cik.agg(lambda v:json.dumps(sorted(set(map(int,v)))))
            initial_mapping['candidate_ciks']=initial_mapping.raw_name.map(by_name).fillna('[]')
        con.register('research_candidates',candidates);con.register('research_scope',scope)
        queue=con.execute('''SELECT c.cik,sum(s.trial_count) AS covered
            FROM (SELECT DISTINCT raw_name,cik FROM research_candidates) c
            JOIN research_scope s USING(raw_name) GROUP BY c.cik ORDER BY covered DESC,c.cik''').fetchall()
    candidate_ciks={int(cik) for cik,_ in queue}
    # Load every cached candidate, not only the current exact-name resolutions.
    allowed=candidate_ciks | {e['cik'] for e in accepted} | {i['cik'] for i in b40.pilot.ISSUERS.values()}
    submissions={};identity_evidence=[];selection=[]

    def load_submission(cik,purpose):
        url=f'https://data.sec.gov/submissions/CIK{cik:010d}.json'
        data,meta=get(url,purpose);sub=json.loads(data)
        if int(sub.get('cik',-1))!=cik:
            raise ValueError('Submissions CIK mismatch')
        submissions[cik]=sub
        recent=sub.get('filings',{}).get('recent',{}).get('filingDate',[])
        identity_evidence.append(dict(cik=cik,**meta,name=sub.get('name'),formerNames=sub.get('formerNames',[]),
            recent_filing_min_date=min(recent) if recent else None,
            historical_filing_files=sub.get('filings',{}).get('files',[]),
            earliest_filing_interpretation='recent array may be truncated; minimum is NOT evidence of first-ever filing or entity inception'))

    for entry in initial:
        match=re.fullmatch(r'https://data\.sec\.gov/submissions/CIK([0-9]{10})\.json',entry['url'])
        selected=bool(match and int(match[1]) in allowed)
        selection.append(dict(**entry,selected_for_candidate_reconciliation=selected))
        if selected:
            load_submission(int(match[1]),'all_initial_cached_candidate_metadata')
    # Alias evidence may itself be a cached submissions document not initially
    # present in the snapshot; load it through the same verified client.
    for e in accepted:
        if e['cik'] not in submissions:
            url=f'https://data.sec.gov/submissions/CIK{e["cik"]:010d}.json'
            if (cache/(hashlib.sha256(url.encode()).hexdigest()+'.json')).exists():
                load_submission(e['cik'],'review_seed_cached_metadata')
    b40.dump(out/'cache_selection_inventory.json',selection)
    metadata_states={};rounds=[]
    while True:
        guard()
        mapping=replay_mapping(initial_mapping,submissions,accepted)
        resolved=set(map(int,mapping.cik.dropna()))
        missing=sorted(resolved-submissions.keys()-metadata_states.keys())
        rounds.append(dict(round=len(rounds)+1,resolved_ciks=len(resolved),verified_submissions=len(submissions),missing_resolved_ciks=missing))
        b40.dump(out/f'metadata_round_{len(rounds):03d}.json',rounds[-1])
        if not missing:
            break
        for cik in missing:
            try:
                load_submission(cik,'resolved_accepted_metadata_completion')
                metadata_states[cik]='verified'
            except FileNotFoundError:
                metadata_states[cik]='no_submissions_404'
                blockers.append(f'Accepted CIK{cik} lacks submissions metadata (404); identity metadata incomplete')
    # Recompute only through the frozen identity-validity SQL.
    mapping=replay_mapping(initial_mapping,submissions,accepted)
    with b40.connect() as con:
        needs=b40.needed_cik_years(targets,mapping,con)
    metadata_complete=all(int(cik) in submissions for cik in mapping.cik.dropna())
    mapping.to_parquet(out/'identity_mapping.parquet',index=False)
    candidates.to_parquet(out/'identity_candidates.parquet',index=False)
    needs.to_parquet(out/'company_year_needed.parquet',index=False)
    candidate_states=pd.DataFrame([dict(cik=int(cik),retrieval_trial_coverage=int(covered),
        metadata_state='verified_cached_or_resolved_metadata' if int(cik) in submissions else
        metadata_states.get(int(cik),'candidate_metadata_unattempted'),
        identity_review_state='candidate_metadata_not_identity_adjudication') for cik,covered in queue])
    candidate_states.to_parquet(out/'candidate_metadata_states.parquet',index=False)
    b40.dump(out/'accepted_metadata_completion.json',dict(complete=metadata_complete,
        resolved_ciks=sorted(set(map(int,mapping.cik.dropna()))),
        missing_metadata_ciks=sorted(set(map(int,mapping.cik.dropna()))-submissions.keys()),rounds=rounds))
    b40.dump(out/'identity_evidence.json',identity_evidence)
    b40.dump(out/'source_progress.json',dict(identity_states=mapping.mapping_state.value_counts().to_dict(),
        review_states=mapping.identity_review_state.value_counts().to_dict(),needed_ciks=int(needs.cik.nunique()),
        submissions_downloaded=len(submissions),candidate_ciks=len(queue),identity_review_complete=False,
        accepted_metadata_complete=metadata_complete,metadata_states=metadata_states,
        candidate_metadata_states=candidate_states.metadata_state.value_counts().to_dict(),blockers=blockers))
    def financial_progress(state,index,total):
        # Progress files are fresh stage outputs, never edits of old outputs.
        b40.dump(out/f'company_progress_{index:04d}.json',state)
        if index%10==0:
            print(json.dumps(dict(stage='companyfacts',completed=index,needed=total,seconds=time.monotonic()-started)),flush=True)
    facts,source_states=collect_companyfacts(needs,get,guard,financial_progress)
    blockers.extend(f'CIK{s["cik"]}: strict CompanyFacts schema rejected; unknown' for s in source_states if s['state']=='schema_rejected_unknown')
    allfacts=pd.concat(facts,ignore_index=True) if facts else b40.normalize_facts({},0,'2020-01-01')
    allfacts.to_parquet(out/'company_facts.parquet',index=False)
    b40.dump(out/'taxonomy_audit.json',dict(namespace_forms_units=allfacts.groupby(['namespace','concept','unit','form','period_kind','reason'],dropna=False).size().reset_index(name='rows').to_dict('records'),
        custom_tags='not provided by standard CompanyFacts; missing remains unknown',foreign='IFRS/foreign forms not enabled without separate audit; unknown',
        quarterly_YTD='retained separately for audit; not summed or modeled',historical_range='all eligible prior observations retained for carry-forward; no same-FY requirement'))
    b40.dump(out/'company_source_states.json',source_states)
    b40.dump(out/'used_source_inventory.json',list(used.values()))
    b40.dump(out/'resource_usage.json',dict(**client.stats,seconds=time.monotonic()-started,peak_rss_bytes=b40.peak_rss(),duckdb_spill_bytes=0,
        fact_output_bytes=(out/'company_facts.parquet').stat().st_size,free_disk_bytes=shutil.disk_usage(b40.ROOT).free))
    final_journal=journal.read_bytes()
    (out/'requests_after_staged.jsonl').write_bytes(final_journal)
    complete=metadata_complete and not blockers and all(s['state'] in ('downloaded','no_companyfacts_404') for s in source_states)
    return b40.finish(out,'B40_sources',scope_manifest_sha256=b40.sha(scope_dir/'manifest.json'),authenticated=sm['authenticated'],
        blockers=blockers,source_complete=complete,acquisition_complete=complete,identity_review_complete=False,
        review_manifest_sha256=b40.sha(reviews),identity_states=mapping.mapping_state.value_counts().to_dict(),candidate_names=int(candidates.raw_name.nunique()),
        facts=len(allfacts),requested_ciks=len(source_states),assembly_script_sha256=b40.sha(script),
        accepted_metadata_complete=metadata_complete,candidate_ciks=len(queue),cached_candidate_submissions=len(submissions),
        initial_requests_sha256=hashlib.sha256(prior_journal).hexdigest(),final_requests_sha256=hashlib.sha256(final_journal).hexdigest(),
        seconds=time.monotonic()-started,status='completed_pending_independent_source_feature_review')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['scope','cache','out','reviews','interrupted']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--interrupted-pid',type=int,required=True)
    p.add_argument('--max-seconds',type=int,default=3600)
    p.add_argument('--prior-staged-attempt',type=Path)
    a=p.parse_args()
    lockfile=a.cache/'.b43_staged_execution.lock'
    with lockfile.open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:
            result=run(a.scope,a.cache,a.out,a.reviews,a.interrupted,a.interrupted_pid,a.max_seconds,a.prior_staged_attempt)
        except BaseException as exc:
            if a.out.exists():
                b40.dump(a.out/'execution_failure.json',dict(error=repr(exc),script_sha256=b40.sha(Path(__file__)),source_complete=False,
                    identity_review_complete=False,access_stop_present=(a.cache/'ACCESS_STOP.json').exists()))
            raise
    print(json.dumps({k:v for k,v in result.items() if k not in ['policy','authenticated','output_sha256']},default=str),flush=True)


if __name__=='__main__':
    main()
