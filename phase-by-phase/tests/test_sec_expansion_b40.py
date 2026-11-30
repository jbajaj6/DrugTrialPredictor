"""B40 identity, chronology, bounded joins and actual frozen-estimator tests."""
import json
from pathlib import Path
from urllib.error import HTTPError

import numpy as np
import pandas as pd
import pytest
from phase_by_phase import sec_expansion_b40 as s


def targets(dates=('2016-01-01','2016-06-01')):
    return pd.DataFrame({'nct_id':[f'N{i}' for i in range(len(dates))],
        'first_public_nct_version':1,'first_public_date':pd.to_datetime(list(dates)),
        'raw_name':'Example Inc.','normalized_name':'example inc.','lead_sponsor_class':'INDUSTRY'})


def mapping(raw='Example Inc.'):
    return pd.DataFrame([{'raw_name':raw,'cik':1,'mapping_state':'exact_unique_official_name','valid_from':None,'valid_to':None}])


def fact(val=10, filed='2015-03-01', end='2014-12-31', **kwargs):
    return {'val':val,'filed':filed,'end':end,'accn':'a','form':'10-K',**kwargs}


def facts(items, concept='Assets', unit='USD', namespace='us-gaap'):
    return s.normalize_facts({'facts':{namespace:{concept:{'units':{unit:items}}}}},1,'2020-01-01')


def joined(fs, ts=None, mp=None):
    with s.connect() as con:
        return s.dated_join(targets() if ts is None else ts, mapping() if mp is None else mp, fs, con)


def test_all_name_scope_industry_and_exact_dates():
    ts=targets(); extra=ts.iloc[:1].assign(nct_id='N2',raw_name='University',lead_sponsor_class='OTHER')
    with s.connect() as con: scope,needs=s.make_scope(pd.concat([ts,extra]),con)
    assert len(scope)==2 and scope.trial_count.sum()==3 and scope.industry_trial_count.sum()==2
    assert len(needs)==2 and needs.checkpoint_year.tolist()==[2016,2016]
    assert scope.loc[scope.raw_name.eq('Example Inc.'),'max_checkpoint'].iloc[0]==pd.Timestamp('2016-06-01')
    with s.connect() as con:
        with pytest.raises(ValueError,match='collision'):s.make_scope(pd.concat([ts,ts.iloc[:1]]),con)


def test_official_names_former_delisted_collision_suffix_is_not_proof():
    body=b'Example Inc:0000000001:\nEXAMPLE INC:0000000002:\nDefunct Research Inc:0000000003:\n'
    names=s.parse_names(body)
    ts=targets().iloc[:1]
    with s.connect() as con:
        scope,_=s.make_scope(ts,con); c=s.candidate_map(scope,names,con)
    m=s.resolve_names(scope,c,True)
    assert m.mapping_state.iloc[0]=='review_candidate' and pd.isna(m.cik.iloc[0])
    names=s.parse_names(b'Example Inc.:1:\nEXAMPLE INC.:2:\n')
    with s.connect() as con:c=s.candidate_map(scope,names,con)
    assert s.resolve_names(scope,c,True).mapping_state.iloc[0]=='review_collision'
    dead=s.parse_names(b'Defunct Research Inc:3:\n')
    assert dead.cik.tolist()==[3]  # no ticker/current exchange membership required
    assert s.name_key('  A   B ' )=='a b'
    assert s.candidate_key('A B, INC.')=='a b'


def test_documented_former_alias_dates_are_required():
    sub={'formerNames':[{'name':'Old Name','from':'2010-01-01','to':'2014-12-31'}, {'name':'Bad','from':'2015-01-01','to':'2010-01-01'}]}
    assert len(s.former_matches(' old name ',sub))==1
    assert not s.former_matches('old',sub) and not s.former_matches('bad',sub)
    wide,_=joined(facts([fact()]),mp=mapping().assign(valid_from='2010-01-01',valid_to='2016-02-01'))
    assert wide.sec_mapped.tolist()==[1,0] and pd.isna(wide.sec_raw_Assets.iloc[1])


