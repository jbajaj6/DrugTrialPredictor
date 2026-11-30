"""B35A exact-version, precision, separation, train-only fit and cache guards."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from phase_by_phase import completion_operations_b35 as o


def raw_rows(n=6):
    r=pd.DataFrame({c:[None]*n for c in o.PROJECTION})
    r['nct_id']=[f'T{i}' for i in range(n)]
    r['nct_version']=1;r['first_public_nct_version']=1
    r['first_public_date']=pd.Timestamp('2010-01-01');r['last_update_post_date']=pd.Timestamp('2010-01-01')
    r['minimum_age']='18 Years';r['maximum_age']='65 Years';r['sex']='ALL'
    r['eligibility_criteria']='Inclusion:\n - adult\n 1. consent';r['brief_title']='historical';r['brief_summary']='summary'
    for d in o.DATES:
        r[d]=pd.Timestamp('2011-02-01');r[d+'_type']='ESTIMATED';r[d+'_precision']='DAY'
    return r


def extract(r,targets=None):
    with o.b.connect() as con:
        con.register('raw_fixture',r)
        return o.extract(con, r[list(o.KEYS)] if targets is None else targets, 'raw_fixture')


def test_exact_version_future_isolation_and_no_arm_retained():
    r=raw_rows();future=r.copy();future['nct_version']=2
    future['last_update_post_date']=pd.Timestamp('2025-01-01');future['brief_summary']='future sentinel'
    joined,_=extract(pd.concat([r,future]),r[list(o.KEYS)])
    assert len(joined)==len(r) and set(joined.brief_summary)=={'summary'}
    assert list(joined.first_public_nct_version)==[1]*len(r)
    assert not any(c in joined for c in ('overall_status','why_stopped','enrollment_count','has_results'))
    pd.testing.assert_frame_equal(joined,extract(r)[0])


@pytest.mark.parametrize('defect',['wrong_date','missing_version','duplicate','future_target'])
def test_header_rejects_before_text(defect):
    r=raw_rows();targets=r[list(o.KEYS)].copy()
    if defect=='wrong_date':r['last_update_post_date']=pd.Timestamp('2010-01-02')
    if defect=='missing_version':r['nct_version']=2
    if defect=='duplicate':r=pd.concat([r,r.iloc[:1]])
    if defect=='future_target':targets['first_public_date']=pd.Timestamp('2024-01-01')
    # Remove prose columns: any attempt to materialize text before rejection fails SQL binding.
    r=r.drop(columns=list(o.TEXT))
    with pytest.raises(ValueError,match='before text|header|checkpoint'):
        extract(r,targets)


@pytest.mark.parametrize('value,years,unit',[('6 Months',.5,'month'),('52 Weeks',364/365.25,'week'),('365.25 Days',1,'day'),('8766 Hours',1,'hour'),('18 YEARS',18,'year')])
def test_age_units(value,years,unit):
    result=o.age(value)
    assert result[0]==pytest.approx(years) and result[1]==unit and result[2]==0


@pytest.mark.parametrize('value',[None,'N/A','18','unknown','-1 Years'])
def test_unknown_age_preserved(value):
    result=o.age(value);assert np.isnan(result[0]) and result[2]==1


def test_month_precision_estimated_only_and_unknowns():
    r=raw_rows(6);r['start_date']=pd.Timestamp('2010-01-01');r['completion_date']=pd.Timestamp('2011-02-01')
    r.loc[0,'completion_date_precision']='MONTH'
    r.loc[1,'start_date_precision']='MONTH'
    r.loc[2,'completion_date_type']='ACTUAL'
    r.loc[3,'completion_date_precision']=None
    r.loc[4,'completion_date']=pd.Timestamp('2009-01-01')
    r.loc[5,['eligibility_criteria','healthy_volunteers','oversight_has_dmc']]=None
    op=o.operations(r)
    assert op.loc[0,'op_completion_date_planned_months']==13
    assert op.loc[1,'op_completion_date_planned_months']==13
    assert op.loc[:4,'op_completion_date_planned_days'].isna().all()
    assert op.loc[2:4,'op_completion_date_planned_months'].isna().all()
    assert op.loc[4,'op_completion_date_invalid_interval']==1
    assert np.isnan(op.loc[5,'op_criteria_chars']) and op.loc[5,'op_criteria_missing']==1
    assert np.isnan(op.loc[5,'op_healthy_volunteers'])
    assert op.loc[0,'op_criteria_bullets']==2
    assert not set(o.TEXT)&set(op.columns)


def test_text_and_own_outcome_separation():
    r=raw_rows();a=o.operations(r)
    r['brief_title']='FUTURE_SENTINEL';r['brief_summary']='FUTURE_SENTINEL';r['overall_status']='COMPLETED';r['why_stopped']='future'
    pd.testing.assert_frame_equal(a,o.operations(r))
    assert not set(o.TEXT)&set(o.OP_CAT+o.OP_NUM)


@pytest.mark.parametrize('endpoint',o.DATES[1:])
@pytest.mark.parametrize('kind',['ACTUAL',None,'UNRECOGNIZED'])
def test_nonestimated_endpoint_all_columns_unknown_past_future(endpoint,kind):
    raw=raw_rows()
    before=raw.copy(deep=True)
    raw[endpoint+'_type']=kind
    raw[endpoint]=pd.to_datetime(['2009-01-01','2025-01-01']*3)
    raw[endpoint+'_precision']=['DAY','MONTH',None]*2
    staged,_=extract(raw)
    op=o.operations(staged)
    endpoint_columns=[c for c in o.OP_NUM+o.OP_CAT if c.startswith('op_'+endpoint+'_')]
    assert len(endpoint_columns)==5
    assert op[endpoint_columns].isna().all().all()
    assert 'op_'+endpoint+'_type' not in op
    assert 'op_'+endpoint+'_estimated' not in op
    pd.testing.assert_frame_equal(staged[list(o.TEXT)],before[list(o.TEXT)])
    untouched=[c for c in op if c not in endpoint_columns]
    pd.testing.assert_frame_equal(op[untouched],o.operations(before)[untouched])
    pd.testing.assert_frame_equal(raw,before.assign(**{endpoint+'_type':kind,endpoint:raw[endpoint],endpoint+'_precision':raw[endpoint+'_precision']}))


def test_checkpoint_strata_are_audit_only_and_month_aware():
    raw=raw_rows(5);raw['first_public_date']=pd.Timestamp('2010-06-15')
    raw['start_date_type']='ACTUAL';raw['start_date_precision']='MONTH'
    raw['start_date']=pd.to_datetime(['2010-05-01','2010-06-01','2010-07-01','2010-06-15',None])
    raw.loc[3,'start_date_precision']='DAY'
    a=o.checkpoint_audit(raw)
    assert list(a[o.AUDIT[0]])==['actual_before_checkpoint','actual_overlaps_checkpoint','actual_after_checkpoint','actual_overlaps_checkpoint','actual_timing_unknown']
    assert not set(o.AUDIT)&set(o.OP_CAT+o.OP_NUM)
    assert not set(o.AUDIT)&set(o.operations(raw))


def test_all_missing_metadata_and_text_retains_unknowns():
    r=raw_rows()
    for c in o.PROJECTION:r[c]=None
    staged,_=extract(r)
    op=o.operations(staged)
    assert len(op)==len(r)
    assert op['op_criteria_missing'].eq(1).all()
    assert op['op_minimum_age_parse_unknown'].eq(1).all()
    for c in o.OP_CAT:assert op[c].isna().all()
    for c in o.OP_NUM:
        if c not in ('op_criteria_missing','op_minimum_age_parse_unknown','op_maximum_age_parse_unknown'):
            assert op[c].isna().all()
    assert o.checkpoint_audit(staged)[list(o.AUDIT)].eq('not_recorded_actual').all().all()


@pytest.mark.parametrize('name',o.MODELS)
def test_actual_fit_train_only_and_frozen_baseline(name):
    rng=np.random.default_rng(42);n=100
    rows=pd.DataFrame({c:rng.normal(size=n) for c in o.b.NUM+o.b.FLAGS+o.b.SPONSOR+o.OP_NUM})
    for c in o.b.CAT+o.OP_CAT:rows[c]='train'
    rows['estimated_enrollment_count']=np.arange(n,dtype=float)
    rows['op_dmc']=np.nan
    for c in o.TEXT:rows[c]='UNUSED_TEXT'
    for c in o.AUDIT:rows[c]='UNUSED_AUDIT'
    rows['nct_id']=[str(i) for i in range(n)]
    y=np.tile([0,1],n//2)
    model=o.make_model(name,True);model.fit(rows,y)
    imp=model.named_steps['preprocess'].named_transformers_['numeric'].named_steps['impute']
    before=imp.statistics_.copy()
    v=rows.iloc[:5].copy();v['op_sex']='VALIDATION_ONLY';v['estimated_enrollment_count']=1e12
    changed=v.assign(brief_title='CHANGED_TEXT',completion_label=1,overall_status='TERMINATED',nct_id='DIFFERENT',**{c:'CHANGED_AUDIT' for c in o.AUDIT})
    p=model.predict_proba(v)[:,1]
    np.testing.assert_array_equal(model.named_steps['preprocess'].transform(v),model.named_steps['preprocess'].transform(changed))
    np.testing.assert_allclose(p,model.predict_proba(changed)[:,1],rtol=0,atol=1e-14)
    np.testing.assert_equal(before,imp.statistics_)
    assert 'VALIDATION_ONLY' not in model.named_steps['preprocess'].named_transformers_['categorical'].named_steps['encode'].categories_[len(o.b.CAT)]
    base=o.make_model(name,False);frozen=o.b.make_model(name,True)
    base.fit(rows,y);frozen.fit(rows,y)
    np.testing.assert_allclose(base.predict_proba(rows),frozen.predict_proba(rows),rtol=0,atol=1e-14)
    if name=='logistic':assert model.named_steps['model'].C==1
    else:assert model.named_steps['model'].n_iter_==200


def test_paired_names_matching_determinism():
    p=pd.DataFrame({'nct_id':list('abcdef'),'sponsor_key':['s','s','t','t',None,None], 'label':[0,1,0,1,0,1], 'probability':[.1,.9,.2,.8,.3,.7],'feature_set':o.BASE})
    both=pd.concat([p,p.assign(feature_set=o.UPDATED,probability=[.2,.8,.3,.9,.1,.8])])
    result=o.paired(both,10);assert result==o.paired(both,10)
    assert all('delta_operations_minus_baseline' in r and 'delta_sponsor_minus_design' not in r for r in result)
    with pytest.raises(ValueError,match='Unmatched'):o.paired(both.iloc[:-1],10)


def test_authentication_precedes_rows(monkeypatch):
    monkeypatch.setattr(o.b,'digest',lambda p:'wrong')
    monkeypatch.setattr(pd,'read_parquet',lambda *a,**k:pytest.fail('Row read before authentication'))
    with pytest.raises(ValueError,match='pin mismatch'):o.authenticate()


def test_cache_tamper_fails(tmp_path):
    p=tmp_path/'item.txt';p.write_text('original')
    o.finish(tmp_path,{'kind':'features'})
    o.verify(tmp_path,'features');p.write_text('changed')
    with pytest.raises(ValueError,match='content mismatch'):o.verify(tmp_path,'features')
