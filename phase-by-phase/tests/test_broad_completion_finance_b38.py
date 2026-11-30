"""Focused B38 fixtures: exact identity/time/missingness and fixed fit contract."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import pytest
from phase_by_phase import broad_completion_finance_b38 as b


def base(n=2):
    return pd.DataFrame({'nct_id':[f'N{i}' for i in range(n)],'first_public_nct_version':1,'first_public_date':pd.Timestamp('2016-01-01'),'sponsor_key':'issuer'})


def finance(rows):
    wide=rows[b.KEYS+['sponsor_key']].copy();wide['mapping_state']='direct_name_candidate';wide['cik']=1
    long=[]
    for i,row in wide.iterrows():
        for c in b.CONCEPTS:
            val=100. if c=='Assets' else (-5. if c=='NetCashProvidedByUsedInOperatingActivities' else 20.)
            wide.loc[i,c]=val;wide.loc[i,c+'_state']='observed'
            annual=c in b.CONCEPTS[3:]
            long.append(dict(nct_id=row.nct_id,checkpoint='2016-01-01',concept=c,state='observed',value=val,filed='2015-03-01',end='2014-12-31',start='2014-01-01' if annual else None,unit='USD',form='10-K',accn='accession',duration_days=364 if annual else np.nan))
    return wide,pd.DataFrame(long)


def test_exact_keys_missing_duplicate_and_date_encoding():
    rows=base();right=rows[b.KEYS].copy();right.first_public_date=right.first_public_date.dt.date
    assert len(b.exact_join(rows,right))==2
    for bad in (right.iloc[:1],right.assign(first_public_nct_version=2),right.assign(first_public_date=pd.Timestamp('2016-01-02'))):
        with pytest.raises(ValueError,match='exact target key'): b.exact_join(rows,bad)
    with pytest.raises(ValueError,match='Duplicate'): b.exact_join(rows,pd.concat([right,right]))
    with pytest.raises(ValueError,match='missing'): b.exact_join(rows,right.assign(first_public_date=pd.NaT))


def test_phase_missing_mixed_and_no_arm_preserved():
    rows=pd.DataFrame({'pure_phase':['PHASE1',None,None,None], 'phase_membership':['PHASE1','PHASE1|PHASE2',None,'NA'], 'phase_rows_missing':[False,False,True,False], 'arm_row_count':[0]*4})
    assert b.phase_category(rows).tolist()==['PHASE1','MIXED_OTHER','MISSING_PHASE','MIXED_OTHER']
    assert len(rows)==4 and rows.arm_row_count.eq(0).all()


def test_finance_missing_signed_values_ratios_and_coverage_separate():
    rows=base();wide,long=finance(rows)
    c='ResearchAndDevelopmentExpense'
    wide.loc[1,c]=np.nan;wide.loc[1,c+'_state']='no_known_eligible_fact'
    long.loc[(long.nct_id=='N1')&long.concept.eq(c),['value','filed','end','start','accn','duration_days']]=[np.nan,None,None,None,None,np.nan]
    long.loc[(long.nct_id=='N1')&long.concept.eq(c),'state']='no_known_eligible_fact'
    out=b.attach_finance(rows,wide,long)
    assert out['finance_cash_assets'].eq(.2).all()
    assert out.loc[0,'finance_rd_assets']==.2 and pd.isna(out.loc[1,'finance_rd_assets'])
    assert out.loc[1,'finance_observed_'+c]==0 and pd.isna(out.loc[1,'finance_signedlog1p_'+c])
    assert out.loc[0,'finance_signedlog1p_NetCashProvidedByUsedInOperatingActivities']==-np.log1p(5)
    wide.loc[0,'Assets']=0;long.loc[(long.nct_id=='N0')&long.concept.eq('Assets'),'value']=0
    assert pd.isna(b.attach_finance(rows,wide,long).loc[0,'finance_cash_assets'])
    assert not set(b.VALUES)&set(b.COVERAGE)
    assert not any('cik' in f or 'state' in f or 'sponsor_key' in f for fs in b.GROUPS.values() for f in fs)


@pytest.mark.parametrize('change',['same_day','future_period','non_usd','mismatch','missing_long','duplicate_long','wrong_checkpoint','unknown_value','annual_short'])
def test_finance_fail_closed(change):
    rows=base();wide,long=finance(rows)
    if change=='same_day':long.loc[0,'filed']='2016-01-01'
    elif change=='future_period':long.loc[0,'end']='2015-03-02'
    elif change=='non_usd':long.loc[0,'unit']='EUR'
    elif change=='mismatch':long.loc[0,'value']=19
    elif change=='missing_long':long=long.iloc[:-1]
    elif change=='duplicate_long':long=pd.concat([long,long.iloc[:1]])
    elif change=='wrong_checkpoint':long.loc[0,'checkpoint']='2016-01-02'
    elif change=='unknown_value':wide.loc[0,b.CONCEPTS[0]+'_state']='unknown'
    elif change=='annual_short':long.loc[long.concept.eq('Revenues'),'duration_days']=90
    with pytest.raises(ValueError):b.attach_finance(rows,wide,long)


def test_inherited_sponsor_helper_strict_date_self_and_missing():
    ids=pd.DataFrame([dict(nct_id='H',first_public_nct_version=1,first_public_date=pd.Timestamp('2008-01-01'),lead_sponsor_name='S',sponsor_key='s',archive_left_truncated=False,study_first_post_date=pd.Timestamp('2008-01-01'),adapter_core_source_file='fixture'),dict(nct_id='T',first_public_nct_version=1,first_public_date=pd.Timestamp('2010-01-01'),lead_sponsor_name='S',sponsor_key='s',archive_left_truncated=False,study_first_post_date=pd.Timestamp('2010-01-01'),adapter_core_source_file='fixture')])
    cum=pd.DataFrame(dict(sponsor_key=['s','s'],post_date=pd.to_datetime(['2009-01-01','2010-01-01']),latest_event_nct=['H','T'],latest_event_version=[2,1],contributing_event_rows=[2,3],sponsor_registered=[1,2],sponsor_completed=[0,1],sponsor_stopped=[0,0],sponsor_left_truncated=[0,0],sponsor_left_truncation_unknown=[0,0]))
    with b.b.connect() as con:
        con.register('identities',ids);con.register('sponsor_cumulative',cum)
        targets=ids.iloc[1:][b.KEYS].copy()
        out=b.b.attach_sponsors(con,targets)
        assert out.sponsor_registered.iloc[0]==1 and out.sponsor_completed.iloc[0]==0
        assert out.latest_event_nct.iloc[0]=='H'
        with pytest.raises(ValueError,match='self exclusion'):b.b.attach_sponsors(con,targets.assign(first_public_date=pd.Timestamp('2011-01-01')))


@pytest.mark.parametrize('group',list(b.GROUPS))
def test_actual_hgb_fit_train_only_and_own_outcome_counterfactual(group):
    n=80;rng=np.random.default_rng(42)
    rows=pd.DataFrame({c:rng.normal(size=n) for c in set(b.b.NUM+b.b.FLAGS+b.b.SPONSOR+b.COVERAGE+b.VALUES)})
    for c in b.b.CAT:rows[c]='training'
    rows['finance_signedlog1p_Assets']=np.nan
    rows['completion_label']=np.tile([0,1],40);rows['overall_status']='FORBIDDEN'
    model=b.make_model('hist_gradient_boosting',group);model.fit(rows,rows.completion_label)
    pre=model.named_steps['preprocess'];statistics=pre.named_transformers_['numeric'].named_steps['impute'].statistics_.copy()
    valid=rows.iloc[:4].copy()
    for c in b.b.CAT:valid[c]='unseen_validation'
    valid['estimated_enrollment_count']=1e12
    altered=valid.assign(completion_label=1-valid.completion_label,overall_status='DIFFERENT',cik=999,completion_label_date='2023-01-01',reversal_date='2023-01-02')
    np.testing.assert_array_equal(pre.transform(valid),pre.transform(altered))
    np.testing.assert_allclose(model.predict_proba(valid),model.predict_proba(altered),rtol=0,atol=1e-14)
    np.testing.assert_equal(statistics,pre.named_transformers_['numeric'].named_steps['impute'].statistics_)
    assert model.named_steps['model'].n_iter_==200
    assert model.named_steps['model'].early_stopping is False
    assert not any('unseen_validation' in values for values in pre.named_transformers_['categorical'].named_steps['encode'].categories_)


def test_fixed_rf_settings_and_no_finance_ladder():
    rf=b.make_model('random_forest','design+sponsor').named_steps['model']
    assert (rf.n_estimators,rf.min_samples_leaf,rf.n_jobs,rf.class_weight,rf.random_state)==(1000,5,2,None,42)
    with pytest.raises(ValueError):b.make_model('random_forest','design+sponsor+financevalues')


def test_fold_label_cutoffs_reversals_and_unknowns():
    rows=pd.DataFrame(dict(nct_id=list('abcde'),first_public_date=pd.to_datetime(['2010-01-01']*3+['2016-01-01']*2),completion_label=[1,0,1,1,np.nan],completion_label_date=pd.to_datetime(['2016-01-01','2012-01-01','2012-01-01','2017-01-01',None]),reversal_date=pd.to_datetime([None,'2016-01-01','2015-12-31',None,None])))
    train,valid=b.b.fold_rows(rows,2016)
    assert train.label.isna().tolist()==[True,False,True]
    assert valid.label.isna().tolist()==[False,True]
    assert not set(train.nct_id)&set(valid.nct_id)


def test_own_b38_manifest_fails_tamper_and_wrong_identity(tmp_path):
    (tmp_path/'rows').write_text('unchanged');b.finish(tmp_path,'B38_features');b.verify(tmp_path,'B38_features')
    with pytest.raises(ValueError,match='experiment'):b.verify(tmp_path,'features')
    (tmp_path/'rows').write_text('changed')
    with pytest.raises(ValueError,match='Pinned hash'):b.verify(tmp_path,'B38_features')


def test_authenticate_before_row_access(monkeypatch,tmp_path):
    monkeypatch.setattr(b.b,'digest',lambda p:'wrong')
    monkeypatch.setattr(pd,'read_parquet',lambda *a,**k:pytest.fail('row access before authentication'))
    with pytest.raises(ValueError,match='Pinned hash'):b.build_features(tmp_path/'b38new')


def test_paired_exact_ids_and_single_class():
    a=pd.DataFrame(dict(nct_id=list('abcd'),sponsor_key=['s','s','t','t'],label=[0,1,0,1],probability=[.2,.8,.3,.7]))
    assert b.paired(a,a)==b.paired(a,a)
    assert all(i['delta_comparison_minus_reference']==0 for i in b.paired(a,a))
    assert all(i['requested_draws']==200 for i in b.paired(a,a))
    with pytest.raises(ValueError,match='Unmatched'):b.paired(a,a.iloc[:-1])
    assert 'reason' in b.paired(a.assign(label=1),a.assign(label=1))[0]


def test_source_is_completion_projection_and_has_no_history_rebuild():
    source=Path(b.__file__).read_text()
    assert 'columns=list(b.LABEL_COLUMNS+b.DESIGN)' in source
    assert 'b.create_events(' not in source and 'completion_operations_b35' not in source
    assert 'read_parquet(b.B15' in source
    assert 'B38_features' in source and 'b.verify_stage(' not in source


def test_cancellable_fit_worker_on_quota_failure(monkeypatch,tmp_path):
    import subprocess
    cells=tmp_path/'cell';cells.mkdir()
    rows=pd.DataFrame({c:[0.,1.] for c in b.GROUPS['design']});rows['label']=[0,1]
    state={'terminated':False,'waits':0}
    class Process:
        def __init__(self,*a,**k):pass
        def wait(self,timeout=None):
            state['waits']+=1
            if state['terminated']:return -15
            raise subprocess.TimeoutExpired('fixture',timeout)
        def terminate(self):state['terminated']=True
        def kill(self):state['terminated']=True
    monkeypatch.setattr(b.subprocess,'Popen',Process)
    monkeypatch.setattr(b,'monitor_usage',lambda out:(_ for _ in ()).throw(RuntimeError('quota unavailable')))
    with pytest.raises(RuntimeError,match='quota unavailable'):
        b.run_fit_worker(rows,rows,'hist_gradient_boosting','design',cells,tmp_path,b.time.monotonic())
    assert state['terminated']
    assert not (cells/'manifest.json').exists()


def test_cancellable_fit_worker_wall_limit(monkeypatch,tmp_path):
    cells=tmp_path/'cell';cells.mkdir()
    rows=pd.DataFrame({c:[0.,1.] for c in b.GROUPS['design']});rows['label']=[0,1]
    state={'terminated':False}
    class Process:
        def __init__(self,*a,**k):pass
        def wait(self,timeout=None):return -15
        def terminate(self):state['terminated']=True
    monkeypatch.setattr(b.subprocess,'Popen',Process)
    with pytest.raises(TimeoutError,match='3600sec'):
        b.run_fit_worker(rows,rows,'hist_gradient_boosting','design',cells,tmp_path,b.time.monotonic()-3601)
    assert state['terminated']
