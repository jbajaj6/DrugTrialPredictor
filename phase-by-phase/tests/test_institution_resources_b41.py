"""B41 safety fixtures; synthetic success never implies real-source coverage."""
import hashlib
import io
import json
import zipfile
from pathlib import Path

import pandas as pd
import pytest

from phase_by_phase import institution_resources_b41 as b


def targets():
    return pd.DataFrame([
        ['NCT1',0,pd.Timestamp('2010-06-01'),'Alpha University','alpha','OTHER','PHASE2'],
        ['NCT2',1,pd.Timestamp('2011-01-01'),'Missing','missing','OTHER','MISSING_PHASE'],
    ],columns=b.PROJECTION)


def matches():
    return pd.DataFrame([dict(source='nih_frozen_awards',raw_name='Alpha University',canonical_name='alpha university',entity_key='alpha',
        nih_ipf=None,institution_level='university',match_method='official_alias_document',confidence='evidence_reviewed',
        evidence_url='https://example.edu/history',evidence_sha256='a'*64,valid_from='2000-01-01',valid_to='2020-01-01',
        relationship_state='verified')],columns=b.MATCH_COLUMNS)


def affiliations():
    return pd.DataFrame(columns=b.AFFILIATION_COLUMNS)


def facts(**updates):
    row=dict(source='nih_frozen_awards',entity_key='alpha',source_fy=2008,source_period_start='2007-10-01',
        source_period_end='2008-09-30',metric='nih_funding',value=12.,reported_unit='USD',value_state='observed',
        available_date='2008-12-31',available_year=2008,date_basis='documented_exact_release',
        availability_evidence_url='https://report.nih.gov/award/',vintage_state='original_vintage_verified',
        revision_flag='none_known',imputation_flag='not_reported',institution_level='university',funding_source='NIH',
        field='all_reported',mechanism='all_selected',arra_excluded=True,rollup='flat',source_url='https://report.nih.gov/',
        raw_sha256='a'*64,source_row_key='2008:1')
    row.update(updates)
    return pd.DataFrame([row],columns=b.FACT_COLUMNS)


def join(f=None,m=None,a=None,policy='strict'):
    return b.dated_join(targets(),matches() if m is None else m,facts() if f is None else f,
                       affiliations() if a is None else a,policy)


def test_actual_duckdb_join_retains_every_exact_key_and_missing():
    result=join()
    assert len(result)==2 and set(result.nct_id)=={'NCT1','NCT2'}
    row=result[result.nct_id.eq('NCT1')].iloc[0]
    assert row.value==12 and row.source_age_years==2
    missing=result[result.nct_id.eq('NCT2')].iloc[0]
    assert pd.isna(missing.value) and missing.resource_state=='unmatched'
    pd.testing.assert_frame_equal(result[b.KEYS].sort_values('nct_id').reset_index(drop=True),targets()[b.KEYS])


@pytest.mark.parametrize('available',['2010-06-01','2010-06-02','2020-01-01'])
def test_same_day_and_future_releases_excluded(available):
    result=join(facts(available_date=available))
    assert result.value.isna().all()


def test_future_source_period_excluded():
    assert join(facts(source_period_end='2011-01-01')).value.isna().all()


def test_full_current_fy_never_joined():
    assert join(facts(source_fy=2010)).value.isna().all()


def test_annual_policy_is_separate_and_conservative():
    f=facts(date_basis='annual_release_policy',vintage_state='historical_current_download_unverified')
    assert join(f).value.isna().all()
    policy=join(f,policy='annual_release_policy')
    assert policy[policy.nct_id.eq('NCT1')].value.iloc[0]==12
    assert set(policy.feature_policy)=={'annual_release_policy'}


def test_revision_does_not_become_original_vintage():
    f=facts(vintage_state='historical_current_download_unverified',revision_flag='known_revisions')
    assert join(f).value.isna().all()
    p=join(f,policy='annual_release_policy')
    assert p[p.value.notna()].revision_flag.tolist()==['known_revisions']


