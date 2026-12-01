import json

import pandas as pd
import pytest

from phase_by_phase import all_trials_resources_b49 as m


def catalog(*rows):
    return pd.DataFrame([dict(partition=part,entity_key=entity,source_name=name,
        evidence_url='https://official.example/'+entity,evidence_sha256='a'*64,
        name_basis='official_test_fixture') for part,entity,name in rows])


def decide(name,*rows):
    d,c=m.match_catalog(pd.DataFrame({'raw_name':[name]}),catalog(*rows))
    return d.iloc[0],c


@pytest.mark.parametrize('value',[123,'123','0000000123'])
def test_requested_cik_exact(value):
    assert m.checked_cik(value,123)[0]==123


@pytest.mark.parametrize('value',[True,False,123.0,' 123','+123','123.0','1e2','١٢٣','',None,'00000000000','124',0])
def test_requested_cik_reject(value):
    with pytest.raises(ValueError):
        m.checked_cik(value,123)


def test_canonical_suffix_abbreviation_not_parent():
    assert m.canonical('Alphabravo Therapeutics, Inc.')=='alphabravo therapeutics'
    assert m.canonical('Alphabravo Univ. Medical Ctr')=='alphabravo university medical center'
    assert m.canonical('Alphabravo Hospital')!=m.canonical('Alphabravo University')


def test_exact_unique():
    d,c=decide('Alphabravo Inc.',('sec','sec:1','ALPHABRAVO INC.'))
    assert d.association=='exact' and d.entity_key=='sec:1'
    assert c.accepted_entity.all()


def test_probable_canonical_distinctive():
    d,c=decide('Alphabravo Therapeutics',('sec','sec:1','ALPHABRAVO THERAPEUTICS, INC.'))
    assert d.association=='probable' and d.score==1 and d.margin==1
    assert 'alphabravo' in json.loads(d.distinctive_tokens_json)


def test_exact_conflict_not_resolved_by_alias_count():
    d,c=decide('Alphabravo',('sec','sec:1','Alphabravo'),('sec','sec:2','Alphabravo'),('sec','sec:1','Alphabravo, Inc.'),('sec','sec:2','Alphabravo Corp.'))
    assert d.association=='unknown' and d.reason=='conflicting_exact_entities'
    assert not c.accepted_entity.any()


def test_probable_near_margin_excluded():
    d,c=decide('Alphabravo Therapeutics',('sec','sec:1','Alphabravo Therapeutics Inc'),('sec','sec:2','Alphabravo Therapeutic Inc'))
    assert d.association=='unknown' and d.margin<.08


def test_generic_and_threeletter_controls():
    d,c=decide('Research Medical Center',('sec','sec:1','Research Medical Center Inc'))
    assert d.association=='unknown' and d.reason=='generic_control_excluded'
    d,c=decide('ABC Inc.',('sec','sec:1','ABC Corporation'))
    assert d.association=='unknown'


def test_annual_source_boundary_unique_per_partition():
    ds,cs=m.match_catalog(pd.DataFrame({'raw_name':['Alphabravo University']}),catalog(
        ('nih:2015','nih:1','Alphabravo University'),('nih:2016','nih:2','Alphabravo University')))
    assert len(ds)==2 and set(ds.association)=={'exact'}
    assert set(ds.entity_key)=={'nih:1','nih:2'}


def test_distinctiveness_is_entity_not_alias_frequency():
    rows=[('sec','sec:1','Alphabravo Therapeutics '+('Inc.' if i%2 else 'Corp.')) for i in range(20)]
    d,c=decide('Alphabravo Therapeutics',*rows)
    assert d.association=='probable'


@pytest.mark.parametrize('raw,official',[('Zhu Weiming','ZHOU WEIMING'),('Lin Chen','LIN CHEN'),
    ('Jun Zhang','JUN ZHANG'),('Wang Hua','WANG HUA'),('Ming Zhao','MING ZHAO'),
    ('Yang Tao','YANG TAO'),('Jing Chen','JING CHEN'),('Jing Liu','JING LIU'),
    ('Jian Li','JIAN LI'),('Jun Wang','JUN WANG')])
def test_person_filers_not_company_identity(raw,official):
    d,c=decide(raw,('sec','sec:1',official))
    assert d.association=='unknown'
    assert d.reason=='no_official_organizational_context_person_or_noncorporate_unknown'
    assert not c.accepted_entity.any()


