"""Adversarial timing, cohort, split and actual-fit tests for frozen B34."""
import json

import numpy as np
import pandas as pd
import pytest

from phase_by_phase import registry_progression_b34 as b


def database(rows, *, design=None):
    db = b.connect()
    records = []
    for key, nct, phase, date, *extra in rows:
        rec = dict(candidate_key=key, nct_id=nct, nct_version=0, pure_phase=f'PHASE{phase}',
                   checkpoint_date=pd.Timestamp(date) if date else pd.NaT, intervention_rows=1,
                   has_reciprocal=True, intervention_ordinals=[0], **{f:False for f in b.FLAGS})
        if extra:
            rec.update(extra[0])
        records.append(rec)
    names = pd.DataFrame(records)
    trials = names[['nct_id','nct_version','pure_phase','checkpoint_date']].drop_duplicates()
    design_rows = []
    for nct, version, phase, date in trials.itertuples(index=False, name=None):
        design_rows.append(dict(nct_id=nct, first_public_nct_version=version, first_public_date=date,
            lead_sponsor_name='Sponsor ' + nct, **{c:1. for c in b.COUNTS + b.INDICATORS}))
    designs = pd.DataFrame(design_rows)
    if design:
        for nct, change in design.items():
            for column, value in change.items():
                designs.loc[designs.nct_id.eq(nct), column] = value
    conditions = trials[['nct_id','nct_version','checkpoint_date']].rename(columns={'checkpoint_date':'b26_exact_version_checkpoint'})
    conditions['condition'] = 'condition'
    for name, frame in [('name_trials',names),('trials',trials),('design_source',designs),('conditions',conditions)]:
        db.register('incoming',frame); db.execute(f'CREATE TABLE {name} AS SELECT * FROM incoming'); db.unregister('incoming')
    return db


def test_horizon_inclusive_calendar_and_censoring_for_both_classes():
    db=database([('a','a1',1,'2008-02-29'),('a','a2',2,'2011-02-28'),
                 ('b','b1',1,'2008-02-29'),('b','b2',2,'2011-03-01'),
                 ('c','c1',1,'2017-01-01'),('c','c2',2,'2018-01-01'),
                 ('d','d1',1,'2017-01-01'),('e','e1',1,'2016-12-31'),
                 ('e','e2',2,'2019-12-31')])
    labels,_=b.build(db); p1=labels[labels.current_phase.eq(1)].set_index('candidate_key')
    assert p1.loc['a','y']==1 and str(p1.loc['a','horizon_end'].date())=='2011-02-28'
    assert p1.loc['b','y']==0 and p1.loc['e','y']==1
    assert p1.loc['c','eligibility']=='censored' and pd.isna(p1.loc['c','y'])
    assert p1.loc['d','eligibility']=='censored' and pd.isna(p1.loc['d','y'])
    assert pd.notna(p1.loc['c','first_event_date'])  # early positive does not bypass full followup
    db.close()


@pytest.mark.parametrize('higher_phase,date',[(2,'2007-01-01'),(3,'2007-01-01'),(2,'2008-01-01'),(3,'2008-01-01')])
def test_already_higher_at_or_before_checkpoint(higher_phase,date):
    db=database([('a','a1',1,'2008-01-01'),('a','a2',higher_phase,date)])
    labels,_=b.build(db); row=labels[labels.row_id.eq('a::P1')].iloc[0]
    assert row.eligibility=='already_higher_phase' and pd.isna(row.y)
    assert db.execute('SELECT count(*) FROM already_higher').fetchone()[0]>=1
    db.close()


def test_all_same_day_index_ties_are_aggregated_and_future_ties_not_history():
    db=database([('a','a1',1,'2008-01-01'),('a','a2',1,'2008-01-01'),('a','a3',2,'2009-01-01'),
                 ('a','a4',2,'2009-01-01')],design={'a1':{'arm_row_count':2},'a2':{'arm_row_count':8}})
    labels,features=b.build(db); f=features.set_index('row_id')
    assert f.loc['a::P1','index_trial_count']==2
    assert f.loc['a::P1','design_arm_row_count_mean']==5
    assert f.loc['a::P1','prior_trials']==0
    assert f.loc['a::P2','prior_phase1']==2
    assert db.execute("SELECT count(*) FROM index_support WHERE row_id='a::P1'").fetchone()[0]==2
    assert db.execute("SELECT count(*) FROM label_events WHERE row_id='a::P1'").fetchone()[0]==2
    db.close()