def resolved_name(raw='Old Legal Name Inc', official=None):
    ts=targets().iloc[:1].assign(raw_name=raw)
    names=s.parse_names(f'{official or raw}:1:\n'.encode())
    with s.connect() as con:
        scope,_=s.make_scope(ts,con); candidates=s.candidate_map(scope,names,con)
    return scope,s.resolve_names(scope,candidates,True)


def test_exact_official_match_cannot_bypass_known_former_name_interval():
    _,mp=resolved_name()
    assert mp.cik.iloc[0]==1
    sub={1:{'name':'New Legal Name','formerNames':[
        {'name':'Old Legal Name Inc','from':'2010-01-01','to':'2015-12-31'}]}}
    mp=s.reconcile_submissions(mp,sub)
    wide,_=joined(facts([fact()]),targets(('2015-06-01','2019-01-01')).assign(raw_name='Old Legal Name Inc'),mp)
    assert wide.sec_mapped.tolist()==[1,0] and pd.isna(wide.sec_raw_Assets.iloc[1])
    assert mp.valid_to.iloc[0]=='2015-12-31'


def test_disjoint_former_intervals_are_not_replaced_by_envelope():
    _,mp=resolved_name()
    sub={1:{'formerNames':[{'name':'Old Legal Name Inc','from':'2010-01-01','to':'2012-12-31'},
                           {'name':'Old Legal Name Inc','from':'2015-01-01','to':'2017-12-31'}]}}
    mp=s.reconcile_submissions(mp,sub)
    ts=targets(('2011-06-01','2014-06-01','2016-06-01','2019-01-01')).assign(raw_name='Old Legal Name Inc')
    wide,_=joined(facts([fact(filed='2010-03-01',end='2009-12-31')]),ts,mp)
    assert wide.sec_mapped.tolist()==[1,0,1,0]
    with s.connect() as con: needs=s.needed_cik_years(ts,mp,con)
    assert needs.checkpoint_year.tolist()==[2011,2016]
    assert mp.mapping_state.iloc[0]=='documented_former_name_multiple_intervals'


def test_malformed_or_cross_CIK_former_validity_does_not_fall_back_to_exact():
    _,mp=resolved_name()
    invalid={1:{'formerNames':[{'name':'Old Legal Name Inc','from':'2010','to':None}]}}
    result=s.reconcile_submissions(mp,invalid)
    assert result.cik.isna().all() and result.mapping_state.eq('review_conflicting_name_validity').all()
    mp['candidate_ciks']='[1,2]'
    former={'formerNames':[{'name':'Old Legal Name Inc','from':'2010-01-01','to':'2017-01-01'}]}
    assert s.reconcile_submissions(mp,{1:former,2:former}).cik.isna().all()


def test_token_acronym_retrieval_is_candidate_only_and_no_candidate_is_not_exhausted():
    ts=targets(('2016-01-01','2016-02-01','2016-03-01')).assign(raw_name=['Distinctive Therapeutics','DPI','Unfindable'])
    names=s.parse_names(b'Distinctive Oncology LLC:1:\nDistinct Pharma International Inc:2:\n')
    with s.connect() as con:
        scope,_=s.make_scope(ts,con); c=s.candidate_map(scope,names,con)
    assert 'token_research_candidate' in set(c.method)
    assert c[c.raw_name.eq('DPI')].method.eq('acronym_research_candidate').any()
    mp=s.resolve_names(scope,c,True)
    assert mp.cik.isna().all()
    assert mp.loc[mp.raw_name.eq('Unfindable'),'mapping_state'].item()=='generated_no_candidate_review_unattempted'


def test_no_source_empty_official_index_is_explicit_unknown():
    names=pd.DataFrame(columns=['official_name','normalized_name','candidate_name','cik','evidence_url'])
    with s.connect() as con:
        scope,_=s.make_scope(targets(),con); c=s.candidate_map(scope,names,con)
    mp=s.resolve_names(scope,c,False)
    assert c.empty and mp.mapping_state.eq('no_source_access').all()
    assert mp.candidate_generation_state.eq('source_blocked').all()