def test_latest_eligible_fiscal_year_carried_with_age():
    f=pd.concat([facts(),facts(source_fy=2009,source_period_end='2009-09-30',value=24.,available_date='2010-07-01')])
    assert join(f).query("nct_id=='NCT1'").value.iloc[0]==12


def test_missing_versus_confirmed_zero():
    assert b.number(None,'USD')==(None,'unknown')
    assert b.number('0','USD')==(0.,'confirmed_zero')
    assert b.number('0','awards')==(0.,'confirmed_zero')
    zero=join(facts(value=0.,value_state='confirmed_zero'))
    assert zero.query("nct_id=='NCT1'").resource_state.iloc[0]=='confirmed_zero'
    missing=join(facts(value=None,value_state='unknown'))
    assert missing.value.isna().all()
    assert missing.query("nct_id=='NCT1'").resource_state.iloc[0]=='unknown'


@pytest.mark.parametrize('raw,unit',[('5x','USD'),('-1','USD'),('2.5','awards'),('4','dollars_unknown')])
def test_unclassified_units_flags_and_invalid_values_rejected(raw,unit):
    with pytest.raises(ValueError): b.number(raw,unit)


def test_alias_collision_cannot_be_verified():
    m=pd.concat([matches(),matches().assign(entity_key='other')],ignore_index=True)
    with pytest.raises(ValueError,match='Overlapping'): join(m=m)


@pytest.mark.parametrize('method',['fuzzy','similarity','normalized_exact_candidate'])
def test_fuzzy_cannot_selfverify(method):
    with pytest.raises(ValueError,match='self-verify'): join(m=matches().assign(match_method=method))


def test_verified_alias_requires_evidence_and_dated_validity():
    with pytest.raises(ValueError): join(m=matches().assign(evidence_sha256=None))
    with pytest.raises(ValueError): join(m=matches().assign(valid_from=None))
    assert join(m=matches().assign(valid_from='2011-01-01')).value.isna().all()


def test_evidence_backed_nonexact_name_accepted():
    m=matches().assign(raw_name='Alpha University',canonical_name='alpha univ',match_method='official_abbreviation')
    assert join(m=m).value.notna().sum()==1


def test_candidates_are_review_queue_only():
    names=pd.DataFrame({'raw_name':['Alpha University','Alpha Univ.']})
    entities=pd.DataFrame({'entity_key':['alpha'],'source_name':['Alpha University'],
        'canonical_name':['alpha university'],'institution_level':['university']})
    c=b.candidates(names,entities)
    assert len(c)==2 and set(c.relationship_state)=={'needs_evidence'}
    assert 'token_similarity_candidate' in set(c.retrieval_method)


def test_hospital_university_never_summed():
    a=pd.DataFrame([dict(raw_name='Alpha University',entity_key='alpha',family_entity_key='family',
        relationship_state='verified',valid_from='2000-01-01',valid_to='2020-01-01',
        evidence_url='https://example.edu/affiliation',evidence_sha256='b'*64)],columns=b.AFFILIATION_COLUMNS)
    f=pd.concat([facts(institution_level='hospital'),facts(entity_key='family',value=100.,institution_level='university')])
    r=join(f,a=a).query("nct_id=='NCT1'")
    assert dict(zip(r.channel,r.value))=={'direct':12.,'university_family':100.}
    assert 112. not in r.value.tolist()


def test_uncertain_family_only_labeled_sensitivity():
    a=pd.DataFrame([dict(raw_name='Alpha University',entity_key='alpha',family_entity_key='family',
        relationship_state='assumed',valid_from=None,valid_to=None,evidence_url=None,evidence_sha256=None)],columns=b.AFFILIATION_COLUMNS)
    f=pd.concat([facts(),facts(entity_key='family',value=100.)])
    strict=join(f,a=a)
    assert strict.query("channel=='assumed_university_family'").value.isna().all()
    sensitivity=join(f,a=a,policy='annual_release_policy')
    assert sensitivity.query("channel=='assumed_university_family'").value.iloc[0]==100.