def test_future_counts_sponsors_conditions_and_flags_cannot_change_features():
    base=[('a','a1',1,'2007-01-01'),('a','a2',2,'2009-01-01')]
    a=database(base); _,af=b.build(a)
    z=database(base+[('a','later',3,'2019-01-01',{'has_control_role':True}),('b','other',1,'2019-01-01')])
    z.execute("UPDATE conditions SET condition='future-only' WHERE nct_id='later'")
    _,zf=b.build(z)
    pd.testing.assert_frame_equal(af,zf[zf.row_id.isin(af.row_id)].reset_index(drop=True))
    assert af.set_index('row_id').loc['a::P2','prior_trials']==1
    a.close();z.close()


def test_no_own_same_day_history_and_exact_version_date_design_join():
    db=database([('a','a1',1,'2008-01-01')],design={'a1':{'first_public_nct_version':9,'arm_row_count':999}})
    _,f=b.build(db)
    assert f.iloc[0].prior_trials==0 and f.iloc[0].design_missing_fraction==1
    assert pd.isna(f.iloc[0].design_arm_row_count_mean)
    assert f.iloc[0].design_arm_row_count_missing==1
    db.close()


def test_missing_checkpoints_and_pre_window_stay_inspectable():
    db=database([('unknown','u1',1,None),('old','o1',1,'2004-12-31')])
    labels,_=b.build(db)
    assert set(labels.eligibility)=={'missing_checkpoint','before_window'}
    assert labels.y.isna().all()
    db.close()


def test_uncertainty_flags_do_not_discard_broad_rows():
    db=database([('a','a1',1,'2008-01-01',dict.fromkeys(b.FLAGS,True))])
    labels,features=b.build(db)
    assert labels.iloc[0].eligibility=='eligible'
    assert all(features.iloc[0]['index_'+f]==1 for f in b.FLAGS)
    db.close()


def test_source_version_or_date_bleed_fails_closed():
    db=database([('a','a1',1,'2008-01-01')]);db.execute('UPDATE name_trials SET nct_version=7')
    with pytest.raises(ValueError,match='mismatch'):
        b.build(db)
    db.close()


def test_multiple_names_same_nct_are_separate_but_purged():
    rows=[('same','old',1,'2008-01-01'),('same','later',2,'2015-01-01'),
          ('bridge','shared',1,'2008-01-01'),('valid','shared',1,'2015-01-01')]
    labels=pd.DataFrame([dict(row_id=k+'::P'+str(p),candidate_key=k,current_phase=p,
        checkpoint_date=pd.Timestamp(d),horizon_end=pd.Timestamp(d)+pd.DateOffset(years=3),
        eligibility='eligible',y=0) for k,n,p,d in rows])
    support=pd.DataFrame([dict(row_id=k+'::P'+str(p),nct_id=n) for k,n,p,d in rows])
    cmap=b.components(pd.DataFrame([dict(candidate_key=k,nct_id=n) for k,n,p,d in rows]))
    s=b.split_rows(labels,support,cmap).set_index('row_id')
    assert s.loc['same::P1','purged_name']
    assert s.loc['bridge::P1','purged_index_nct']
    assert s.loc['bridge::P1','purged_component']
    assert not s.main_train.any()


def test_component_sensitivity_transitive_and_no_use_as_feature():
    h=pd.DataFrame([('a','n1'),('b','n1'),('b','n2'),('c','n2'),('z','n3')],columns=['candidate_key','nct_id'])
    c=b.components(h)
    assert c['a']==c['b']==c['c'] and c['z']!=c['a']
    assert not any('component' in f or 'candidate' in f or 'nct' in f for f in b.DESIGN+b.HISTORY)


def test_embargo_and_frozen_splits():
    dates=['2011-12-31','2012-01-01','2014-12-31','2015-01-01','2016-12-31','2017-01-01']
    labels=pd.DataFrame([dict(row_id=str(i),candidate_key=str(i),checkpoint_date=pd.Timestamp(d),
        horizon_end=pd.Timestamp(d)+pd.DateOffset(years=3),eligibility='eligible') for i,d in enumerate(dates)])
    support=pd.DataFrame(dict(row_id=labels.row_id,nct_id=labels.row_id))
    s=b.split_rows(labels,support,dict(zip(labels.candidate_key,labels.candidate_key)))
    assert s.split.tolist()==['train','embargo','embargo','validation','validation','excluded']