def reviewed_entry():
    body=b'Legacy Therapeutics is the former legal name of Modern Biopharma Inc, CIK 789.'
    return body,{'raw_name':'Legacy Therapeutics','cik':789,'decision':'accept','reviewer':'identity_auditor',
        'rationale':'Official filing identifies the same legal registrant under the former name for this interval.',
        'evidence_url':'https://www.sec.gov/Archives/edgar/data/789/0000789/document.htm',
        'evidence_sha256':s.hashlib.sha256(body).hexdigest(),'evidence_excerpt':body.decode(),
        'official_name':'Modern Biopharma Inc','relationship':'direct_entity_alias',
        'valid_from':'2010-01-01','valid_to':'2015-12-31'}


def test_evidence_bound_review_import_discovers_disjoint_rename(tmp_path):
    body,entry=reviewed_entry()
    class Client:
        def get(self,url):return body,{'url':url,'sha256':s.hashlib.sha256(body).hexdigest()}
    scope,mp=resolved_name('Legacy Therapeutics','Modern Biopharma Inc')
    assert mp.cik.isna().all()  # no substring, suffix or current-ticker assumption
    path=tmp_path/'review.json';path.write_text(json.dumps({'schema':'B40_reviewed_aliases_v1','entries':[entry]}))
    accepted,audit=s.reviewed_aliases(path,scope,Client())
    assert audit[0]['review_manifest_sha256']==s.sha(path)
    result=s.apply_reviewed_aliases(mp,accepted)
    assert result.cik.item()==789 and result.mapping_state.item()=='documented_reviewed_alias'
    wide,_=joined(facts([fact()]),targets(('2015-06-01','2019-06-01')).assign(raw_name='Legacy Therapeutics'),result)
    assert wide.sec_mapped.tolist()==[1,0]
    entry['evidence_sha256']='0'*64
    path.write_text(json.dumps({'schema':'B40_reviewed_aliases_v1','entries':[entry]}))
    with pytest.raises(ValueError,match='hash mismatch'):s.reviewed_aliases(path,scope,Client())


def test_review_cannot_erase_official_dates_or_infer_parent(tmp_path):
    _,mp=resolved_name('Legacy Therapeutics')
    mp=s.reconcile_submissions(mp,{1:{'formerNames':[{'name':'Legacy Therapeutics','from':'2012-01-01','to':'2013-12-31'}]}})
    body,entry=reviewed_entry();entry['cik']=1
    result=s.apply_reviewed_aliases(mp,[entry])
    assert json.loads(result.validity_intervals.item())==[{'from':'2012-01-01','to':'2013-12-31'}]
    entry['valid_from']='2018-01-01';entry['valid_to']='2019-01-01'
    assert s.apply_reviewed_aliases(mp,[entry]).cik.isna().all()
    entry['relationship']='current_parent'
    path=tmp_path/'review.json';path.write_text(json.dumps({'schema':'B40_reviewed_aliases_v1','entries':[entry]}))
    with pytest.raises(ValueError,match='parent inference'):s.reviewed_aliases(path,pd.DataFrame({'raw_name':['Legacy Therapeutics']}),None)


def test_future_same_day_and_restatement_are_checkpoint_specific():
    fs=facts([fact(10),fact(99,filed='2016-01-01'),fact(20,filed='2016-03-01'),fact(900,filed='2024-01-01')])
    wide,long=joined(fs)
    assert wide.sec_raw_Assets.tolist()==[10,20]
    assert long.filed.max()==pd.Timestamp('2016-03-01')
    assert (long.filed<long.checkpoint).all()
    assert wide.sec_age_days_Assets.tolist()==[366,518]


def test_latest_period_wins_and_conflict_unknown():
    fs=facts([fact(10),fact(99,filed='2015-12-01',end='2013-12-31')])
    assert joined(fs)[0].sec_raw_Assets.tolist()==[10,10]
    fs=facts([fact(10),fact(20,accn='b')])
    wide,long=joined(fs)
    assert wide.sec_raw_Assets.isna().all() and long.state.eq('conflicting_same_period_filing_date').all()