@pytest.mark.parametrize('level',['ambiguous_rollup','ambiguous_duplicate_source_rows','unknown'])
def test_ambiguous_parent_or_entity_level_never_aggregated(level):
    assert join(facts(institution_level=level)).value.isna().all()


def test_duplicate_facts_unknown_not_selected_or_added():
    f=pd.concat([facts(),facts(value=24.)])
    assert join(f).value.isna().all()


def test_herd_and_nih_separate_metrics_units():
    f=pd.concat([facts(),facts(source='nsf_herd',metric='herd_total_rd',value=20.,reported_unit='USD_thousands',funding_source='all')])
    m=pd.concat([matches(),matches().assign(source='nsf_herd')])
    r=join(f,m=m).query("nct_id=='NCT1'")
    assert set(r.metric)=={'herd_total_rd','nih_funding'}
    assert set(r.reported_unit)=={'USD','USD_thousands'}


def test_release_year_is_not_fiscal_year():
    f=facts()
    releases=pd.DataFrame([dict(source='nih_frozen_awards',source_fy=2008,available_date='2009-12-31',
        available_year=2009,date_basis='annual_release_policy',availability_evidence_url='https://report.nih.gov/award/')])
    result=b.set_availability(f,releases)
    assert result.source_fy.iloc[0]==2008 and result.available_year.iloc[0]==2009
    releases['available_date']='2009-01-01'
    with pytest.raises(ValueError,match='latest possible'): b.set_availability(f,releases)


def test_incomplete_pagination_rejected():
    page=dict(page=1,total_pages=2,row_keys=['a'],sha256='x',state='validated')
    with pytest.raises(ValueError,match='Incomplete'): b.pagination([page])
    page2={**page,'page':2,'row_keys':['b']}
    b.pagination([page,page2])
    with pytest.raises(ValueError,match='Duplicate source'): b.pagination([page,{**page2,'row_keys':['a']}])


def nih_html(duplicate=False):
    row='<tr><td>Alpha University</td><td>Boston</td><td>MA</td><td>UNITED STATES</td><td>0</td><td>$100</td></tr>'
    header='<tr>'+''.join('<th>'+c+'</th>' for c in ['Organization','City','State','Country','Awards','Funding'])+'</tr>'
    return ('<table>'+header+row+(row if duplicate else '')+'</table><table class="grouped">'+header+row+'</table>').encode()


def test_nih_explicit_flat_selector_preserves_raw_and_zero_awards():
    body=nih_html()
    pages=[dict(page=1,total_pages=1,row_keys=['2006:0:1'],sha256=hashlib.sha256(body).hexdigest(),state='validated')]
    result=b.parse_nih(body,2006,'https://report.nih.gov/award/?fy=2006',0,pages)
    assert len(result)==2 and result[result.metric.eq('nih_awards')].value.iloc[0]==0
    assert result.nih_ipf.isna().all() and result.arra_excluded.all()
    assert result[result.metric.eq('nih_funding')].value.iloc[0]==100
    assert set(result.raw_sha256)=={hashlib.sha256(body).hexdigest()}


def test_nih_duplicate_name_city_flagged_before_aggregation():
    body=nih_html(True)
    pages=[dict(page=1,total_pages=1,row_keys=['2006:0:1','2006:0:2'],sha256=hashlib.sha256(body).hexdigest(),state='validated')]
    r=b.parse_nih(body,2006,'https://report.nih.gov/award/?fy=2006',0,pages)
    assert len(r)==4 and set(r.institution_level)=={'ambiguous_duplicate_source_rows'}


def test_herd_zip_schema_units_and_imputation_retained():
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w') as z:
        z.writestr('data.csv','id,name,year,total,med,flag\n1,Alpha University,2008,100,20,I\n')
    schema=dict(member='data.csv',name_column='name',id_column='id',year_column='year',
        dictionary_url='https://ncses.nsf.gov/guide',dictionary_sha256='b'*64,institution_level='institution_reported_boundary',
        metrics={'herd_total_rd':dict(column='total',unit='USD_thousands',field='all',funding_source='all',imputation_column='flag'),
            'herd_medical_school_rd':dict(column='med',unit='USD_thousands',field='medical_school',funding_source='all')})
    result=b.parse_herd_zip(stream.getvalue(),schema,2008,'https://www.nsf.gov/data.zip')
    assert len(result)==2 and set(result.source)=={'nsf_academic_rd'}
    assert set(result.reported_unit)=={'USD_thousands'}
    assert result.iloc[0].imputation_flag=='I'
    assert result.available_date.isna().all()
    assert result.source_period_end.isna().all()  # no fabricated institution fiscal boundary