def test_organization_context_from_same_cik_alias_retains_bare_brand():
    d,c=decide('Alphabravo',('sec','sec:1','Alphabravo'),('sec','sec:1','Alphabravo, Inc.'))
    assert d.association=='exact' and d.entity_has_organization_context
    assert d.organization_context_label=='Alphabravo, Inc.'


def test_organization_context_not_borrowed_from_other_cik():
    d,c=decide('Lin Chen',('sec','sec:1','LIN CHEN'),('sec','sec:2','LIN CHEN INDUSTRIES INC.'))
    assert d.association=='unknown' and not d.entity_has_organization_context


def test_sensible_corporate_typo_retained_with_organization_context():
    d,c=decide('Alphabravo Therapeutic Inc',('sec','sec:1','Alphabravo Therapeutics Inc'))
    assert d.association=='probable' and d.score>=.94


@pytest.mark.parametrize('partition,entity',[('nsf_herd:2016','nsf:002259'),('nih_frozen_awards:2015','nih:2281901')])
def test_actual_western_michigan_not_eastern(partition,entity):
    d,c=decide('Western Michigan University',(partition,entity,'Eastern Michigan University'))
    assert d.association=='unknown' and d.reason=='explicit_directional_qualifier_conflict'
    assert not c.accepted_entity.any()


@pytest.mark.parametrize('left,right',[('Northern Alphabravo University','Southern Alphabravo University'),
    ('Northeastern Alphabravo University','Northwestern Alphabravo University'),
    ('Alphabravo University at Riverside','Alphabravo University at Irvine'),
    ('University of Alphabravo California San Francisco','University of Alphabravo California San Diego')])
def test_generalized_directional_and_campus_conflicts(left,right):
    assert m.qualifier_conflict(left,right)


def test_institution_campus_typo_and_exact_documented_alias_survive():
    assert not m.qualifier_conflict('Alphabravo University at Berkley','Alphabravo University at Berkeley')
    d,c=decide('Western Alphabravo University',('nih:2015','nih:1','Eastern Alphabravo University'),
        ('nih:2015','nih:1','Western Alphabravo University'))
    assert d.association=='exact'
    assert c.qualifier_conflict.notna().any()


@pytest.mark.parametrize('left,right',[('AXIM Biotechnologies','AM Biotechnologies Inc.'),
    ('ZZ Biotech','Z Biotech Inc.'),('ZZBiotech','ZBiotech Inc.'),
    ('Alphabravo Diagnostics','Betabravo Diagnostics Inc.')])
def test_sector_terms_alone_never_distinctive(left,right):
    d,c=decide(left,('sec','sec:1',right))
    assert d.association=='unknown'
    if len(c): assert not c.distinctive.any()


def test_generic_sector_near_spelling_still_needs_specific_brand():
    d,c=decide('Alphabravo Diagnostics',('sec','sec:1','Alphabravo Diagnostic Inc.'))
    assert d.association=='probable'
    assert json.loads(d.distinctive_tokens_json)==['alphabravo']


def test_source_hash_tamper(tmp_path):
    body=tmp_path/'source.body';body.write_bytes(b'one')
    meta=tmp_path/'source.json';meta.write_text('{}')
    with pytest.raises(ValueError,match='hash'):
        m.cached_body((meta,body,{'sha256':'bad'}))


def test_inherited_stop_propagates(tmp_path):
    (tmp_path/'ACCESS_STOP.json').write_text('{}')
    with pytest.raises(m.sec.AccessStopped):
        m.old_cache_index(tmp_path)


def test_journal_denial_no_newcache_escape(tmp_path):
    (tmp_path/'requests.jsonl').write_text(json.dumps({'url':'https://data.sec.gov/x','http_status':403})+'\n')
    with pytest.raises(m.sec.AccessStopped):
        m.old_cache_index(tmp_path)


def test_fresh_success_body_metadata_binding_and_tamper(tmp_path):
    import hashlib
    url='https://data.sec.gov/api/xbrl/companyfacts/CIK0000000001.json'
    stem=hashlib.sha256(url.encode()).hexdigest();data=b'{"cik":1,"facts":{}}'
    meta=dict(url=url,sha256=hashlib.sha256(data).hexdigest(),http_status=200)
    (tmp_path/(stem+'.body')).write_bytes(data)
    (tmp_path/(stem+'.json')).write_text(json.dumps(meta))
    bound=m.bind_success(tmp_path,url,data,meta)
    assert bound['metadata_sha256']==m.sha(tmp_path/(stem+'.json'))
    assert bound['body_file']==str(tmp_path/(stem+'.body'))
    assert bound['metadata_file']==str(tmp_path/(stem+'.json'))
    (tmp_path/(stem+'.body')).write_bytes(b'tampered')
    with pytest.raises(ValueError,match='hash mismatch'):
        m.bind_success(tmp_path,url,data,meta)