@pytest.mark.parametrize('unit,namespace,kwargs,reason',[
    ('EUR','us-gaap',{},'non_USD_unknown'),
    ('USD','ifrs-full',{},'foreign_taxonomy_not_audited'),
    ('USD','us-gaap',{'start':'2014-01-01'},'invalid_instant_form_or_period'),
    ('USD','us-gaap',{'form':'20-F'},'invalid_instant_form_or_period'),
])
def test_units_namespace_forms_preserved_unknown(unit,namespace,kwargs,reason):
    fs=facts([fact(**kwargs)],unit=unit,namespace=namespace)
    assert len(fs)==1 and fs.reason.iloc[0]==reason
    assert fs.unit.iloc[0]==unit and fs.namespace.iloc[0]==namespace
    assert joined(fs)[0].sec_raw_Assets.isna().all()


def test_annual_RD_YTD_quarterly_and_zero_are_separate():
    fs=facts([fact(0,start='2014-01-01'),fact(50,start='2014-07-01',form='10-Q'),fact(60,start='2014-10-01',form='10-Q')],concept='ResearchAndDevelopmentExpense')
    assert set(fs.period_kind)=={'annual','YTD_or_other','quarterly'}
    assert fs.eligible.sum()==1
    wide,long=joined(fs)
    assert wide.sec_raw_ResearchAndDevelopmentExpense.eq(0).all()
    assert wide.sec_observed_ResearchAndDevelopmentExpense.eq(1).all()
    assert wide.sec_raw_Assets.isna().all() and wide.sec_observed_Assets.eq(0).all()
    assert len(long)==2 and long.accn.eq('a').all()


def test_period_end_after_filed_and_nonfinite_are_rejected():
    assert facts([fact(end='2015-04-01'),fact(float('nan')),fact(True)]).empty


def test_ratios_require_positive_matched_endpoint_currency_and_negative_log():
    fs=pd.concat([facts([fact(100)]),facts([fact(10)],concept='CashAndCashEquivalentsAtCarryingValue'),facts([fact(-20,start='2014-01-01')],concept='ResearchAndDevelopmentExpense')])
    wide,_=joined(fs)
    assert wide.sec_cash_assets.eq(.1).all() and wide.sec_rd_assets.eq(-.2).all()
    assert wide.sec_signedlog1p_ResearchAndDevelopmentExpense.eq(-np.log1p(20)).all()
    mismatch=fs.copy();mismatch.loc[mismatch.concept.eq('ResearchAndDevelopmentExpense'),'end']=pd.Timestamp('2014-12-30')
    assert joined(mismatch)[0].sec_rd_assets.isna().all()
    zero=fs.copy();zero.loc[zero.concept.eq('Assets'),'value']=0
    assert joined(zero)[0].sec_cash_assets.isna().all()


def test_retained_unknown_unmapped_noarm_missing_phase():
    ts=targets().assign(arm_rows_missing=True,phase_category='MISSING_PHASE')
    wide,long=joined(facts([]),ts, mapping().assign(cik=pd.Series([None],dtype='Int64'),mapping_state='exhausted_no_candidate'))
    assert len(wide)==2 and long.empty and wide.arm_rows_missing.all()
    assert wide.phase_category.eq('MISSING_PHASE').all() and wide.sec_mapped.eq(0).all()
    assert wide.sec_raw_Assets.isna().all()


def test_company_year_deduplicates_CIK_not_dates():
    ts=targets().assign(raw_name=['Example Inc.','Alias'])
    mp=pd.concat([mapping(),mapping('Alias')],ignore_index=True)
    with s.connect() as con:needs=s.needed_cik_years(ts,mp,con)
    assert len(needs)==1 and needs.trial_count.iloc[0]==2
    assert needs.min_checkpoint.iloc[0]!=needs.max_checkpoint.iloc[0]


def training_rows():
    rng=np.random.default_rng(42);n=80
    columns=set(s.b.NUM+s.b.FLAGS+s.b.SPONSOR+s.COVERAGE+s.VALUES)
    frame=pd.DataFrame({c:rng.normal(size=n) for c in columns})
    for c in s.b.CAT:frame[c]='training'
    frame['sec_signedlog1p_Assets']=np.nan
    frame['completion_label']=np.tile([0,1],40)
    return frame