def test_authentication_precedes_any_database_query(monkeypatch):
    class Trap:
        def execute(self,*args):
            raise AssertionError('Rows queried before authentication')
    def denied(*args):
        raise ValueError('SHA-256 mismatch')
    monkeypatch.setattr(b,'authenticate',denied)
    with pytest.raises(ValueError,match='SHA-256'):
        b.load(Trap())


def test_tampered_child_is_rejected(tmp_path,monkeypatch):
    p=tmp_path/'b26';q=tmp_path/'b12';p.mkdir();q.mkdir()
    (p/'manifest.json').write_text(json.dumps({'output_sha256':{'name_trials.parquet':'wrong'}}))
    (q/'manifest.json').write_text('{}')
    monkeypatch.setattr(b,'B26_SHA',b.sha(p/'manifest.json'));monkeypatch.setattr(b,'B12_SHA',b.sha(q/'manifest.json'))
    with pytest.raises(ValueError,match='pin mismatch'):
        b.authenticate(p,q)


def test_actual_fit_with_frozen_models_train_only_preprocessing():
    rng=np.random.default_rng(42)
    def sample(n,offset):
        frame=pd.DataFrame(rng.normal(size=(n,len(b.DESIGN+b.HISTORY))),columns=b.DESIGN+b.HISTORY)
        frame['current_phase']=np.tile([1,2],n//2)
        frame['row_id']=[str(i+offset) for i in range(n)]
        frame['candidate_key']=frame.row_id
        frame['checkpoint_date']=pd.Timestamp('2015-01-01')
        frame['y']=np.tile([0,1,1,0],n//4)
        frame.loc[::3,'design_arm_row_count_mean']=np.nan
        return frame
    train,valid=sample(120,0),sample(60,1000)
    train['prior_phase3']=np.nan;valid['prior_phase3']=999999
    predictions=b.fit_predictions(train,valid)
    assert len(predictions)==60*8
    assert predictions.probability.between(0,1).all()
    assert predictions.groupby(['model','feature_group']).row_id.nunique().eq(60).all()
    assert b.support_counts(train,valid)['estimable']
    assert not b.support_counts(train.iloc[:99],valid)['estimable']
    assert not b.support_counts(train,valid.assign(y=0))['estimable']


def test_metrics_calibration_and_paired_cluster_bootstrap_recomputable():
    p=pd.DataFrame(dict(row_id=['a','b','c','d']*2,candidate_key=['x','y','z','z']*2,
        current_phase=[1,1,2,2]*2,y=[0,1,0,1]*2,probability=[.1,.6,.3,.8,.2,.9,.2,.7],
        feature_group=['design']*4+['design_history']*4,model=['logistic']*8,cohort=['broad']*8))
    metrics,bins=b.evaluate(p)
    assert metrics[0]['n']==4 and sum(r['n'] for r in bins if r['feature_group']=='design' and r['phase']=='pooled')==4
    assert b.paired_comparisons(p)==b.paired_comparisons(p)
    paired=b.paired_comparisons(p)
    pooled=[r for r in paired if r['phase']=='pooled' and r['metric']=='brier'][0]
    assert pooled['delta']==pytest.approx(np.mean((np.array([.2,.9,.2,.7])-[0,1,0,1])**2)-np.mean((np.array([.1,.6,.3,.8])-[0,1,0,1])**2))
    assert pooled['name_clusters']==3 and pooled['bootstrap_valid_draws']==200


def test_unsupported_transition_scores_are_not_invented():
    p=pd.DataFrame(dict(row_id=['a','b'],candidate_key=['a','b'],current_phase=[1,2],
        y=[0,1],probability=[.1,.9],feature_group=['design']*2,model=['logistic']*2,cohort=['broad']*2))
    support=[dict(cohort='broad',estimable=True,per_transition={'1':{'estimable':False},'2':{'estimable':False}})]
    metrics,bins=b.evaluate(p,support)
    assert metrics[0]['auc']==1
    assert metrics[1]['auc'] is None and not metrics[1]['estimable']
    assert all(r['phase']=='pooled' for r in bins)