def test_fresh_success_metadata_url_mismatch(tmp_path):
    import hashlib
    url='https://data.sec.gov/api/xbrl/companyfacts/CIK0000000001.json'
    stem=hashlib.sha256(url.encode()).hexdigest();data=b'{}'
    meta=dict(url=url,sha256=hashlib.sha256(data).hexdigest())
    (tmp_path/(stem+'.body')).write_bytes(data)
    (tmp_path/(stem+'.json')).write_text(json.dumps({**meta,'url':'https://data.sec.gov/wrong'}))
    with pytest.raises(ValueError,match='hash mismatch'):
        m.bind_success(tmp_path,url,data,meta)


def test_each_404_bound_to_actual_immutable_journal_bytes():
    import hashlib
    url='https://data.sec.gov/example'
    line=json.dumps(dict(url=url,http_status=404)).encode()
    raw=line+b'\n';states=[dict(cik=1,url=url,state='source404_unknown')]
    bound=m.bind_404_states(states,[('fresh_requests_after.jsonl',raw)])
    assert bound[0]['evidence_journal_sha256']==hashlib.sha256(raw).hexdigest()
    assert bound[0]['evidence_request_record_sha256']==hashlib.sha256(line).hexdigest()
    assert bound[0]['evidence_journal_line']==1 and bound[0]['http_status']==404
    assert 'evidence_journal_file' not in states[0]
    with pytest.raises(ValueError,match='lacks immutable'):
        m.bind_404_states(states,[('fresh_requests_after.jsonl',raw.replace(b'404',b'200'))])


def test_unattempted_source_not_invented_404():
    states=[dict(cik=1,url='https://data.sec.gov/example',state='not_attempted_pilot_limit')]
    assert m.bind_404_states(states,[('fresh_requests_after.jsonl',b'')])==states


def test_financial_strict_before_and_exact_probable_replacement():
    targets=pd.DataFrame(dict(nct_id=['N1','N2'],first_public_nct_version=[1,1],
        first_public_date=pd.to_datetime(['2018-01-01','2018-01-02']),raw_name=['Alphabravo','Betabravo']))
    decisions=pd.DataFrame(dict(raw_name=['Alphabravo','Betabravo'],entity_key=['sec:1','sec:1'],association=['exact','probable']))
    value={'facts':{'us-gaap':{'Assets':{'units':{'USD':[dict(end='2017-12-31',filed='2018-01-01',val=5,accn='a',form='10-Q')]}}}}}
    facts=m.sec.normalize_facts(value,1,'2019-01-01')
    exact,el=m.sec_features(targets,decisions,facts,False)
    broad,bl=m.sec_features(targets,decisions,facts,True)
    assert exact.b49_sec_observed_Assets.sum()==0
    assert broad.b49_sec_observed_Assets.sum()==1
    assert len(broad)==len(exact)==2
    assert (pd.to_datetime(bl.filed)<pd.to_datetime(bl.checkpoint)).all()
    assert all(c in m.KEYS or c.startswith('b49_') for c in broad)


def test_institution_policy_release_and_boundary():
    targets=pd.DataFrame(dict(nct_id=['N1','N2'],first_public_nct_version=[1,1],
        first_public_date=pd.to_datetime(['2019-01-01','2019-01-01']),raw_name=['Alphabravo','Betabravo']))
    decisions=pd.DataFrame(dict(raw_name=['Alphabravo','Betabravo'],partition=['nih:2017','nih:2017'],entity_key=['nih:1','nih:2'],association=['exact','probable'],score=[1.,1.],margin=[1.,1.]))
    facts=pd.DataFrame(dict(source=['nih','nih'],source_fy=[2017,2017],entity_key=['nih:1','nih:2'],metric=['nih_funding_usd']*2,value=[100.,200.],boundary_eligible=[True,False],available_date=['2018-12-31']*2,source_period_end_upper_bound=['2017-09-30']*2))
    wide,long=m.institution_features(targets,decisions,facts,True)
    assert len(wide)==2 and len(long)==1
    assert wide.b49_inst_nih_funding_usd_observed.sum()==1
    facts['available_date']='2019-01-01'
    wide,long=m.institution_features(targets,decisions,facts,True)
    assert len(long)==0