@pytest.mark.parametrize('name',s.MODELS)
def test_actual_fixed_fit_train_only_and_forbidden_counterfactual(name):
    frame=training_rows();model=s.make_model(name,'design+sponsor+secvalues')
    model.fit(frame,frame.completion_label)
    estimator=model.named_steps['model']
    if name=='random_forest':assert (estimator.n_estimators,estimator.min_samples_leaf,estimator.n_jobs)==(1000,5,2)
    else: assert (estimator.n_iter_,estimator.max_leaf_nodes,estimator.min_samples_leaf,estimator.l2_regularization)==(200,15,20,1)
    pre=model.named_steps['preprocess'];stats=pre.named_transformers_['numeric'].named_steps['impute'].statistics_.copy()
    va=frame.iloc[:4].copy()
    for c in s.b.CAT:va[c]='validation_only'
    va['estimated_enrollment_count']=1e12
    altered=va.assign(completion_label=1-va.completion_label,overall_status='FORBIDDEN',cik=999,sec_raw_Assets=1e99)
    np.testing.assert_allclose(model.predict_proba(va),model.predict_proba(altered))
    np.testing.assert_equal(stats,pre.named_transformers_['numeric'].named_steps['impute'].statistics_)
    assert all('validation_only' not in c for c in pre.named_transformers_['categorical'].named_steps['encode'].categories_)
    assert not set(s.VALUES)&set(s.COVERAGE)


def test_projection_and_bounded_duckdb():
    source=Path(s.__file__).read_text()
    assert "SET memory_limit='2GiB'" in source and "SET max_temp_directory_size='0B'" in source
    assert 'SELECT f.nct_id, f.first_public_nct_version' in source
    assert 'completion_operations_b35' not in source and 'companyfacts.zip' not in source
    with s.connect() as con:
        assert con.execute("SELECT current_setting('threads')").fetchone()[0]==2
        assert con.execute("SELECT current_setting('max_temp_directory_size')").fetchone()[0]=='0 bytes'


def test_authentication_failure_precedes_row_access(monkeypatch,tmp_path):
    monkeypatch.setattr(s.old,'checked',lambda *args: (_ for _ in ()).throw(ValueError('bad pin')))
    monkeypatch.setattr(pd,'read_parquet',lambda *args,**kwargs:pytest.fail('row access'))
    with pytest.raises(ValueError,match='bad pin'):s.scope_stage(tmp_path/'never')


def test_per_CIK_cache_and_official_TLS_identified_request(monkeypatch,tmp_path):
    monkeypatch.setattr(s,'ROOT',tmp_path);(tmp_path/'data/raw').mkdir(parents=True)
    state={'requests':0}
    class Response:
        status=200
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def geturl(self):return 'https://data.sec.gov/api/xbrl/companyfacts/CIK0000000001.json'
        def read(self,n):return b'{"cik":1,"facts":{}}'
    def request(req,context,timeout):
        state['requests']+=1
        assert context.verify_mode==2 and context.check_hostname and 'lsusser@' in req.headers['User-agent']
        return Response()
    monkeypatch.setattr(s,'urlopen',request)
    client=s.SECClient(tmp_path/'data/raw/b40_test');url='https://data.sec.gov/api/xbrl/companyfacts/CIK0000000001.json'
    assert client.get(url)[0]==client.get(url)[0]
    assert state['requests']==1 and client.stats['cache_hits']==1
    with pytest.raises(ValueError,match='official'):client.get('https://example.com/data')


@pytest.mark.parametrize('code',[403,429])
def test_denial_stops_no_evasion_or_repeat(monkeypatch,tmp_path,code):
    monkeypatch.setattr(s,'ROOT',tmp_path);(tmp_path/'data/raw').mkdir(parents=True)
    state={'n':0}
    def denied(req,**kwargs):
        state['n']+=1;raise HTTPError(req.full_url,code,'denied',{},None)
    monkeypatch.setattr(s,'urlopen',denied)
    client=s.SECClient(tmp_path/'data/raw/b40_test')
    for _ in range(2):
        with pytest.raises(s.AccessStopped):client.get('https://data.sec.gov/submissions/CIK0000000001.json')
    assert state['n']==1 and (client.cache/'ACCESS_STOP.json').exists()


