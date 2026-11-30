"""Orchestration-only fixtures: frozen functions retain their exact policies."""
import importlib.util
import json
from pathlib import Path

import pandas as pd
import pytest


spec=importlib.util.spec_from_file_location('b43_sec_staged_orchestrator',Path(__file__).resolve().parents[1]/'harness/assemble_sec_sources_b43.py')
staged=importlib.util.module_from_spec(spec)
spec.loader.exec_module(staged)
b40=staged.b40


def initial(raw,cik=None,state='review_candidate',candidates='[123]'):
    return pd.DataFrame([dict(raw_name=raw,normalized_name=b40.name_key(raw),cik=cik,mapping_state=state,
        confidence='unknown',evidence_url=None,valid_from=None,valid_to=None,validity_intervals='[]',
        identity_review_state='review_unattempted',candidate_generation_state='attempted_official_index',candidate_ciks=candidates)]).astype({'cik':'Int64'})


def test_exact_name_former_window_cannot_be_bypassed():
    frame=initial('Acme',123,'exact_unique_official_name')
    subs={123:dict(cik=123,name='New Name',formerNames=[dict(name='ACME',**{'from':'2000-01-01','to':'2010-12-31'})])}
    result=staged.replay_mapping(frame,subs,[])
    expected=b40.apply_reviewed_aliases(b40.reconcile_submissions(frame,subs),[])
    pd.testing.assert_frame_equal(result,expected)
    assert result.valid_from.iloc[0]=='2000-01-01'
    assert result.valid_to.iloc[0]=='2010-12-31'


def test_reviewed_alias_dates_intersect_official_dates():
    frame=initial('Acme',123,'exact_unique_official_name')
    subs={123:dict(cik=123,formerNames=[dict(name='Acme',**{'from':'2005-01-01','to':'2010-12-31'})])}
    accepted=[dict(raw_name='Acme',cik=123,valid_from='2000-01-01',valid_to='2015-01-01',evidence_url='https://data.sec.gov/submissions/CIK0000000123.json')]
    result=staged.replay_mapping(frame,subs,accepted)
    assert json.loads(result.validity_intervals.iloc[0])==[{'from':'2005-01-01','to':'2010-12-31'}]
    assert result.identity_review_state.iloc[0]=='reviewed_official_evidence'


def test_unresolved_candidate_evidence_does_not_become_identity():
    frame=initial('Acme')
    result=staged.replay_mapping(frame,{123:dict(cik=123,name='Unrelated',formerNames=[])},[])
    assert pd.isna(result.cik.iloc[0])
    assert result.identity_review_state.iloc[0]=='candidate_submissions_checked_alias_review_pending'
    assert frame.identity_review_state.iloc[0]=='review_unattempted'


def test_inherited_alias_is_reconciled_after_it_is_seeded(monkeypatch):
    monkeypatch.setattr(b40.pilot,'ISSUERS',{'acme':dict(cik=123,evidence='https://www.sec.gov/Archives/edgar/data/123/example.htm')})
    frame=initial('Acme')
    subs={123:dict(cik=123,formerNames=[dict(name='Acme',**{'from':'2001-01-01','to':'2008-01-01'})])}
    result=staged.replay_mapping(frame,subs,[])
    assert result.mapping_state.iloc[0]=='documented_former_name'
    assert result.valid_to.iloc[0]=='2008-01-01'


def needs():
    return pd.DataFrame(dict(cik=[1,2,3],max_checkpoint=pd.to_datetime(['2012-01-01']*3)))


def response(cik):
    return dict(cik=cik,facts={'us-gaap':{'Assets':{'units':{'USD':[dict(end='2010-12-31',filed='2011-02-01',val=10,accn='a',form='10-K')]}}}})


def test_strict_string_cik_is_unknown_and_other_sources_continue():
    original=needs();copy=original.copy(deep=True);seen=[]
    values=[response(1),response('0000000002'),response(3)]
    def get(url,purpose):
        return json.dumps(values.pop(0)).encode(),dict(sha256='a'*64,url=url)
    facts,states=staged.collect_companyfacts(original,get,lambda:None,lambda s,i,n:seen.append(i))
    assert seen==[1,2,3] and len(states)==3
    assert states[1]['state']=='schema_rejected_unknown'
    assert states[1]['reported_cik']=='0000000002'
    assert states[1]['reported_cik_type']=='str'
    assert len(facts)==2 and set(pd.concat(facts).cik)=={1,3}
    pd.testing.assert_frame_equal(original,copy)


@pytest.mark.parametrize('error',[b40.AccessStopped('403 stopped'),RuntimeError('quota'),RuntimeError('disk'),TimeoutError('wallcap'),ValueError('hash mismatch')])
def test_global_failures_propagate_without_fetching_later_sources(error):
    calls=[]
    def get(url,purpose):
        calls.append(url)
        raise error
    with pytest.raises(type(error),match=str(error)):
        staged.collect_companyfacts(needs(),get,lambda:None,lambda *x:None)
    assert len(calls)==1


def test_normalization_failure_is_not_schema_isolated(monkeypatch):
    def fail(*args):
        raise ValueError('global normalizer failure')
    monkeypatch.setattr(b40,'normalize_facts',fail)
    with pytest.raises(ValueError,match='global normalizer failure'):
        staged.collect_companyfacts(needs(),lambda *x:(json.dumps(response(1)).encode(),{}),lambda:None,lambda *x:None)