def test_scope_hash_authentication_happens_before_targets(tmp_path):
    file=tmp_path/'pin'; file.write_text('frozen')
    pins=tmp_path/'pins.json'; pins.write_text(json.dumps({'baseline':{'trial_rows':1,'sha256':{'pin':b.digest(file)}}}))
    assert b.authenticate(tmp_path,pins)['labels_projected'] is False
    file.write_text('changed')
    with pytest.raises(ValueError,match='hash mismatch'): b.authenticate(tmp_path,pins)


def test_cached_access_failure_not_retried(tmp_path):
    record={'url':b.DICT,'filters':{},'state':'access_failed','error':'DNS'}
    (tmp_path/'dictionary.json').write_text(json.dumps(record))
    result=b.fetch_once(tmp_path,'dictionary',b.DICT,{})
    assert result['cache_hit'] and result['state']=='access_failed'
    with pytest.raises(ValueError,match='different query'): b.fetch_once(tmp_path,'dictionary',b.DICT,{'fy':2006})


def test_full_acquisition_cannot_bypass_pilot(tmp_path):
    with pytest.raises((ValueError,FileNotFoundError)):
        b.acquire(tmp_path,tmp_path/'new',True)


def test_duckdb_limits_and_no_label_projection():
    with b.connect() as con:
        assert con.execute("SELECT current_setting('threads')").fetchone()[0]==2
        assert con.execute("SELECT current_setting('max_temp_directory_size')").fetchone()[0]=='0 bytes'
    assert not any('label' in c for c in b.PROJECTION)
    assert b.canonical('  Alpha, Univ. & Hospital ')== 'alpha univ and hospital'


def test_generic_name_exact_candidate_still_retrieved():
    entities=pd.DataFrame({'entity_key':['x'],'source_name':['University Hospital'],
        'canonical_name':['university hospital'],'institution_level':['hospital']})
    result=b.candidates(pd.DataFrame({'raw_name':['University Hospital']}),entities)
    assert len(result)==1 and result.iloc[0].relationship_state=='needs_evidence'


def test_source_namespaces_allow_independent_nih_and_herd_identity():
    m=pd.concat([matches(),matches().assign(source='nsf_herd')])
    b.validate_matches(m)


def test_numeric_fact_cannot_claim_unknown_or_wrong_unit():
    with pytest.raises(ValueError,match='state mismatch'): join(facts(value=0.,value_state='unknown'))
    with pytest.raises(ValueError,match='unit mismatch'): join(facts(reported_unit='USD_thousands'))


def test_duplicate_affiliation_rows_rejected():
    row=dict(raw_name='Alpha University',entity_key='alpha',family_entity_key='family',
        relationship_state='assumed',valid_from=None,valid_to=None,evidence_url=None,evidence_sha256=None)
    a=pd.DataFrame([row,row],columns=b.AFFILIATION_COLUMNS)
    with pytest.raises(ValueError,match='Duplicate affiliation'): join(a=a)


def test_nih_rawhash_and_grouped_table_guard():
    body=nih_html()
    with pytest.raises(ValueError,match='hash disagreement'):
        b.parse_nih(body,2006,'https://report.nih.gov/award/?fy=2006',0,
            [dict(page=1,total_pages=1,row_keys=['2006:0:1'],sha256='bad',state='validated')])
    with pytest.raises(ValueError,match='Grouped'):
        b.parse_nih(body,2006,'https://report.nih.gov/award/?fy=2006',1,
            [dict(page=1,total_pages=1,row_keys=['2006:1:1'],sha256=hashlib.sha256(body).hexdigest(),state='validated')])