def test_independent_approval_exact_artifacts(tmp_path):
    fs=tmp_path/'features';ss=tmp_path/'sources';fs.mkdir();ss.mkdir()
    (fs/'manifest.json').write_text('features');(ss/'manifest.json').write_text('sources')
    approval=tmp_path/'approval.json';approval.write_text('{}')
    with pytest.raises(ValueError,match='approval'):s.check_approval(approval,fs,ss)
    decision={'task':'B40','verdict':'PASS_REAL_DATA_CHECKS','full_models_approved':True,'evaluator':'independent-coordinator',
        'source_manifest_sha256':s.sha(ss/'manifest.json'),'feature_manifest_sha256':s.sha(fs/'manifest.json'),'code_sha256':s.sha(Path(s.__file__))}
    approval.write_text(json.dumps(decision));assert s.check_approval(approval,fs,ss)==decision
    (fs/'manifest.json').write_text('tamper')
    with pytest.raises(ValueError):s.check_approval(approval,fs,ss)


def test_authenticated_pilot_cache_no_HTTP_and_no_old_mutation(monkeypatch,tmp_path):
    monkeypatch.setattr(s,'ROOT',tmp_path)
    raw=tmp_path/'data/raw';raw.mkdir(parents=True)
    origin=raw/'b36_sec_four_issuers_2026-11-27_v2';origin.mkdir()
    body=origin/'1.json';body.write_text('{"cik":1,"facts":{}}')
    url='https://data.sec.gov/api/xbrl/companyfacts/CIK0000000001.json'
    (origin/'manifest.json').write_text(json.dumps({'entries':[{'status':'downloaded','cik':1,'file':'1.json','sha256':s.sha(body),'url':url}]}))
    accepted=tmp_path/'accepted';accepted.mkdir();(accepted/'manifest.json').write_text(json.dumps({'cache_sha256':s.sha(origin/'manifest.json')}))
    monkeypatch.setattr(s.old,'FINANCE',accepted)
    monkeypatch.setattr(s,'urlopen',lambda *a,**k:pytest.fail('network on authenticated cache reuse'))
    client=s.SECClient(raw/'b40_test');client.stopped=True
    lineage=s.seed_authenticated_pilot_cache(client)
    assert client.get(url)[0]==body.read_bytes() and client.stats['requests']==0
    assert lineage[0]['sha256']==s.sha(body)


def test_cancellable_fit_stops_on_live_monitor_failure(monkeypatch,tmp_path):
    cell=tmp_path/'cell';cell.mkdir();state={'terminated':False,'n':0}
    class Process:
        def __init__(self,*a,**k):pass
        def wait(self,timeout=None):
            if state['terminated']:return -15
            raise s.subprocess.TimeoutExpired('fixture',timeout)
        def terminate(self):state['terminated']=True
    def quota(out):
        state['n']+=1
        if state['n']>1:raise RuntimeError('live quota unavailable')
    monkeypatch.setattr(s.old,'monitor_usage',quota)
    monkeypatch.setattr(s.subprocess,'Popen',Process)
    tr=training_rows();tr['label']=tr.completion_label
    with pytest.raises(RuntimeError,match='quota'):
        s.run_fit(tr,tr,'random_forest','design+sponsor+secvalues',cell,tmp_path,s.time.monotonic())
    assert state['terminated'] and state['n']==2


def test_folds_and_exact_paired_validation_contract():
    frame=pd.DataFrame({'nct_id':['a','b','c','d'], 'first_public_date':pd.to_datetime(['2010-01-01','2011-01-01','2016-01-01','2016-02-01']),
        'completion_label':[1,0,1,np.nan], 'completion_label_date':pd.to_datetime(['2016-01-01','2012-01-01','2023-12-31',None]),'reversal_date':pd.NaT})
    tr,va=s.b.fold_rows(frame,2016)
    assert tr.label.isna().tolist()==[True,False] and va.label.isna().tolist()==[False,True]
    p=pd.DataFrame({'nct_id':list('abcd'),'label':[0,1,0,1],'probability':[.2,.7,.3,.8],'sponsor_key':['x','x','y','y']})
    assert all(i['requested_draws']==200 and i['delta_comparison_minus_reference']==0 for i in s.old.paired(p,p))
    with pytest.raises(ValueError,match='Unmatched'):s.old.paired(p,p.iloc[:-1])
