"""Focused B33 strict-time, identity, missingness and actual-fit checks."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from phase_by_phase import completion_sponsor_b33 as b


def identity(nct, date, sponsor=" Sponsor A ", version=1, left=False):
    return dict(nct_id=nct, first_public_date=pd.Timestamp(date), first_public_nct_version=version,
                lead_sponsor_name=sponsor, archive_left_truncated=left,
                study_first_post_date=pd.Timestamp(date), adapter_core_source_file="core/test.parquet",
                study_type="INTERVENTIONAL")


def version(nct,date,status,v=1):
    return dict(nct_id=nct,post_date=pd.Timestamp(date),overall_status=status,nct_version=v,source_file="core/test.parquet")


def history(identities, versions):
    con=b.connect()
    frame=pd.DataFrame(versions)
    con.register("fixture_core",frame)
    b.create_events(con,pd.DataFrame(identities),"SELECT * FROM fixture_core")
    return con


def targets(identities):
    return pd.DataFrame([{k:i[k] for k in ("nct_id","first_public_date","first_public_nct_version")} for i in identities])


def test_strict_before_reversals_same_day_self_and_future():
    ids=[identity("H","2008-01-01"), identity("SELF","2010-01-01"),
         identity("BEFORE","2009-01-01"), identity("AFTER","2011-01-01"), identity("AFTER2","2012-01-02")]
    versions=[version("H","2008-01-01","RECRUITING"),version("H","2009-01-01","COMPLETED",2),
              version("H","2010-01-01","RECRUITING",3),version("H","2012-01-01","TERMINATED",4),
              version("SELF","2010-01-01","COMPLETED"),version("BEFORE","2009-01-01","RECRUITING"),
              version("AFTER","2011-01-01","RECRUITING"),version("AFTER2","2012-01-02","RECRUITING")]
    with history(ids,versions) as con:
        rows=b.attach_sponsors(con,targets(ids)).set_index("nct_id")
        assert rows.loc["BEFORE","sponsor_completed"]==0  # same-day H completion excluded
        assert rows.loc["SELF","sponsor_completed"]==1  # H known complete; same-day reversal excluded
        assert rows.loc["SELF","sponsor_registered"]==2  # excludes SELF and every same-day event
        assert rows.loc["AFTER","sponsor_completed"]==1  # H reversal reduces completed; SELF contributes
        assert rows.loc["AFTER","sponsor_stopped"]==0
        assert rows.loc["AFTER2","sponsor_stopped"]==1
        assert rows.loc["AFTER","sponsor_workload"]==2
        event=con.execute("SELECT completed_delta FROM events WHERE nct_id='H' ORDER BY post_date").fetchall()
        assert event==[(0,),(1,),(-1,),(0,)]
        old=rows.copy()
    versions.append(version("H","2019-01-01","COMPLETED",5))
    with history(ids,versions) as con:
        pd.testing.assert_frame_equal(old,b.attach_sponsors(con,targets(ids)).set_index("nct_id"))


def test_same_day_version_order_and_first_public_sponsor_fixed():
    ids=[identity("H","2008-01-01", "ß Sponsor"),identity("T","2011-01-01","SS SPONSOR")]
    versions=[version("H","2008-01-01","RECRUITING"), version("H","2010-01-01","COMPLETED",2),
              version("H","2010-01-01","WITHDRAWN",3),version("T","2011-01-01","RECRUITING")]
    with history(ids,versions) as con:
        r=b.attach_sponsors(con,targets([ids[1]])).iloc[0]
        assert r.sponsor_registered==1 and r.sponsor_completed==0 and r.sponsor_stopped==1
        assert r.latest_event_version==3
        assert r.sponsor_key=="ss sponsor"
    assert b.sponsor_key("  ACME  ")=="acme"
    assert b.sponsor_key("  ") is None


def test_missing_sponsor_zero_history_unknown_and_no_arm_not_filtered():
    ids=[identity("M","2010-01-01",None),identity("NEW","2010-01-01","new")]
    with history(ids,[version("M","2010-01-01","COMPLETED"),version("NEW","2010-01-01","RECRUITING")]) as con:
        t=targets(ids);t["arm_row_count"]=0
        rows=b.attach_sponsors(con,t).set_index("nct_id")
        assert len(rows)==2 and (rows.arm_row_count==0).all()
        assert rows.loc['M','sponsor_missing']==1
        assert rows.loc['M',list(b.SPONSOR)[1:]].isna().all()
        assert rows.loc['NEW','sponsor_registered']==0
        assert rows.loc['NEW','sponsor_completed_rate_beta11']==.5
        assert rows.loc['NEW','sponsor_history_empty']==1


def test_self_exclusion_fail_closed_off_checkpoint_and_duplicate():
    ids=[identity("X","2008-01-01")]
    with history(ids,[version("X","2008-01-01","COMPLETED")]) as con:
        assert b.attach_sponsors(con,targets(ids)).sponsor_registered.iloc[0]==0
        off=targets(ids);off['first_public_date']=pd.Timestamp('2010-01-01')
        with pytest.raises(ValueError,match="self exclusion"):
            b.attach_sponsors(con,off)
        with pytest.raises(ValueError,match="Duplicate target"):
            b.attach_sponsors(con,pd.concat([targets(ids)]*2))


def test_first_identity_interventional_includes_non_drug_and_unknown_workload():
    ids=[identity("H","2008-01-01",left=None),identity("T","2011-01-01")]
    # No intervention/arm/drug fields required for historical trials.
    with history(ids,[version("H","2008-01-01",None),version("T","2011-01-01","RECRUITING")]) as con:
        r=b.attach_sponsors(con,targets([ids[1]])).iloc[0]
        assert r.sponsor_workload==1 and r.sponsor_left_truncation_unknown==1


def test_b15_label_strict_cutoffs_reversal_and_unknown():
    frame=pd.DataFrame(dict(nct_id=['a','b','c','d','e'],first_public_date=pd.to_datetime(['2010-01-01']*3+['2016-01-01']*2),completion_label=[1,0,1,0,np.nan],completion_label_date=pd.to_datetime(['2016-01-01','2012-01-01','2013-01-01','2016-01-01',None]),reversal_date=pd.to_datetime([None,'2016-01-01','2015-12-31',None,None])))
    tr,va=b.fold_rows(frame,2016)
    assert tr.label.isna().tolist()==[True,False,True]  # reversal exactly cutoff not yet known
    assert va.label.isna().all()  # same day label and unknown
    assert b.known_as_of(frame,'2024-01-01').isna().tolist()==[False,True,True,True,True]


@pytest.mark.parametrize('name',['logistic','random_forest','hist_gradient_boosting'])
def test_actual_fit_all_fixed_models_and_train_only_preprocessing(name):
    rng=np.random.default_rng(42);n=80
    rows=pd.DataFrame({c:rng.normal(size=n) for c in b.NUM+b.FLAGS+b.SPONSOR})
    for c in b.CAT:rows[c]='train'
    rows['estimated_enrollment_count']=np.arange(n,dtype=float)
    rows['sponsor_completed']=np.nan  # entirely missing training column retained
    y=np.tile([0,1],n//2)
    rows['completion_label']=y
    rows['overall_status']='FINAL_STATUS_SENTINEL'
    model=b.make_model(name,True)
    model.fit(rows,y)
    changed=rows.iloc[:5].copy()
    for c in b.CAT:changed[c]='future_unseen'
    changed['estimated_enrollment_count']=1e9
    before=model.named_steps['preprocess'].named_transformers_['numeric'].named_steps['impute'].statistics_.copy()
    p=model.predict_proba(changed)[:,1]
    forbidden=changed.assign(completion_label=1-changed.completion_label,overall_status='DIFFERENT_FUTURE_STATUS')
    np.testing.assert_array_equal(model.named_steps['preprocess'].transform(changed),model.named_steps['preprocess'].transform(forbidden))
    np.testing.assert_allclose(p,model.predict_proba(forbidden)[:,1],rtol=0,atol=1e-14)
    np.testing.assert_equal(before,model.named_steps['preprocess'].named_transformers_['numeric'].named_steps['impute'].statistics_)
    assert np.isfinite(p).all() and ((p>=0)&(p<=1)).all()
    if name=='random_forest':
        assert len(model.named_steps['model'].estimators_)==1000
        assert model.named_steps['model'].class_weight is None
    if name=='hist_gradient_boosting':assert model.named_steps['model'].n_iter_==200


def test_paired_identity_mismatch_and_determinism():
    a=pd.DataFrame(dict(nct_id=list('abcdef'),sponsor_key=['s','s','t','t',None,None],label=[0,1,0,1,0,1],probability=[.1,.8,.3,.6,.4,.9],feature_set='design'))
    both=pd.concat([a,a.assign(feature_set='design+sponsor',probability=[.2,.9,.2,.8,.3,.8])])
    assert b.paired_intervals(both,20)==b.paired_intervals(both,20)
    with pytest.raises(ValueError,match='Unmatched'):
        b.paired_intervals(both.iloc[:-1],20)


def test_authentication_fails_before_rows(monkeypatch,tmp_path):
    monkeypatch.setattr(b,'digest',lambda path:'wrong')
    monkeypatch.setattr(pd,'read_parquet',lambda *a,**k:pytest.fail('rows read before authentication'))
    with pytest.raises(ValueError,match='Pinned hash mismatch'):
        b.build_features(tmp_path/'new')


def test_cache_hash_and_code_verification(tmp_path):
    (tmp_path/'rows.txt').write_text('original')
    b.finish_manifest(tmp_path,{'kind':'features'})
    b.verify_stage(tmp_path,'features')
    (tmp_path/'rows.txt').write_text('changed')
    with pytest.raises(ValueError,match='Cache hash mismatch'):
        b.verify_stage(tmp_path,'features')


def test_production_projection_firewall_and_sealed_future_core(monkeypatch,tmp_path):
    source=tmp_path/'source';(source/'core').mkdir(parents=True)
    core=source/'core/test.parquet'
    versions=[version('H','2008-01-01','RECRUITING'),version('H','2009-01-01','COMPLETED',2),
              version('H','2024-01-01','SEALED_DO_NOT_USE',3),version('T','2010-01-01','RECRUITING')]
    pd.DataFrame(versions).rename(columns={'post_date':'last_update_post_date'}).drop(columns='source_file').to_parquet(core)
    prior=tmp_path/'b15';design=tmp_path/'b12';prior.mkdir();design.mkdir()
    rows=targets([identity('T','2010-01-01')]);rows['pure_phase']='PHASE1'
    rows['completion_label']=1;rows['completion_label_date']=pd.Timestamp('2012-01-01');rows['reversal_date']=pd.NaT
    for c in b.CAT:rows[c]='value'
    for c in b.NUM+b.FLAGS:rows[c]=0
    rows['significance_label']='FORBIDDEN'
    rows.to_parquet(prior/'development_rows.parquet')
    pd.DataFrame([identity('H','2008-01-01'),identity('T','2010-01-01')]).to_parquet(design/'first_public_design_summary.parquet')
    monkeypatch.setattr(b,'B15',prior);monkeypatch.setattr(b,'B12',design)
    monkeypatch.setattr(b,'authenticate_inputs',lambda:({'test':'authenticated'},[core]))
    real_read=pd.read_parquet; calls=[]
    def safe_read(path,*,columns=None,**kwargs):
        assert columns is not None
        assert not any('significance' in c or 'results' in c for c in columns)
        calls.append(columns)
        return real_read(path,columns=columns,**kwargs)
    monkeypatch.setattr(pd,'read_parquet',safe_read)
    output=tmp_path/'output';b.build_features(output)
    actual=real_read(output/'feature_rows.parquet')
    assert actual.sponsor_completed.iloc[0]==1
    events=real_read(output/'events.parquet')
    assert 'SEALED_DO_NOT_USE' not in events.overall_status.to_list()
    assert pd.to_datetime(events.post_date).max()<pd.Timestamp('2020-01-01')
    assert len(calls)==2 and 'significance_label' not in actual


def test_partial_cache_requires_matching_freeze(tmp_path):
    freeze={'code_sha256':b.digest(Path(b.__file__)),'policy':b.POLICY,'feature_manifest_sha256':'good'}
    b.write_json(tmp_path/'freeze.json',freeze)
    assert b.verify_reuse(tmp_path,'good')==freeze
    with pytest.raises(ValueError,match='freeze mismatch'):
        b.verify_reuse(tmp_path,'bad')
